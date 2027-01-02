<script lang="ts">
	// Add or edit a camera. The driver's option fields come from its JSON schema.
	import { api, type Camera, type Driver, type FoundCamera, type JsonSchemaProperty } from '../api';
	import { slugify } from '../format';
	import { store } from '../state.svelte';
	import { tick, untrack } from 'svelte';
	import FindCameras from './FindCameras.svelte';
	import StreamSettings from './StreamSettings.svelte';

	interface Props {
		camera?: Camera;
		onsaved: (camera: Camera) => void;
	}
	let { camera, onsaved }: Props = $props();

	// The form edits a copy; the page re-creates it ({#key}) for another camera.
	const initial = untrack(() => camera);

	let drivers = $state<Driver[]>([]);
	let driverName = $state(initial?.driver ?? 'rtsp');
	let name = $state(initial?.name ?? '');
	let id = $state(initial?.id ?? '');
	let idEdited = $state(false);
	let enabled = $state(initial?.enabled ?? true);
	let options = $state<Record<string, string>>(
		Object.fromEntries(Object.entries(initial?.options ?? {}).map(([k, v]) => [k, String(v ?? '')]))
	);
	let streams = $state<string[] | null>(initial?.stream_selection ?? null);
	let ready = $state<string[] | null>(initial?.ready_streams ?? null);
	let saving = $state(false);
	let error = $state('');

	const driver = $derived(drivers.find((d) => d.name === driverName));
	const fields = $derived(Object.entries(driver?.options.properties ?? {}));
	const required = $derived(new Set(driver?.options.required ?? []));

	$effect(() => {
		api.drivers().then((d) => (drivers = d));
	});

	$effect(() => {
		if (!camera && !idEdited) id = slugify(name);
	});

	// Selects start at the driver's default; text fields show it as their placeholder.
	$effect(() => {
		for (const [key, prop] of fields) {
			if (options[key] === undefined && prop.default != null && enumOf(prop))
				options[key] = String(prop.default);
		}
	});

	function enumOf(prop: JsonSchemaProperty): string[] | undefined {
		return prop.enum ?? prop.anyOf?.find((p) => p.enum)?.enum;
	}

	/** A field's value for config.yaml: none when empty or the default, numbers as numbers. */
	function optionValue(prop: JsonSchemaProperty, text: string | undefined): unknown {
		const value = text?.trim();
		if (!value || (prop.default != null && value === String(prop.default))) return undefined;
		const type = prop.type ?? prop.anyOf?.find((p) => p.type && p.type !== 'null')?.type;
		if (type === 'integer' || type === 'number') {
			const n = Number(value);
			return Number.isFinite(n) ? n : value; // not a number: the server says what's wrong
		}
		return value;
	}

	/** A password Norn has but never sends back: left empty, it stays as it is. */
	function stored(key: string): boolean {
		return !!initial?.secrets?.includes(key);
	}

	function isSecret(key: string): boolean {
		return /pass|secret|token/i.test(key);
	}

	// A camera found in the network: its type and address go into the form; the password is
	// what's left to type (the field gets the focus).
	let form = $state<HTMLFormElement | null>(null);
	async function pick(found: FoundCamera) {
		const known = drivers.find((d) => d.name === found.driver);
		driverName = known ? found.driver : 'onvif';
		const props = (known ?? drivers.find((d) => d.name === 'onvif'))?.options.properties ?? {};
		const next: Record<string, string> = { host: found.host };
		// The port found is ONVIF's; other drivers' `port` means their own (HTTP, ...): their default.
		if (driverName === 'onvif' && props.port && found.port !== props.port.default)
			next.port = String(found.port);
		options = next;
		if (!name.trim())
			name =
				[found.manufacturer, found.hardware].filter(Boolean).join(' ') || found.name || found.host;
		await tick();
		const field = form?.querySelector<HTMLInputElement>('input[type="password"]');
		field?.scrollIntoView({ behavior: 'smooth', block: 'center' });
		field?.focus({ preventScroll: true });
	}

	async function submit(e: SubmitEvent) {
		e.preventDefault();
		error = '';
		saving = true;
		const body: Record<string, unknown> = {
			name,
			driver: driverName,
			enabled,
			// What it records is set on its page; it stays as it is now.
			record: camera?.record ?? 'off',
			record_stream: camera?.record_stream ?? 'main',
			auto_update: camera?.auto_update ?? false,
			picture_seconds: camera?.picture_seconds ?? null,
			triggers: camera?.triggers ?? null,
			schedule: camera?.schedule ?? null,
			detection: camera?.detection ?? null,
			clip_seconds: camera?.clip_seconds ?? null,
			prebuffer_seconds: camera?.prebuffer_seconds ?? null,
			streams,
			ready_streams: ready
		};
		for (const [key, prop] of fields) {
			const value = optionValue(prop, options[key]);
			if (value !== undefined) body[key] = value;
		}
		try {
			const saved = camera
				? await api.updateCamera(camera.id, body)
				: await api.addCamera({ id, ...body });
			store.refresh();
			onsaved(saved);
		} catch (err) {
			error = err instanceof Error ? err.message : String(err);
		} finally {
			saving = false;
		}
	}
</script>

{#if !camera}
	<div class="mb-6"><FindCameras {drivers} onpick={pick} /></div>
{/if}

<form class="space-y-6" onsubmit={submit} bind:this={form}>
	{#if !camera}
		<fieldset>
			<legend class="label">Type</legend>
			<div class="grid gap-2 sm:grid-cols-2">
				{#each drivers as d (d.name)}
					<label
						class="flex cursor-pointer flex-col gap-1 card p-4 transition has-[:checked]:border-accent/60 has-[:checked]:bg-accent/10"
					>
						<input type="radio" class="sr-only" bind:group={driverName} value={d.name} />
						<span class="text-sm font-semibold">{d.label}</span>
						<span class="text-xs text-muted">{d.description}</span>
					</label>
				{/each}
			</div>
		</fieldset>
	{/if}

	<div class="grid gap-4 sm:grid-cols-2">
		<div>
			<label class="label" for="cam-name">Name</label>
			<input id="cam-name" class="input" bind:value={name} required placeholder="Front door" />
		</div>
		<div>
			<label class="label" for="cam-id">ID</label>
			<input
				id="cam-id"
				class="input font-mono"
				bind:value={id}
				oninput={() => (idEdited = true)}
				disabled={!!camera}
				required
				pattern="[a-z0-9][a-z0-9\-]*"
				title="Lowercase letters, digits and dashes"
			/>
			<p class="mt-1 text-xs text-muted">
				The key in config.yaml and the folder of its recordings.
			</p>
		</div>
	</div>

	{#each fields as [key, prop] (key)}
		{@const choices = enumOf(prop)}
		<div>
			<label class="label" for="opt-{key}">
				{prop.title ?? key}
				{#if !required.has(key)}<span class="font-normal text-muted"> · optional</span>{/if}
			</label>
			{#if choices}
				<select id="opt-{key}" class="input" bind:value={options[key]}>
					{#each choices as choice (choice)}
						<option value={choice}>{choice}</option>
					{/each}
				</select>
			{:else}
				<input
					id="opt-{key}"
					class="input font-mono text-[13px]"
					type={isSecret(key) ? 'password' : 'text'}
					bind:value={options[key]}
					required={required.has(key) && !stored(key)}
					placeholder={stored(key)
						? 'Unchanged (type to replace)'
						: prop.default != null
							? String(prop.default)
							: ''}
					autocomplete="off"
					spellcheck="false"
				/>
			{/if}
			{#if prop.description}<p class="mt-1 text-xs text-muted">{prop.description}</p>{/if}
		</div>
	{/each}

	<div class="divide-y divide-line card">
		{#if initial && initial.stream_options.length}
			<StreamSettings camera={initial} bind:value={streams} bind:ready />
		{/if}
		<label class="flex cursor-pointer items-center justify-between gap-4 px-5 py-3.5">
			<span>
				<span class="block text-sm font-medium">Enabled</span>
				<span class="block text-xs text-muted"
					>A disabled camera stays in the config but doesn't connect.</span
				>
			</span>
			<input type="checkbox" role="switch" class="switch" bind:checked={enabled} />
		</label>
	</div>

	{#if error}
		<p class="rounded-xl bg-danger/10 px-4 py-3 text-sm text-danger">{error}</p>
	{/if}

	<div class="flex justify-end gap-2">
		<button type="button" class="btn-ghost" onclick={() => history.back()}>Cancel</button>
		<button type="submit" class="btn-primary" disabled={saving}>
			{saving ? 'Saving…' : camera ? 'Save' : 'Add camera'}
		</button>
	</div>
</form>
