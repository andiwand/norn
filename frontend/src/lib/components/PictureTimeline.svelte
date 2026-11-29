<script lang="ts">
	// One camera's track under an open picture: its pictures and clips along the time, with a
	// line at the picture shown. Like the big timeline: drag (or scroll sideways) to move in
	// time, pick a scale; a click (on a phone: dragging along the track) shows the picture
	// nearest that moment. On a phone the times below the track move the window.
	import { untrack } from 'svelte';
	import PeriodPicker from './PeriodPicker.svelte';
	import { api, type Recording } from '../api';
	import { store } from '../state.svelte';
	import ChevronLeft from '@lucide/svelte/icons/chevron-left';
	import ChevronRight from '@lucide/svelte/icons/chevron-right';
	import type { TimelineItem as Item } from './Moment.svelte';
	import {
		HOUR,
		SCALES,
		formatAt,
		nearest,
		startOf,
		tickLabel,
		ticks as timeTicks,
		windowTitle
	} from '../timeline';

	let {
		camera,
		at,
		onseek
	}: {
		camera: string;
		/** The picture shown, in ms. */
		at: number;
		/** Show this picture. */
		onseek: (r: Recording) => void;
	} = $props();

	const PICTURES = 600; // like the big timeline: the server thins them to about this many
	const BUCKETS = 400;

	let span = $state(6 * HOUR);
	let end = $state(Date.now());
	let items = $state.raw<Item[]>([]);
	let loading = $state(false);
	let laneWidth = $state(600);
	let lane = $state<HTMLElement>();
	let hover = $state<number | null>(null); // where a mouse points, 0..1

	const start = $derived(end - span);
	const x = (t: number) => ((t - start) / span) * 100;
	const timeAt = (fraction: number) => start + fraction * span;

	// The picture shown stays in the window: when it leaves (the previous or next one, a
	// different picture opened), the window centres on it.
	// Only the picture counts here, not the window: moving the window away from it is fine.
	$effect(() => {
		const t = at;
		untrack(() => {
			const edge = span / 20;
			if (t < start + edge || t > end - edge) end = Math.min(Date.now(), t + span / 2);
		});
	});

	// Loading: one span either side of the window, as the big timeline does.
	let loaded = { from: 0, to: 0, camera: '' };
	let sequence = 0;
	let failed = 0;
	async function load(force = false) {
		const id = camera;
		if (!force && loaded.camera === id && start >= loaded.from && end <= loaded.to) return;
		if (!force && Date.now() - failed < 5000) return;
		const range = { from: start - span, to: end + span, camera: id };
		const mine = ++sequence;
		loading = true;
		const data = await api
			.recordings({
				camera: id,
				since: new Date(range.from).toISOString(),
				until: new Date(range.to).toISOString(),
				limit: 20000,
				pictures: PICTURES
			})
			.catch(() => null);
		if (mine !== sequence) return;
		loading = false;
		if (!data) {
			failed = Date.now();
			return;
		}
		loaded = range;
		items = data.recordings.map((r) => {
			const t = startOf(r);
			return { r, t, end: t + (r.duration ?? 0) * 1000 };
		});
	}
	$effect(() => {
		void start;
		void camera;
		const timer = setTimeout(() => load(), 150);
		return () => clearTimeout(timer);
	});
	// New pictures and deletions: reload, at most every 10 seconds.
	$effect(() => {
		let timer: ReturnType<typeof setTimeout> | undefined;
		const off = store.on((e) => {
			if (!['recording.picture', 'recording.finished', 'recording.deleted'].includes(e.type))
				return;
			timer ??= setTimeout(() => {
				timer = undefined;
				load(true);
			}, 10_000);
		});
		return () => {
			off();
			clearTimeout(timer);
		};
	});

	const pictures = $derived(items.filter((i) => i.r.kind === 'picture'));
	const shown = $derived(items.filter((i) => i.end >= start && i.t <= end));
	const videos = $derived(shown.filter((i) => i.r.kind === 'video'));
	const marks = $derived.by(() => {
		const set = new Set<number>();
		for (const i of shown)
			if (i.r.kind === 'picture') set.add(Math.round((x(i.t) / 100) * BUCKETS));
		return [...set].map((b) => (b / BUCKETS) * 100);
	});
	const ticks = $derived(timeTicks(start, end, laneWidth));
	const title = $derived(windowTitle(start, end));
	const headIn = $derived(at >= start && at <= end);

	function move(by: number) {
		end = Math.min(Date.now(), end + by);
	}

	function setScale(next: number) {
		// Zoom around the picture shown.
		span = next;
		end = Math.min(Date.now(), at + next / 2);
	}

	/** Show the picture nearest the moment at `fraction` of the track. */
	function seek(fraction: number) {
		const best = nearest(pictures, timeAt(Math.min(1, Math.max(0, fraction))));
		if (best && Math.abs(best.t - at) > 0) onseek(best.r);
	}

	let drag: {
		x: number;
		y: number;
		end: number;
		moved: boolean;
		touch: boolean;
		pans: boolean;
	} | null = null;

	function fractionAt(e: PointerEvent): number | null {
		if (!lane) return null;
		const rect = lane.getBoundingClientRect();
		const fraction = (e.clientX - rect.left) / rect.width;
		return fraction < 0 || fraction > 1 ? null : fraction;
	}

	function down(e: PointerEvent) {
		if (e.button !== 0 || fractionAt(e) === null) return;
		(e.currentTarget as HTMLElement).setPointerCapture(e.pointerId);
		const touch = e.pointerType === 'touch';
		const axis = !!(e.target as Element).closest('[data-axis]');
		drag = { x: e.clientX, y: e.clientY, end, moved: false, touch, pans: !touch || axis };
	}

	function moveTo(e: PointerEvent) {
		if (!lane) return;
		const rect = lane.getBoundingClientRect();
		const fraction = (e.clientX - rect.left) / rect.width;
		if (drag && !drag.moved) {
			const dx = Math.abs(e.clientX - drag.x);
			const sideways = drag.touch ? dx > 10 && dx > Math.abs(e.clientY - drag.y) : dx > 4;
			if (sideways) drag.moved = true;
			else return;
		}
		if (drag?.moved && drag.pans) {
			end = Math.min(Date.now(), drag.end - ((e.clientX - drag.x) / rect.width) * span);
			hover = null;
			return;
		}
		// A finger dragging along the track scrubs through the pictures.
		if (drag?.moved) return seek(fraction);
		hover = fraction < 0 || fraction > 1 ? null : fraction;
	}

	function up(e: PointerEvent) {
		const started = drag;
		drag = null;
		const fraction = fractionAt(e);
		if (!started || started.moved || fraction === null) return;
		if (!started.pans || !started.touch) seek(fraction);
	}

	// Scrolling sideways (a trackpad, or Shift and the wheel) moves in time.
	function wheel(e: WheelEvent) {
		const dx = e.deltaX || (e.shiftKey ? e.deltaY : 0);
		if (!dx || !lane) return;
		e.preventDefault();
		move((dx / lane.clientWidth) * span);
	}
</script>

<div class="px-5 pt-1 pb-2">
	<div class="mb-2 flex flex-wrap items-center gap-2">
		<div class="flex items-center gap-1">
			<button class="icon-btn size-8" onclick={() => move(-span / 2)} aria-label="Earlier"
				><ChevronLeft class="size-4" /></button
			>
			<button
				class="icon-btn size-8"
				onclick={() => move(span / 2)}
				disabled={end >= Date.now() - 1000}
				aria-label="Later"><ChevronRight class="size-4" /></button
			>
		</div>
		<span class="min-w-0 text-xs font-semibold">{title}</span>
		{#if loading}<span class="text-xs text-muted">Loading…</span>{/if}
		<div class="ml-auto">
			<PeriodPicker options={SCALES} value={span} onpick={setScale} label="Scale" />
		</div>
	</div>

	<!-- svelte-ignore a11y_no_static_element_interactions -->
	<div
		class="relative touch-pan-y select-none"
		onpointerdown={down}
		onpointermove={moveTo}
		onpointerup={up}
		onpointercancel={() => (drag = null)}
		onpointerleave={() => (hover = null)}
		onwheel={wheel}
	>
		<div
			class="relative h-8 cursor-grab overflow-hidden rounded-lg bg-surface-2 active:cursor-grabbing"
		>
			{#each ticks.list as t (t)}
				<span class="absolute inset-y-0 w-px bg-line" style:left="{x(t)}%"></span>
			{/each}
			{#each videos as i (i.r.id)}
				<span
					class="absolute inset-y-1.5 rounded-[3px] {i.r.trigger === 'continuous'
						? 'bg-accent/35'
						: 'bg-accent/70'}"
					style:left="{Math.max(0, x(i.t))}%"
					style:width="max(3px, {Math.min(100, x(i.end)) - Math.max(0, x(i.t))}%)"
				></span>
			{/each}
			{#each marks as left (left)}
				<span class="absolute inset-y-2.5 w-[2px] rounded-full bg-accent-2" style:left="{left}%"
				></span>
			{/each}
		</div>

		{#if hover !== null}
			<span
				class="pointer-events-none absolute top-0 h-8 w-px -translate-x-1/2 bg-text/50"
				style:left="{hover * 100}%"
				aria-hidden="true"
			></span>
		{/if}
		{#if headIn}
			<!-- The picture shown. -->
			<span
				class="pointer-events-none absolute top-0 z-[2] h-8 w-0.5 -translate-x-1/2 rounded-full bg-text shadow-[0_0_0_1px_var(--bg)]"
				style:left="clamp(1px, {x(at)}%, calc(100% - 1px))"
				aria-hidden="true"
			></span>
		{/if}

		<!-- The axis; on a phone the handle that moves the window. -->
		<div
			class="relative mt-1 h-8 cursor-grab rounded-lg bg-surface-2/60 active:cursor-grabbing sm:h-5 sm:rounded-none sm:bg-transparent"
			data-axis
			bind:this={lane}
			bind:clientWidth={laneWidth}
		>
			{#each ticks.list as t (t)}
				<span
					class="absolute top-1/2 -translate-x-1/2 -translate-y-1/2 text-[10px] whitespace-nowrap text-muted tabular-nums sm:top-0 sm:translate-y-0"
					style:left="{x(t)}%">{tickLabel(t, ticks.step)}</span
				>
			{/each}
			{#if hover !== null}
				<span
					class="pointer-events-none absolute top-1/2 z-10 -translate-x-1/2 -translate-y-1/2 rounded-md bg-text px-1.5 py-0.5 text-[10px] font-medium whitespace-nowrap text-bg tabular-nums sm:top-0 sm:translate-y-0"
					style:left="clamp(2.75rem, {hover * 100}%, calc(100% - 2.75rem))"
					>{formatAt(timeAt(hover), span)}</span
				>
			{/if}
		</div>
	</div>
	{#if !loading && !pictures.length}
		<p class="mt-1 text-xs text-muted">No pictures near this one.</p>
	{/if}
</div>
