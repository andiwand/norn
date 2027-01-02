# Changelog

## Unreleased

- Recordings: a continuous recording can take a camera's small stream (`record_stream`, or **Record
  continuously** in its recording settings), for a fraction of the space. Clips stay in full quality.
- Recordings: MJPEG streams that only probing recognizes (RTSP, ONVIF and Dahua cameras) are encoded to
  H.264 when recorded, so browsers can play them. As with other MJPEG cameras, they are buffered
  only when the camera sets its own pre-recording time.
- Storage forecast: after switching the stream of a continuous recording, it follows the new one
  right away, not over a week.
- Recordings: a detection's clip during which someone pressed Record stays until it is deleted, like
  other manual recordings. Before, it expired with the detections.

## 0.14.1 — 2027-01-02

- Reolink: older cameras without AI (RLC-410, RLC-420) no longer show as offline while their video
  runs, and their controls load. Norn now talks to them only over Reolink's app protocol; their
  web server is too slow for the rest.
- Live page: smooth tiles for cameras with AAC sound. WebRTC now takes over there from the instant
  start (MSE), on which some cameras' small streams stalled at every keyframe.
- Live video: the spinner no longer stays over a video that plays, and a recording that starts no
  longer covers the live video with a still.

Security (only with sign-in on, unless noted):

- A config.yaml with a mistake in it no longer turns sign-in off when Norn starts: its users still
  count, and if they can't be read, the API stays closed until the file is fixed.
- A viewer could read the log, the list of users and the network scan, which are for admins.
- Guessing passwords is slowed down also when many guesses come at once, and at the password change.
- Live video over HTTP (`live.mp4`, stills) ends when the access it was opened with does.
- Passwords in the query of a camera's address (`?user=…&password=…`) are hidden in the app and the
  log, also with sign-in off; session cookies and API tokens stay out of the debug log.
- Notifications can't be sent to other addresses than the browsers' push services.

Cameras:

- One camera with an address Norn can't use (like `192.168.1.20:8080`, or a port over 65535) no
  longer stops Norn from starting, or the list of cameras: that camera shows the error.
- Reolink: a firmware upload that breaks off is never sent a second time by itself; the ports an
  update turns off are found also when the camera restarts late; no false motion after a lost
  connection.
- ONVIF: stream addresses with `&` in them (the small stream of Dahua-like cameras), and image
  settings with the camera's own range.
- Axis and Dahua: pan, tilt and zoom appear also when the camera was offline while Norn started.
- Hikvision: with several inputs of one NVR, motion on one no longer counts for all.
- Following people also works when they are only a little off the centre.
- While a camera installs firmware, its connection settings can't be changed.

Recording and config.yaml:

- Video and recording come back when go2rtc couldn't start for a moment (a full disk, say). Before,
  they stayed off until Norn restarted.
- Continuous recording goes on 2 seconds after a dropout, not up to a minute after many of them.
- Two clips right after each other could share a file, and the second one lost its beginning.
- Deleting old recordings to keep disk space free no longer pauses for an hour by mistake.
- An edit to config.yaml saved while Norn reads it isn't missed (and overwritten) any more; the
  file keeps its permissions; a mistake in it is reported once, not every 2 seconds.
- Two changes to a camera at the same time both stay.
- With "Norn must confirm" and no stills for Norn's AI to look at, notifications and reactions come
  too, not only the recording.

App:

- Recordings: the page failed to open when clips of two cameras crossed midnight.
- Turning sign-in on no longer signs the new admin out at once, and removing the last user no longer
  ends on a sign-in page.
- A camera's recording settings save only what was changed, so they don't undo another device's.
- After Norn restarts or a laptop wakes up, lists, switches and the log catch up by themselves.
- A switch of a circle goes back when the change failed; the heat map is right on the day summer time
  starts; copying an API token works over plain HTTP; viewers no longer see the Away settings they
  can't save; the Connect panel's examples show where the API token goes when sign-in is on.

## 0.14.0 — 2026-12-27

- Recordings play with Norn's own controls, and at double speed. Choose another speed (0.5× to 8×) in
  the player; the browser remembers it. The boxes around what Norn's AI found stay in
  fullscreen too. Keys while the player has the focus: space, ← and → (5 seconds), f (fullscreen).
- MJPEG cameras start faster: the low stream Norn makes of them begins in about a second instead of
  four or more (FFmpeg no longer measures the frame rate first). It also has an address for Home
  Assistant now: `/api/cameras/<id>/live.mp4?stream=low`; the camera's Connect panel shows it.
- Fixed: an MJPEG camera added while Norn runs got no low stream until a restart (go2rtc refused it).

## 0.13.0 — 2026-12-27

- Home Assistant and other players: live video that starts at once, like in Norn. The new address
  `/api/cameras/<id>/live.mp4` (`?stream=sub` for the small stream) begins at the newest keyframe
  Norn keeps, where RTSP stays black until the camera's next one. Use it as the stream source of a
  Generic Camera; a camera's Connect panel shows it. Switch on "Instant start" for the stream.

## 0.12.3 — 2026-12-21

- Recordings: clips that lasted 0.1 seconds. When a camera's timestamps went wrong (seen on a
  Reolink while its audio broke too), FFmpeg put a minute of frames into a tenth of a second. Norn
  now notices a clip far shorter than the time it covers, while holding far too many frames per
  second for it, and spreads its frames over that time; the log says so, and the clip's details
  note `retimed`. Such clips saved before are repaired once on the next start.

## 0.12.2 — 2026-12-19

- Recordings: a clip whose video couldn't be saved says so, with its thumbnail, instead of a player
  that never starts; playing an event's clips skips it.

## 0.12.1 — 2026-12-19

- Recordings: clips that didn't play (0 bytes). When a camera's audio stopped while its video went
  on, FFmpeg couldn't make the MP4; Norn now makes it without the audio. A clip that can't be
  made at all no longer shows as an empty video.
- Recordings: after a camera's stream reconnected, its pre-recording buffer could grow until it
  filled the RAM set aside for all cameras, and their buffers stopped for a minute. Norn now
  restarts such a buffer, and waits 2 seconds, not 60, after one that had been running.
- Logs: expired recordings are one line per cleanup, not one each; FFmpeg's errors keep their start;
  a buffer that stops or gets stuck says what each camera's buffer holds; messages about a clip
  name its file, and a clip saved without sound is a warning.

## 0.12.0 — 2026-11-29

- Recordings: a picture opens with its camera's picture before and after it (the arrows, or
  the ← and → keys), across gaps of days too, and its camera's timeline below it: drag or
  scroll sideways to move in time, pick a scale, click (on a phone: drag along the track) to
  show the picture nearest that moment. The API's `/recordings` takes `oldest=true` for the
  oldest first.

## 0.11.0 — 2026-11-28

- Docker: the image's health check asks the port in `NORN_PORT` (and the address in
  `NORN_HOST`, when that is a single one). It always asked port 8000, so a container on another
  port showed as unhealthy although Norn ran fine.

- MQTT: `NORN_MQTT` and the other `NORN_MQTT_*` variables now only give the initial values. On
  start, Norn writes them into config.yaml's `mqtt` section if it has none; from then on the
  file alone counts, and the variables no longer change anything. An existing setup keeps
  working: its broker moves into the file on the next start.

- Recordings: the boxes keep time with the video. A clip from the pre-recording buffer begins
  with a piece from a few seconds before its start, and the boxes ran that much late. With
  Norn looking only every 10 seconds or more, they no longer blink out between stills.

## 0.10.0 — 2026-11-20

- Norn's AI: fewer false alarms from things that don't move. A street lamp's glow in infrared
  was a "person" all night (80 clips on one camera): its narrow box wobbled enough to count as
  moving, and it came back as new after each time it dropped under the certainty. Moving now
  means its middle shifted by a third of its size (or its size doubled); a still object is
  remembered for 10 minutes out of sight; one seen again after a long gap is confirmed anew.
- Recordings: the player draws the boxes of what Norn's AI found during a clip, with how sure it
  was, over the video (not into it); a Boxes button hides them. They are kept next to the clip
  (`.objects.json`), from before its trigger too.
- Settings: "Default" says what it is: "Default (Off)", "Default (5 min)", and the triggers and
  times say "Default: …" when a camera or circle has its own.
- The detection badge on the video: "Person, Motion (Norn)", or "Person (Norn) · Motion
  (camera)" when they differ; the clip's title says "Person (Norn)".
- Camera page: the tabs beside the video are never taller than the room below their top, so
  only they scroll, not the page as well.

## 0.9.0 — 2026-11-19

- Sign-in, new: add the first user in Settings → Users and Norn asks everyone to sign in, the
  web app, the API and its WebSockets alike. Two roles: admins change everything; viewers
  watch, steer, record and see the recordings, but change no settings. Settings → Account
  lists the signed-in devices (sign out one, or all) and makes API tokens (`Authorization:
  Bearer norn_...`) for scripts and webhooks. Passwords are kept as scrypt hashes in
  config.yaml; after five wrong ones a name waits five minutes. HTTPS stays with a reverse proxy.
  Without users Norn stays open, as before.
- Notifications on phones and computers, new (web push): turn them on per device in
  Settings → Notifications, with a test button. Rules say what notifies (person, vehicle,
  animal, ...), from which cameras, how often and when (only while away, quiet hours); a
  device can narrow the cameras. With a picture of the moment; a tap opens the camera. On
  iPhone from the installed app (iOS 16.4 or newer).
- Add camera: Find cameras looks for ONVIF cameras in the network (WS-Discovery), or checks
  one address and says what answers there (Foscam/supra, ONVIF, Hikvision, Reolink), and
  fills in the form. Only requests that need no login and change nothing.
- Website: a tour of Norn with real screenshots; no more "early preview" and roadmap.

## 0.8.1 — 2026-11-18

- Phones: on Diagnostics and Help the back arrow sits on the title's line.
- Fewer repeats of where settings are kept: Help explains config.yaml once, with its path.

## 0.8.0 — 2026-11-18

- Camera page, new: the video at the camera's own shape (4:3 without black bars), never taller
  than the screen. Norn's AI draws what it sees on it: a box per person, vehicle or animal
  with its certainty, dashed where Norn ignores it (not confirmed yet, or not moving). A
  button on the video hides the boxes.
- Under the video, the switches used every day (infrared, day/night, the light, privacy, the
  camera's motion alarm, ...), and the activity: the clips of the last day, 3 days or week on
  a strip and as tiles, or the timeline of this camera. Beside it (on phones below it) the
  tabs Steer, Settings, Recording and Device; the tab is in the URL. Zoom buttons only for
  cameras that zoom.
- Recordings, new: Events first (clips close together form one event, with Play all, Keep and
  Delete), a heat map of the last day, 3 days or week, then Timeline, Continuous and
  Pictures, one filter row for all of them. The timeline has a playhead: the moment shown, as
  a line through every track, that stays put while the window moves.
- Who detected it: the badge on the video says "Person · camera", "· Norn" or both, and clips
  note it. When a camera's own AI reports a person, vehicle or animal, Norn's AI looks too
  (`check_camera`, "The cameras' own AI" on Triggers): clips it didn't confirm are marked as
  likely false alarms, or, with "Only if Norn agrees", don't record at all.
- Detection: the boxes of a still object (a sheet on a chair in infrared, a parked car) no
  longer count as moving because they wobble, so they stop starting clips after a minute.
  Certainty and "confirm after" can be set per camera, the certainty in percent everywhere.
- supra and other Foscam-compatible cameras: an Infrared control (off, or auto in the dark).
- Phones: Diagnostics, Help and Install open from a menu in Settings, with a way back; the
  header keeps its install button on the Help page.

## 0.7.3 — 2026-11-18

- MQTT is set in config.yaml (`mqtt:`) or in Settings → MQTT: on or off, broker, user, password,
  topic prefix, discovery and stills. The NORN_MQTT* environment variables are its defaults.
  Norn connects again when the settings change, without a restart.

## 0.7.2 — 2026-11-18

- Reolink: the sensitivity and the delay of the camera's AI for each kind it detects (person,
  animal, ...) are controls under Alarm. A delay of a few seconds keeps short false alarms at
  night (insects in the infrared light) from recording.
- Detection by Norn: `confirm_seconds` ("Confirm after" in Triggers): an object counts only once
  Norn has seen it that long.
- The drivers share one way of sending requests and reporting network errors and refused logins.
- CPU readings are steady: the hub measures at most every 4 s, so two pages polling at once no
  longer see tiny, jumpy windows.

## 0.7.1 — 2026-11-18

Fixes from a review of the whole code:

- config.yaml: a save from the web app no longer overwrites a hand edit made just before, or a
  file with an error (which could empty it); comments inside presets, schedules and removed
  cameras stay where they belong; error messages never show a password.
- Recording: a detection while a clip is being finished starts a new clip instead of getting
  lost; clips have a length limit with pre-recording too; a failing FFmpeg start is retried; the
  hour the clocks go back no longer overwrites recordings.
- MQTT: an error in config.yaml, or a camera that is offline at start, no longer removes devices
  and sensors from Home Assistant; a circle's record button records on every camera even if one
  fails; `NORN_MQTT_PREFIX` is checked at start.
- go2rtc: with an external go2rtc, Norn leaves streams it didn't make alone; a stream that
  failed to sync is retried.
- Cameras: ONVIF and UniFi cameras that are offline when Norn starts get their video once they
  are back; Axis day and night were swapped; Dahua diagonal moves; Reolink closes its connection
  when a camera is edited or removed; Tapo pauses after a failed login instead of locking the
  account; Hikvision person and vehicle detections can be triggers.
- Web app: the timeline keeps working after filtering by camera; turning a patrol off sticks;
  "Save this view" no longer replaces a preset of the same name; Away's home switch works when
  the server's time zone differs; players close their connection when they are gone; the pan
  and tilt pad works with the keyboard.

## 0.7.0 — 2026-11-17

- Home Assistant over MQTT: with `NORN_MQTT` set to a broker, each camera appears in Home
  Assistant by itself (MQTT discovery) with sensors for its detections, recording and whether
  it is online, buttons to record and stop a clip, its Norn presets, and its controls as
  switches, selects, numbers and buttons. Away mode is a switch both ways, and each circle has a
  record button. With `NORN_MQTT_STILLS`, each camera also sends its still every so many
  seconds, as a camera entity. Other home automation can use the same topics (`norn/...`); see
  the README.
- MQTT in Diagnostics: whether Norn is connected to the broker, why not, and the last command
  that failed. In Home Assistant a failed command shows as the Norn device's "Last error", and
  the entity returns to the real state; the controls, presets and still of a camera that doesn't
  answer are unavailable.

## 0.6.1 — 2026-11-17

- Phone: the page no longer moves sideways a little, which also made the top and bottom bars
  shift while scrolling (the Save bar on Away, Triggers and Settings was 4 px too wide). The
  Save bar sticks right below the lower top bar again.
- Away, Triggers and Settings: Save and Discard sit beside the page's headline, and the
  headline stays below the top bar while scrolling (with Settings' tabs), instead of a separate
  bar that stuck halfway down. Away's own "At home" chip is gone: the top bar's switch shows it.

## 0.6.0 — 2026-11-17

- Recordings timeline: the gaps between camera tracks point, press and drag like the tracks.
- Recordings timeline on a phone: scrolling the page over the timeline no longer changes the
  moment above. Like the mouse's pointing and dragging, a finger now does one thing at a time:
  dragging along the tracks (or a tap) picks the moment, dragging the times below the tracks
  moves the window. The time labels no longer run into each other.
- Recordings timeline: a tap or click on a trigger icon opens its clip (on a phone it no longer
  only picked the moment). On a phone the cameras at the moment show two to a row, the thumbnail
  strip is left out and the detection chips scroll sideways, so the tracks stay in view.
- Top bar: two small gauges, like a battery, for how full the recordings disk is and how busy the
  CPU is; they link to Diagnostics. Storage left the Recordings page (it is in Diagnostics).
- Install the app: a button in the top bar while Norn doesn't run as an installed app. It opens
  the browser's install dialog where there is one, else Help's new section on how to do it: for
  Safari (Share, Add to Home Screen; on a Mac File, Add to Dock), and why a browser can't when Norn
  is open over plain HTTP (browsers install apps only from HTTPS). Settings links to it on a phone.
- Top bar: Home and Away are a switch now, a house on the left and a plane on the right; the
  button that said "Home" looked like a link to the start page. The connection is just its dot.
- Less height above the content: a lower top bar, smaller page titles, and the sentence under a
  title only where there is room; the camera chips on Recordings stay on one line.

## 0.5.0 — 2026-11-16

- Triggers: a page of its own for what makes Norn record (detections and their schedule, clip
  length, pre-recording, pictures) and Norn's detection, with a list of the circles, cameras and
  presets that set their own. Settings keeps storage, continuous files and firmware.
- Cameras can set their own clip length; pan/tilt presets their own triggers, clip length and
  pre-recording, which count while the camera is at the preset
  (`PUT /api/cameras/<id>/presets/<preset>/recording`).
- Camera page: the pan/tilt pad stays beside the video; recent recordings, recording &
  triggers, controls and the device fold up below it. A camera's recording settings moved there
  from its edit page.
- Circle page: the cameras first, Record all in the title line, the settings folded below.
- A record button on every camera's video: on Live, in circles and on its page.
- Home Assistant: a Connect panel on each camera's page with its stream and picture addresses,
  the API calls to record, turn and set controls, and a `configuration.yaml` to copy.
  `NORN_RTSP_SHARE=1` serves the RTSP streams to the network.

## 0.4.0 — 2026-11-16

- Timeline: every camera at one moment, above the tracks. Move along the tracks: each tile
  shows the video frame then if a recording runs (`GET /api/recordings/<id>/frame?at=`), else
  the newest picture or thumbnail before it, with how long before. Click a tile to open it
  there.

## 0.3.1 — 2026-11-16

- Docker image: Norn's own object detection works when the container runs as a user other
  than root (the model folders weren't readable).

## 0.3.0 — 2026-11-16

- Instant live video: Norn keeps the newest keyframe of a stream, and what followed, ready.
  A new viewer's picture appears in about 0.1 s instead of waiting up to a few seconds for
  the camera's next keyframe; stills come from it at once too. By default for the stream the
  Live page shows; "Instant start" per stream in the camera's settings (`ready_streams`).
  Other streams are kept while watched and 5 minutes after.
- Replace a Norn preset with what the camera shows now (and the preset's settings as they are
  now): a button beside the star, with a second tap to confirm. Same name, same camera slot.
- A default preset whose slot the camera no longer has (deleted on the camera) isn't steered
  to any more; the log says to save the view again.
- Reolink: the camera's preset list is read anew each time; deleted or renamed presets no
  longer linger under their old names.
- config.yaml: a camera's presets or lists written by the app land in its block, not below
  the example comments at the end of the file.
- Colours: the detection badge on the video is dark glass with a teal dot, like the REC
  badge; "Update available" and the default preset's star use the accent. Orange is left
  for warnings.

## 0.2.0 — 2026-11-16

- New tabs: Cameras (the list, with rows you can click, and circles), Away, Diagnostics (version,
  go2rtc, resources, storage, log) and Help (webhook, config file, links). Settings has sub-tabs
  Recording, Detection and Firmware, with Save at the top. The list of camera drivers is gone.
- Live: Auto, HD, SD or Stills for all tiles, remembered per browser; each tile shows the
  quality that plays.
- Arrange the cameras on the Live page by dragging or with arrows; the order is saved in
  config.yaml, each camera with its comments (`PUT /api/camera-order`).
- A default Norn preset per camera (the star on a preset): the camera returns there when
  nothing else steers it: no patrol in its schedule, no hold after a hand move (at least 30 s)
  or a reaction, no following. Star and delete show on hover; on touch screens always, and
  deleting takes a second tap.
- Pan/tilt: commands are sent in order, so a quick tap can't leave the camera turning to its
  end stop; a move stops by itself after 8 s without a new command (holding renews it); the
  camera stops when the page loses focus; the arrow keys steer only over the video or the pad.
- Adaptive quality is calmer: no switching while a stream starts, a freeze must last two
  checks, and a stream that played isn't taken for one that never starts.
- No more "Exception in ASGI application" tracebacks in the log when a browser closes a video
  connection (switching quality, leaving the page).

## 0.1.0 — 2026-11-16

The first version, an early preview.

- Live video in the browser through go2rtc: WebRTC, with MSE and HLS as fallbacks.
- Camera drivers with capabilities and controls; the web app builds its controls from them.
  Drivers: `demo` (a test pattern with pretend controls) and `rtsp`.
- Pan, tilt, zoom and presets, hold to move, also with the arrow keys.
- Recording without re-encoding: continuous files and triggered clips, with thumbnails, in day
  folders. A webhook starts clips.
- Cameras in `config.yaml`, edited by hand or in the app, with comments kept.
- One Docker image with go2rtc and FFmpeg, for amd64 and arm64; the PyPI package `norn-hub`.
- Drivers `foscam` (the CGI interface of supra, early INSTAR, Wansview: MJPEG, pan/tilt,
  presets, image settings), `hikvision` (ISAPI: day/night, WDR, flip, colour, motion detection,
  firmware upload), `onvif` (any ONVIF camera: PTZ, presets, imaging) and `reolink` (on ONVIF).
- MJPEG cameras: the player shows MJPEG frames, the recorder encodes them to H.264.
- Device status: Norn reads each camera every 5 minutes (model, firmware, uptime, ...), shows
  offline cameras, and compares the firmware with a catalogue of the latest versions.
- Firmware updates from a file (Hikvision, Axis), one click where the driver finds firmware
  online (Reolink, Tapo), an `auto_update` setting per camera, and a daily check.
- `reolink` uses Reolink's app protocol (Baichuan, port 9000) through reolink_aio, so it works
  with the camera's HTTP API off: IR, status light, siren, day/night, auto-tracking, motion
  sensitivity, HTTP/HTTPS switches, and firmware download and upload.
- New drivers `dahua` (Amcrest, Lorex), `axis`, `foscam-hd`, `tapo` and `unifi`, written from
  the vendors' APIs and not yet tested on real cameras.
- Settings are editable in the app: recording, pre-recording, pictures, firmware check interval.
- Three storage stages: a RAM buffer per camera, so clips start before their trigger; temporary
  storage for what is being recorded; the recordings folder for finished files. Settings shows
  what each holds, and the CPU and memory of Norn, go2rtc and each FFmpeg.
- Camera detections as triggers: motion and AI events pushed by Reolink cameras (person,
  animal, ...), the Hikvision alert stream, and the alarm of supra/Foscam cameras. A clip runs
  while the detection lasts; a circle can record all its cameras together. A live badge shows
  what each camera detects.
- Norn presets for pan/tilt cameras: a camera preset slot plus settings to apply there, with a
  picture; saved from the camera page. Patrol through them (in turn or at random, a dwell
  time, a schedule), reactions (a detection somewhere turns a camera to a preset for a while),
  and following people (the camera's own tracking, else Norn's person detection).
- Logging to the console, a rotating file and the Settings page; credentials are scrubbed.
- The timeline shows what started each clip as an icon, and finds the clips that saw a
  person, a vehicle, ...
- Camera passwords never leave Norn through the API: secret options are left out of responses,
  passwords in addresses show as •••, and a save without them keeps the stored ones.
- Storage limits besides the age: a size limit and a minimum of free disk space; the oldest
  automatic recordings go first. The forecast says when a limit is reached.
- Recordings can be pinned (kept whatever the limits) and downloaded, from the tile or the
  big view.
- Adaptive quality: the player steps down (HD, SD, Low) when the connection struggles and up
  again after a calm. Norn probes each camera's streams (also third and fourth ones) and
  whether they work at the same time; each stream can be switched on or off (one at a time
  where the camera can't do more). A transcoded low stream exists only when a camera has no
  small one, and go2rtc runs it only while someone watches.
- A button to the camera's own web page, when it has one that answers.
- Norn's own detection on stills: motion (comparing stills, no extra packages) and people,
  vehicles and animals (YOLOX on ONNX Runtime, the optional extra `norn-hub[detect]`, in the
  Docker image). Things that stand still stop counting. Labels are defined once (labels.py);
  every source's own names map onto them.
- Still streams: a camera as a slow stream of stills (keyframes only, or every frame), shared
  by detection and the web app, idle when nobody watches. The Live page can show stills
  instead of video; the player shows the newest still at once while the video starts.
- Schedules for triggers (time windows per day, also past midnight), globally, per circle or
  per camera; and away mode for holidays, switched in the header or planned, with its own
  triggers and pictures.
- A storage forecast per trigger and camera: bytes per day, the size it levels off at, and when
  the disk is full; measured from recordings, estimated from the bitrate before.
- Pictures on a timer (trigger `interval`), globally, per circle or per camera.
- Automatic recordings expire after the retention time, shown as a ring on each; clips recorded
  by hand stay. Recordings have a delete button.
- A timeline of all recordings with thumbnails, at 1 hour, 6 hours, a day or a week.
- Circles: groups of cameras with one trigger (and webhook), shared settings, and the controls
  they have in common set on all at once.
- Camera pages fold their panels; long choices become dropdowns.
- Controls are cached: the server keeps them warm, the browser remembers them, so a camera page
  opens complete.
