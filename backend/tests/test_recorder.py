from __future__ import annotations

import asyncio
import json
import os
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from norn.config import Config
from norn.hub import Hub
from norn.recorder import (
    MAX_CLIP_SECONDS,
    STUCK_SECONDS,
    Buffer,
    Clip,
    Piece,
    Recorder,
    _errors,
    _later,
    brief,
    remux,
    retime,
)
from norn.settings import Settings


@pytest.fixture
def recorder(settings: Settings, monkeypatch: pytest.MonkeyPatch) -> Recorder:
    recorder = Hub(settings).recorder
    recorder.available = True
    recorder._config = Config.model_validate({"cameras": {"c": {"name": "C", "driver": "demo"}}})

    async def no_video(clip: Clip) -> None:  # no FFmpeg in the tests
        pass

    monkeypatch.setattr(recorder, "_run_clip", no_video)
    return recorder


def touch(path: Path, mtime: float | None = None) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"x")
    if mtime is not None:
        os.utime(path, (mtime, mtime))
    return path


async def test_a_trigger_while_a_clip_closes_starts_a_new_one(recorder: Recorder) -> None:
    old = await recorder.record_clip("c", "manual", 10)
    old.closing = True  # its end is fixed: it can't grow any more
    new = await recorder.record_clip("c", "person", 10)
    assert new is not old and old.events == {"manual"} and recorder.clips["c"] is new
    await recorder._finish_clip(old, {}, asyncio.create_task(asyncio.sleep(0)))
    assert recorder.clips["c"] is new  # finishing the old one leaves the new one alone


async def test_triggers_extend_a_clip_only_so_far(recorder: Recorder) -> None:
    clip = await recorder.record_clip("c", "manual", 10)
    clip.start -= timedelta(seconds=MAX_CLIP_SECONDS - 5)
    assert await recorder.record_clip("c", "person", 60) is clip
    assert clip.end <= clip.start.timestamp() + MAX_CLIP_SECONDS


async def test_a_failing_buffered_clip_frees_the_camera(
    recorder: Recorder, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def collect(clip: Clip, buffer: Any, joined: Path, claim: int) -> None:
        await asyncio.to_thread(joined.write_bytes, b"ts")

    async def broken(*args: Any, **kwargs: Any) -> tuple[int, str]:
        raise OSError("ffmpeg is gone")

    monkeypatch.setattr(recorder, "_collect", collect)
    monkeypatch.setattr("norn.recorder.run", broken)
    now = datetime.now().replace(microsecond=0)
    path = recorder.temp.file_path("c", now, "manual")
    path.parent.mkdir(parents=True)
    clip = Clip("c", path, "manual", now, now, 10, time.time(), {"manual"})
    recorder.clips["c"] = clip
    await recorder._run_buffered_clip(clip, SimpleNamespace(claims={}))  # type: ignore[arg-type]
    assert "c" not in recorder.clips


async def test_buffered_counts_only_the_current_run(recorder: Recorder, settings: Settings) -> None:
    buffer = Buffer.__new__(Buffer)
    buffer.folder, buffer.seconds, buffer.running, buffer.run_first = settings.buffer_path / "c", 30, True, 4
    now = time.time()
    for index in range(6):  # 0-3 from an earlier FFmpeg run; 4 and 5 from this one
        touch(buffer.folder / f"{index:010d}.ts", now - 20 + index * 4 if index < 4 else now - 4 + index - 4)
    recorder._buffers["c"] = buffer
    assert recorder.buffered("c") == 4


async def test_moves_never_overwrite_and_newest_is_by_time(
    recorder: Recorder, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def ok(*args: Any, **kwargs: Any) -> tuple[int, str]:
        return 0, ""

    monkeypatch.setattr("norn.recorder.run", ok)
    day = "2026-10-25"
    kept = touch(recorder.library.path("c", day, "02-50-00_continuous.mp4"))
    now = time.time()
    # The clocks went back: 02-50-00 is the second 02:50 (finished), 02-00-00 is being written.
    touch(recorder.temp.path("c", day, "02-50-00_continuous.mp4"), now - 600)
    writing = touch(recorder.temp.path("c", day, "02-00-00_continuous.mp4"), now)
    recorder._continuous["c"] = asyncio.get_running_loop().create_future()  # type: ignore[assignment]
    await recorder._move_finished()
    assert writing.exists() and kept.exists()
    assert recorder.library.path("c", day, "02-50-01_continuous.mp4").exists()


async def test_recover_drops_the_thumbnail_of_a_clip_without_video(recorder: Recorder) -> None:
    day = "2026-11-15"
    orphan = touch(recorder.temp.path("c", day, "08-00-00_motion.jpg"))
    touch(recorder.temp.path("c", day, "08-00-00_interval.jpg"))
    await recorder._recover()
    assert not orphan.exists()
    assert recorder.library.path("c", day, "08-00-00_interval.jpg").exists()
    assert not recorder.library.path("c", day, "08-00-00_motion.jpg").exists()


async def test_stop_lets_stopped_recordings_finish(recorder: Recorder) -> None:
    recorder.available = False
    finishing = asyncio.create_task(asyncio.sleep(0.05))
    recorder._stopping["c"] = finishing
    await recorder.stop()
    assert finishing.done() and not finishing.cancelled()


async def test_a_clip_notes_who_saw_it(recorder: Recorder) -> None:
    """A clip's notes: who detected what started it, and what Norn's AI saw while it ran (a
    camera's person with nothing seen by Norn is a likely false alarm)."""
    clip = await recorder.record_clip("c", "person", 10, by={"camera"})
    assert await recorder.record_clip("c", "person", 10, by={"norn"}) is clip
    clip.checked = True
    clip.norn_saw.add("animal")
    meta: dict[str, Any] = {}
    async with recorder.bus.subscribe() as queue:
        await recorder._finish_clip(clip, meta, asyncio.create_task(asyncio.sleep(0)))
        finished = await asyncio.wait_for(queue.get(), 1)
    assert meta["by"] == {"person": ["camera", "norn"]} and meta["norn_saw"] == ["animal"]
    assert finished["data"]["by"] == {"person": ["camera", "norn"]}


async def test_a_clip_keeps_norns_boxes(recorder: Recorder) -> None:
    """What Norn's AI found on the stills of a clip's time, from before its trigger too, goes
    next to the video (`.objects.json`) and moves into the recordings with it; the API serves it."""
    person = [{"kind": "person", "score": 0.8, "box": [0.1, 0.2, 0.3, 0.6], "status": "counts"}]
    recorder.note_objects("c", [])  # longer ago than the clip's start: not in it
    recorder._seen["c"][0] = (time.time() - 60, [])
    recorder.note_objects("c", person)  # before the trigger, within the pre-recording
    clip = await recorder.record_clip("c", "person", 10)
    clip.start -= timedelta(seconds=5)
    clip.began = clip.start.timestamp() - 2  # its first piece from the buffer began earlier
    recorder.note_objects("c", [])
    touch(clip.path)
    await recorder._finish_clip(clip, {}, asyncio.create_task(asyncio.sleep(0)))
    [video] = [p for p in recorder.library.root.rglob("*.mp4")]
    seen = json.loads(video.with_suffix(".objects.json").read_text())
    assert [s["objects"] for s in seen] == [person, []]
    assert 6 <= seen[0]["at"] <= 8 and seen[0]["at"] <= seen[1]["at"]


@pytest.mark.parametrize("video_works", [True, False])
async def test_a_clip_whose_audio_stopped_is_made_without_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, video_works: bool
) -> None:
    """FFmpeg can't write an MP4 with an empty audio track, and leaves an empty file behind."""
    path = tmp_path / "clip.mp4"
    maps = []

    async def ffmpeg(cmd: list[str], timeout: float = 0) -> tuple[int, str]:
        maps.append(cmd[cmd.index("-map") + 1])
        ok = video_works and maps[-1] == "0:v"
        path.write_bytes(b"video" if ok else b"")
        return (0, "") if ok else (234, "sample rate not set")

    monkeypatch.setattr("norn.recorder.run", ffmpeg)
    code, error = await remux("ffmpeg", tmp_path / "clip.ts", path, 10)
    assert maps == ["0", "0:v"]
    assert (code == 0) is video_works and path.exists() is video_works
    assert video_works or error.count("sample rate not set") == 2  # why each attempt failed


@pytest.mark.parametrize(
    ("duration", "frames", "fixed"),
    [
        (0.1, 671, True),  # a minute of frames, one tick apart
        (51.9, 671, False),  # fine
        (8.0, 100, False),  # short because the camera was offline: not stretched
    ],
)
async def test_a_clip_with_wrong_timestamps_is_retimed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, duration: float, frames: int, fixed: bool
) -> None:
    path = tmp_path / "c" / "2026-12-20" / "17-57-31_person.mp4"
    touch(path)
    written = path.with_suffix(".retime")
    commands = []

    async def duration_of(ffmpeg: str, video: Path) -> float:
        return duration

    async def frames_of(ffmpeg: str, video: Path) -> int:
        return frames

    async def ffmpeg(cmd: list[str], timeout: float = 0) -> tuple[int, str]:
        commands.append(cmd)
        written.write_bytes(b"retimed")
        return 0, ""

    monkeypatch.setattr("norn.recorder.duration_of", duration_of)
    monkeypatch.setattr("norn.recorder.frames_of", frames_of)
    monkeypatch.setattr("norn.recorder.run", ffmpeg)
    assert await retime("ffmpeg", path, 52.0) is fixed
    assert (path.read_bytes() == b"retimed") is fixed
    assert sorted(p.name for p in path.parent.iterdir()) == [path.name]  # no temporary file stays
    if fixed:
        bsf = commands[0][commands[0].index("-bsf:v") + 1]
        assert bsf.startswith(f"setts=ts=N*{52 / 671:.6f}/TB")


async def test_clips_saved_with_wrong_timestamps_are_repaired(
    recorder: Recorder, settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    start = datetime(2026, 12, 20, 17, 57, 31).astimezone()
    folder = settings.recordings_path / "c" / "2026-12-20"
    folder.mkdir(parents=True)
    clips = {"broken": 0.1, "fine": 50.2, "failed": 0.1, "small": 0.1}
    for name, duration in clips.items():
        meta: dict[str, Any] = {"start": start.isoformat(), "duration": duration}
        if name == "failed":
            meta["error"] = "ffmpeg failed"
        (folder / f"{name}.mp4").write_bytes(bytes(10 if name == "small" else 2_000_000))
        details = folder / f"{name}.json"
        details.write_text(json.dumps(meta))
        os.utime(details, (start.timestamp() + 52, start.timestamp() + 52))
    (folder / "broken.objects.json").write_text("[]")
    asked = []

    async def retime(ffmpeg: str, path: Path, seconds: float) -> bool:
        asked.append((path.stem, round(seconds)))
        return True

    async def duration_of(ffmpeg: str, video: Path) -> float:
        return 52.0

    monkeypatch.setattr("norn.recorder.retime", retime)
    monkeypatch.setattr("norn.recorder.duration_of", duration_of)
    await recorder._repair_timing()
    assert asked == [("broken", 52)]
    meta = json.loads((folder / "broken.json").read_text())
    assert meta["duration"] == 52.0 and meta["retimed"] is True
    await recorder._repair_timing()
    assert len(asked) == 1  # once


def test_a_piece_that_is_never_cut_is_stuck() -> None:
    buffer = Buffer.__new__(Buffer)
    now = time.time()
    growing = Piece(7, Path("7.ts"), now)
    assert buffer.stuck(growing, now - STUCK_SECONDS - 1)
    assert not buffer.stuck(growing, now - 10)  # a long keyframe interval
    assert not buffer.stuck(Piece(7, Path("7.ts"), now - 30), now - STUCK_SECONDS - 1)  # no video arrives
    assert not buffer.stuck(None, now - STUCK_SECONDS - 1)


def test_long_errors_keep_their_start_and_end() -> None:
    assert brief(" short\n") == "short"
    text = brief("cause " + "x" * 5000 + " end", 100)
    assert text.startswith("cause") and text.endswith(" end") and len(text) < 120


async def test_the_log_says_what_the_buffers_hold(recorder: Recorder, settings: Settings) -> None:
    buffer = Buffer.__new__(Buffer)
    buffer.folder = settings.buffer_path / "c"
    for index, size in enumerate((1_000_000, 3_000_000)):
        touch(buffer.folder / f"{index:010d}.ts").write_bytes(bytes(size))
    recorder._buffers["c"] = buffer
    assert "c 4.0 MB (largest piece 3.0)" in recorder.buffers_hold()
    recorder._buffers.clear()


async def test_two_clips_never_share_a_file(recorder: Recorder) -> None:
    old = await recorder.record_clip("c", "person", 10)
    old.closing = True
    old.path = recorder.temp.file_path("c", datetime.fromtimestamp(int(time.time())), "person")
    touch(old.path.with_suffix(".ts"))
    touch(old.path.with_name(f"{_later(old.path).name}"))
    new = await recorder.record_clip("c", "person", 10)
    assert not new.path.exists() and not new.path.with_suffix(".ts").exists() and new.path != old.path


async def test_ffmpegs_errors_are_kept_in_part() -> None:
    code = "import sys; sys.stderr.write('first ' + 'x' * 300_000 + ' last')"
    process = await asyncio.create_subprocess_exec(sys.executable, "-c", code, stderr=asyncio.subprocess.PIPE)
    text = await _errors(process)
    assert process.returncode == 0 and len(text) == 40_000
    assert text.startswith(b"first ") and text.endswith(b" last")


async def test_a_continuous_recording_takes_the_chosen_stream(
    recorder: Recorder, monkeypatch: pytest.MonkeyPatch
) -> None:
    runs: list[tuple[str, str, int, bool]] = []

    async def run(*args: Any) -> None:
        runs.append(args)  # type: ignore[arg-type]
        await asyncio.Event().wait()

    monkeypatch.setattr(recorder, "_run_continuous", run)
    camera = {"name": "C", "driver": "demo", "record": "continuous", "prebuffer_seconds": 0}
    config = Config.model_validate({"cameras": {"c": camera}})
    streams = {"c": "rtsp://x/1", "c_sub": "rtsp://x/2"}
    try:
        await recorder.apply(config, streams, continuous={"c": ("c_sub", False)})
        await asyncio.sleep(0)
        await recorder.apply(config, streams, continuous={"c": ("c_sub", False)})  # no change: it runs on
        await asyncio.sleep(0)
        assert runs == [("c", "c_sub", 600, False)]
        await recorder.apply(config, streams, continuous={"c": ("c", False)})  # another stream: a new one
        await asyncio.sleep(0)
        assert runs[1:] == [("c", "c", 600, False)]
    finally:
        await recorder.stop()


async def test_the_continuous_recording_reads_that_stream_into_the_cameras_folder(
    recorder: Recorder, monkeypatch: pytest.MonkeyPatch
) -> None:
    commands: list[tuple[str, ...]] = []

    async def start(*cmd: str, **kwargs: Any) -> Any:
        commands.append(cmd)
        raise asyncio.CancelledError

    monkeypatch.setattr("norn.recorder.asyncio.create_subprocess_exec", start)
    recorder.go2rtc.ready.set()
    with pytest.raises(asyncio.CancelledError):
        await recorder._run_continuous("c", "c_sub", 600, False)
    (cmd,) = commands
    assert cmd[cmd.index("-i") + 1].endswith("/c_sub")
    assert Path(cmd[-1]).parent.parent == recorder.temp.path("c")


async def test_a_continuous_file_notes_its_stream_unless_it_is_the_main_one(
    recorder: Recorder, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def ok(*args: Any, **kwargs: Any) -> tuple[int, str]:
        return 0, ""

    monkeypatch.setattr("norn.recorder.run", ok)
    day = "2026-11-15"
    at = datetime.fromisoformat
    recorder._runs["c"] = [(at(f"{day}T08:00:00"), "main"), (at(f"{day}T09:00:00"), "sub")]
    for name in ("08-50-00", "09-00-00", "09-10-00"):
        touch(recorder.temp.path("c", day, f"{name}_continuous.mp4"))
    await recorder._move_finished(everything=True)
    streams = {r.name[:8]: r.stream for r in recorder.library.list(limit=10)}
    assert streams == {"08-50-00": "main", "09-00-00": "sub", "09-10-00": "sub"}
    assert not recorder.library.path("c", day, "08-50-00_continuous.json").exists()
