// The time axis the timelines share: the scales, the tick marks and their labels.
import type { Recording } from './api';

export const HOUR = 3_600_000;
export const SCALES = [
	[HOUR, '1 h'],
	[6 * HOUR, '6 h'],
	[24 * HOUR, 'Day'],
	[7 * 24 * HOUR, 'Week']
] as const;

// Tick steps in minutes; the first that gives no more labels than fit.
const STEPS = [5, 15, 20, 30, 60, 120, 180, 360, 480, 720, 1440, 2880];

/** Tick marks between `start` and `end` (ms) on the local clock, about one per 72 px of
 * `width`, counted in calendar steps, so they stay on round times across a change to or from
 * summer time. `step` is in minutes. */
export function ticks(start: number, end: number, width: number): { list: number[]; step: number } {
	const span = end - start;
	// About 72 px per label (a time like "07:00 PM"), at most 8: on a phone fewer, so they don't
	// run into each other.
	const fit = Math.max(2, Math.min(8, Math.floor(width / 72)));
	const step = STEPS.find((m) => span / (m * 60_000) <= fit) ?? STEPS[STEPS.length - 1];
	const d = new Date(start);
	const advance = () => {
		if (step >= 1440) d.setDate(d.getDate() + step / 1440);
		else if (step >= 60) d.setHours(d.getHours() + step / 60);
		else d.setMinutes(d.getMinutes() + step);
	};
	if (step >= 1440) d.setHours(0, 0, 0, 0);
	else if (step >= 60) {
		d.setMinutes(0, 0, 0);
		d.setHours(Math.floor(d.getHours() / (step / 60)) * (step / 60));
	} else {
		d.setSeconds(0, 0);
		d.setMinutes(Math.floor(d.getMinutes() / step) * step);
	}
	const list: number[] = [];
	while (d.getTime() <= end && list.length < 50) {
		if (d.getTime() >= start) list.push(d.getTime());
		advance();
	}
	return { list, step };
}

/** A tick's label: the time, or the day at midnight and on day steps. */
export function tickLabel(at: number, step: number): string {
	const d = new Date(at);
	const midnight = d.getHours() === 0 && d.getMinutes() === 0;
	if (step >= 1440 || midnight) {
		return d.toLocaleDateString([], { weekday: 'short', day: 'numeric' });
	}
	return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

/** "Sun, Nov 29", or "Sat, Nov 28 – Sun, Nov 29" for a window across midnight. */
export function windowTitle(start: number, end: number): string {
	const day = (ms: number) =>
		new Date(ms).toLocaleDateString([], { weekday: 'short', month: 'short', day: 'numeric' });
	return day(start) === day(end) ? day(start) : `${day(start)} – ${day(end)}`;
}

/** A moment, with seconds on short scales. */
export function formatAt(ms: number, span: number): string {
	return new Date(ms).toLocaleString([], {
		weekday: 'short',
		hour: '2-digit',
		minute: '2-digit',
		second: span <= HOUR ? '2-digit' : undefined
	});
}

/** The recording in `list` that starts nearest `at` (ms); null for an empty list. */
export function nearest<T extends { t: number }>(list: T[], at: number): T | null {
	let best: T | null = null;
	for (const i of list) if (!best || Math.abs(i.t - at) < Math.abs(best.t - at)) best = i;
	return best;
}

/** When a recording starts, in ms. */
export const startOf = (r: Recording) => new Date(r.start).getTime();
