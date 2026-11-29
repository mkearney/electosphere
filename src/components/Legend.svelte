<script lang="ts">
  import { app } from '../lib/state.svelte';
  import { data } from '../lib/data';
  import { MARGIN_STOPS, SWING_STOPS, TURNOUT_STOPS, DENSITY_STOPS, NO_DATA } from '../lib/colors';

  const inUS = $derived(app.center[0] > -170 && app.center[0] < -64 && app.center[1] > 17 && app.center[1] < 72 && !(app.center[1] > 49.5 && app.center[0] > -141));
  const BBOX: Record<string, [number, number, number, number]> = { CAN: [-141, 41.7, -52, 83], GBR: [-8.7, 49.8, 1.8, 60.9], DEU: [5.8, 47.2, 15.1, 55.1], AUS: [112, -44, 154, -10] };
  const subHere = $derived.by(() => {
    const [x, y] = app.center;
    return data.sub.layers.find((l) => {
      const b = data.meta[l.country]?.bbox ?? BBOX[l.country];
      return b && app.zoom >= l.minzoom - 0.3 && x >= b[0] && x <= b[2] && y >= b[1] && y <= b[3];
    });
  });

  function gradient(stops: [number, string][], log = false) {
    const lo = log ? 0 : stops[0][0];
    const hi = stops[stops.length - 1][0];
    const pos = (v: number) => (log ? (stops.findIndex((s) => s[0] === v) / (stops.length - 1)) * 100 : ((v - lo) / (hi - lo)) * 100);
    return `linear-gradient(90deg, ${stops.map(([v, c]) => `${c} ${pos(v).toFixed(1)}%`).join(', ')})`;
  }
</script>

<div class="legend glass">
  {#if app.mode === 'margin'}
    {#if subHere}
      <div class="title">{subHere.election}, by {subHere.unit.toLowerCase()}</div>
      <div class="chips">{#each Object.values(subHere.parties).slice(0, 8) as p}<span><i class="dot" style:background={p.color}></i>{p.name}</span>{/each}</div>
      <div class="sub">Colored by the winner in each district. Paler means a closer race.</div>
    {:else if app.zoom < 2.6 || !inUS}
      <div class="title">Winner of each country's {app.kind === 'exec' ? 'presidential' : app.kind === 'leg' ? 'legislative' : 'main national'} election</div>
      <div class="sub">Colored by the winning party. Paler means a closer race.</div>
    {:else}
      <div class="title">2024 US presidential margin</div>
      <div class="bar" style:background={gradient(MARGIN_STOPS)}></div>
      <div class="ticks tabular"><span>R+60</span><span>R+20</span><span>Even</span><span>D+20</span><span>D+60</span></div>
      <div class="sub">{app.zoom >= 7.8 ? 'By precinct (NYT). Alaska by state house district.' : app.zoom >= 5 ? 'By county' : 'By state'} · other countries by winning party</div>
    {/if}
  {:else if app.mode === 'turnout'}
    <div class="title">Turnout (share of registered voters)</div>
    <div class="bar" style:background={gradient(TURNOUT_STOPS)}></div>
    <div class="ticks tabular"><span>20%</span><span>40%</span><span>55%</span><span>65%</span><span>75%</span><span>85%</span></div>
  {:else if app.mode === 'swing'}
    <div class="title">Shift in US margin, 2020 → 2024</div>
    <div class="bar" style:background={gradient(SWING_STOPS)}></div>
    <div class="ticks tabular"><span>15 pts R</span><span>No change</span><span>15 pts D</span></div>
    <div class="sub">US states and counties only.</div>
  {:else}
    <div class="title">Votes cast per km² (US 2024)</div>
    <div class="bar" style:background={gradient(DENSITY_STOPS, true)}></div>
    <div class="ticks tabular">{#each DENSITY_STOPS as s}<span>{s[0] >= 1000 ? s[0] / 1000 + 'k' : s[0]}</span>{/each}</div>
  {/if}
  <div class="nodata"><span class="dot" style:background={NO_DATA}></span> No data</div>
</div>

<style>
  .legend { position: absolute; left: 50%; bottom: 18px; transform: translateX(-50%); z-index: 4; padding: 10px 14px; min-width: 300px; max-width: 420px; pointer-events: none; }
  .title { font-weight: 600; font-size: 12.5px; margin-bottom: 6px; }
  .sub { font-size: 11.5px; color: var(--muted); margin-top: 4px; }
  .bar { height: 10px; border-radius: 5px; box-shadow: 0 0 0 1px rgba(255,255,255,.12) inset; }
  .ticks { display: flex; justify-content: space-between; font-size: 10.5px; color: var(--muted); margin-top: 3px; }
  .chips { display: flex; flex-wrap: wrap; gap: 4px 10px; font-size: 11.5px; color: var(--muted); }
  .chips span { display: flex; align-items: center; gap: 5px; }
  .chips .dot { width: 9px; height: 9px; }
  .nodata { font-size: 10.5px; color: var(--faint); display: flex; align-items: center; gap: 4px; margin-top: 5px; }
  .nodata .dot { width: 8px; height: 8px; }
  @media (max-width: 900px) { .legend { display: none; } }
</style>
