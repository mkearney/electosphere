<script lang="ts">
  import { onMount } from 'svelte';
  import { app } from './lib/state.svelte';
  import { loadAll } from './lib/data';
  import { setPalette } from './lib/colors';
  import { createMap, applyAll, writeHash, resetView, clearSelection, toggleSpin } from './lib/map';
  import Search from './components/Search.svelte';
  import Controls from './components/Controls.svelte';
  import Legend from './components/Legend.svelte';
  import Tooltip from './components/Tooltip.svelte';
  import Panel from './components/Panel.svelte';
  import CountryTable from './components/CountryTable.svelte';
  import About from './components/About.svelte';

  let mapEl: HTMLDivElement;
  let loaded = $state(false);
  let error = $state('');

  onMount(async () => {
    const pal = new URLSearchParams(location.hash.slice(1)).get('pal');
    if (pal === 'classic' || pal === 'colorblind') {
      setPalette(pal);
      app.palette = pal;
    }
    try {
      await loadAll();
      loaded = true;
      await createMap(mapEl);
    } catch (e) {
      console.error(e);
      error = e instanceof Error ? e.message : String(e);
    }
  });

  // Re-style the map whenever display state changes.
  $effect(() => {
    setPalette(app.palette);
    void [app.mode, app.kind, app.opacity, app.extrude, app.bubbles, app.us, app.flips];
    applyAll();
    writeHash();
  });

  function onKey(e: KeyboardEvent) {
    const t = e.target as HTMLElement;
    if (t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA')) return;
    if (e.key === '/') {
      e.preventDefault();
      (document.querySelector('#search-input') as HTMLInputElement)?.focus();
    } else if (e.key === 'Escape') {
      if (app.listOpen || app.aboutOpen) {
        app.listOpen = false;
        app.aboutOpen = false;
      } else clearSelection();
    } else if (e.key === 'r' || e.key === 'R') resetView();
    else if (e.key === 'l' || e.key === 'L') app.listOpen = !app.listOpen;
    else if (e.key === ' ') {
      e.preventDefault();
      toggleSpin();
    } else if (e.key === '1') app.mode = 'margin';
    else if (e.key === '2') app.mode = 'turnout';
    else if (e.key === '3') app.mode = 'swing';
    else if (e.key === '4') app.mode = 'density';
  }
</script>

<svelte:window onkeydown={onKey} />

<div class="map" bind:this={mapEl}></div>

{#if error}
  <div class="fatal glass">
    <h2>Couldn't start the globe</h2>
    <p>{error}</p>
    <p class="muted">Electosphere needs a browser with WebGL2.</p>
  </div>
{/if}

<header class="top">
  <button class="brand glass" onclick={resetView} title="Reset view (R)">
    <svg viewBox="0 0 64 64" width="26" height="26" aria-hidden="true"
      ><defs
        ><linearGradient id="lg" x1="0" y1="0" x2="1" y2="1"
          ><stop offset="0" stop-color="#3b6fd8" /><stop offset="1" stop-color="#d8343d" /></linearGradient
        ></defs
      ><circle cx="32" cy="32" r="28" fill="url(#lg)" /><path
        d="M4 32h56M32 4c10 9 10 47 0 56M32 4c-10 9-10 47 0 56M9 18h46M9 46h46"
        stroke="#fff"
        stroke-opacity=".55"
        stroke-width="2.5"
        fill="none"
      /></svg
    >
    <span>Electosphere</span>
  </button>
  {#if loaded}<Search />{/if}
</header>

{#if loaded}
  {#key app.palette}
    <Panel />
    <Legend />
  {/key}
  <Controls />
  <Tooltip />
  {#if app.listOpen}<CountryTable />{/if}
  {#if app.aboutOpen}<About />{/if}
{/if}

{#if !app.ready && !error}
  <div class="boot"><div class="spinner"></div><span>Loading the globe…</span></div>
{/if}
{#if app.loadingTiles && app.ready}
  <div class="tile-loading" aria-hidden="true"></div>
{/if}

<style>
  .map { position: absolute; inset: 0; }
  .top { position: absolute; top: 14px; left: 14px; display: flex; gap: 10px; align-items: flex-start; z-index: 5; pointer-events: none; }
  .top > :global(*) { pointer-events: auto; }
  .brand { display: flex; align-items: center; gap: 9px; padding: 8px 14px 8px 10px; font-family: var(--display); font-weight: 700; font-size: 17px; letter-spacing: 0.2px; border: 1px solid var(--line); }
  .boot { position: absolute; inset: 0; display: grid; place-content: center; justify-items: center; gap: 14px; color: var(--muted); z-index: 20; pointer-events: none; }
  .spinner { width: 34px; height: 34px; border-radius: 50%; border: 3px solid rgba(255,255,255,.12); border-top-color: var(--accent); animation: spin 0.9s linear infinite; }
  @keyframes spin { to { transform: rotate(360deg); } }
  .tile-loading { position: absolute; top: 0; left: 0; right: 0; height: 2px; z-index: 30; background: linear-gradient(90deg, transparent, var(--accent), transparent); background-size: 40% 100%; background-repeat: no-repeat; animation: slide 1.1s ease-in-out infinite; }
  @keyframes slide { from { background-position: -40% 0; } to { background-position: 140% 0; } }
  .fatal { position: absolute; top: 40%; left: 50%; transform: translate(-50%, -50%); padding: 24px; z-index: 40; max-width: 420px; }
  @media (max-width: 700px) {
    .top { left: 10px; right: 10px; top: 10px; }
    .brand span { display: none; }
  }
</style>
