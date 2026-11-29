<script lang="ts">
  import { app } from '../lib/state.svelte';
  import { setBasemap, setTerrain, setExtrude } from '../lib/map';
  import type { Mode, Kind, Basemap, USView } from '../lib/types';
  import { PALETTES, setPalette, type PaletteName } from '../lib/colors';

  let open = $state(typeof window !== 'undefined' ? window.innerWidth > 700 : true);

  const modes: { id: Mode; label: string; hint: string }[] = [
    { id: 'margin', label: 'Winner', hint: 'Who won, shaded by margin (1)' },
    { id: 'turnout', label: 'Turnout', hint: 'Share of registered voters who voted (2)' },
    { id: 'swing', label: 'Shift', hint: 'US: change in margin, 2020 → 2024 (3)' },
    { id: 'density', label: 'Density', hint: 'US: votes cast per km² (4)' },
  ];
  const kinds: { id: Kind; label: string; hint: string }[] = [
    { id: 'primary', label: 'Main', hint: 'The election that decides who governs' },
    { id: 'exec', label: 'President', hint: 'Latest presidential / head-of-state election' },
    { id: 'leg', label: 'Legislature', hint: 'Latest parliamentary / lower-house election' },
  ];
  const usViews: { id: USView; label: string; hint: string }[] = [
    { id: 'house26', label: 'House ’26', hint: '2026 midterms: House results by congressional district' },
    { id: 'senate26', label: 'Senate ’26', hint: '2026 midterms: Senate races by state' },
    { id: 'gov26', label: 'Gov ’26', hint: '2026 governor races by state' },
    { id: 'pres24', label: 'Pres ’24', hint: '2024 presidential: states, counties and precincts' },
  ];
  function pickMode(m: Mode) {
    if ((m === 'swing' || m === 'density') && app.us !== 'pres24') app.us = 'pres24';
    app.mode = m;
  }
  const bases: { id: Basemap; label: string }[] = [
    { id: 'dark', label: 'Dark' },
    { id: 'light', label: 'Light' },
    { id: 'satellite', label: 'Satellite' },
  ];
</script>

<div class="controls glass" class:collapsed={!open}>
  <button class="toggle" onclick={() => (open = !open)} aria-expanded={open} title="Map options">
    <svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path d="M4 6h10M18 6h2M4 12h4M12 12h8M4 18h12M20 18h0" stroke="currentColor" stroke-width="2" stroke-linecap="round" /><circle cx="16" cy="6" r="2" fill="none" stroke="currentColor" stroke-width="2" /><circle cx="10" cy="12" r="2" fill="none" stroke="currentColor" stroke-width="2" /><circle cx="18" cy="18" r="2" fill="none" stroke="currentColor" stroke-width="2" /></svg>
    {#if !open}<span>Options</span>{/if}
  </button>
  {#if open}
    <div class="group">
      <div class="label">Color by</div>
      <div class="seg">
        {#each modes as m}
          <button class:on={app.mode === m.id} title={m.hint} onclick={() => pickMode(m.id)}>{m.label}</button>
        {/each}
      </div>
    </div>
    <div class="group">
      <div class="label">United States</div>
      <div class="seg">
        {#each usViews as u}
          <button class:on={app.us === u.id} title={u.hint} onclick={() => { app.us = u.id; if (u.id !== 'pres24' && (app.mode === 'swing' || app.mode === 'density')) app.mode = 'margin'; }}>{u.label}</button>
        {/each}
      </div>
    </div>
    <div class="group">
      <div class="label">Other countries</div>
      <div class="seg">
        {#each kinds as k}
          <button class:on={app.kind === k.id} title={k.hint} onclick={() => (app.kind = k.id)}>{k.label}</button>
        {/each}
      </div>
    </div>
    <div class="group">
      <div class="label">Basemap</div>
      <div class="seg">
        {#each bases as b}
          <button class:on={app.basemap === b.id} onclick={() => setBasemap(b.id)}>{b.label}</button>
        {/each}
      </div>
    </div>
    <div class="group toggles">
      {#if app.us === 'pres24'}<label title="Extrude US counties and precincts by vote density"><input type="checkbox" checked={app.extrude} onchange={(e) => setExtrude(e.currentTarget.checked)} /> 3D votes</label>
      <label title="Bubbles sized by raw vote margin (US)"><input type="checkbox" bind:checked={app.bubbles} /> Bubbles</label>{/if}
      {#if app.us !== 'pres24'}<label title="Gold outline on seats that changed party"><input type="checkbox" bind:checked={app.flips} /> Flips</label>{/if}
      <label title="3D terrain"><input type="checkbox" checked={app.terrain} onchange={(e) => setTerrain(e.currentTarget.checked)} /> Terrain</label>
    </div>
    <div class="group">
      <div class="label">Colors</div>
      <div class="seg">
        {#each Object.entries(PALETTES) as [id, p]}
          <button class:on={app.palette === id} onclick={() => { setPalette(id as PaletteName); app.palette = id as PaletteName; }}>
            <i class="sw" style:background="linear-gradient(90deg, {p.rep} 0 50%, {p.dem} 50% 100%)"></i>{p.label}
          </button>
        {/each}
      </div>
    </div>
    <div class="group">
      <div class="label row"><span>Opacity</span><span class="faint tabular">{Math.round(app.opacity * 100)}%</span></div>
      <input class="range" type="range" min="0.2" max="1" step="0.05" bind:value={app.opacity} aria-label="Layer opacity" />
    </div>
    <div class="group links">
      <button class="link" onclick={() => (app.listOpen = true)}>Browse all countries <kbd>L</kbd></button>
      <button class="link" onclick={() => (app.aboutOpen = true)}>About &amp; data</button>
    </div>
  {/if}
</div>

<style>
  .controls { position: absolute; top: 14px; right: 14px; z-index: 6; width: 300px; padding: 10px 12px 12px; display: flex; flex-direction: column; gap: 10px; }
  .controls.collapsed { width: auto; padding: 6px; }
  .toggle { align-self: flex-end; display: flex; align-items: center; gap: 6px; background: none; border: 0; color: var(--muted); padding: 4px 6px; border-radius: 8px; }
  .collapsed .toggle { align-self: auto; }
  .toggle:hover { color: var(--text); background: rgba(255,255,255,.06); }
  .controls:not(.collapsed) .toggle { position: absolute; top: 6px; right: 6px; }
  .label { font-size: 11px; text-transform: uppercase; letter-spacing: 0.08em; color: var(--faint); margin-bottom: 5px; font-weight: 600; }
  .label.row { display: flex; justify-content: space-between; }
  .seg { display: flex; background: rgba(255,255,255,.05); border: 1px solid var(--line); border-radius: 10px; padding: 3px; gap: 2px; }
  .seg button { flex: 1; background: none; border: 0; padding: 6px 4px; border-radius: 7px; font-size: 12.5px; color: var(--muted); font-weight: 500; white-space: nowrap; }
  .seg button:hover { color: var(--text); }
  .seg button.on { background: rgba(122, 162, 255, 0.2); color: #fff; box-shadow: 0 0 0 1px rgba(122,162,255,.35) inset; }
  .sw { display: inline-block; width: 12px; height: 12px; border-radius: 50%; margin-right: 5px; vertical-align: -2px; }
  .toggles { display: flex; gap: 12px; flex-wrap: wrap; font-size: 13px; color: var(--muted); }
  .toggles label { display: flex; gap: 6px; align-items: center; cursor: pointer; }
  input[type='checkbox'] { accent-color: var(--accent); }
  .range { width: 100%; accent-color: var(--accent); }
  .links { display: flex; justify-content: space-between; border-top: 1px solid var(--line); padding-top: 9px; }
  .link { background: none; border: 0; color: var(--accent); font-size: 13px; padding: 0; display: flex; gap: 6px; align-items: center; }
  .link:hover { text-decoration: underline; }
  @media (max-width: 700px) {
    .controls { top: 62px; right: 10px; width: min(300px, calc(100vw - 20px)); max-height: 60vh; overflow: auto; }
  }
</style>
