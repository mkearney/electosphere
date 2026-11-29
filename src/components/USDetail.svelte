<script lang="ts">
  import { data } from '../lib/data';
  import { map, selectState } from '../lib/map';
  import { compact, lead, num, pct, precinctName, shift } from '../lib/format';
  import { DEM, OTHER, REP, usMarginColor } from '../lib/colors';
  import type { Selection, USUnit } from '../lib/types';

  let { sel, embedded = false }: { sel: Selection; embedded?: boolean } = $props();

  const states = data.us?.states ?? {};
  const nat = data.us?.national;

  const unit = $derived.by((): (USUnit & { level: string }) | null => {
    if (sel.type === 'state') return { ...states[sel.st], level: 'state' };
    if (sel.type === 'county') return { ...sel.unit, level: sel.unit.st === 'AK' ? 'district' : 'county' };
    if (sel.type === 'precinct') {
      const p = sel.p;
      return { id: p.g, name: precinctName(p.g), st: '', dem: p.d, rep: p.r, tot: p.t, level: 'precinct' };
    }
    return null;
  });

  const parentState = $derived.by(() => {
    if (sel.type === 'county') return states[sel.unit.st];
    if (sel.type === 'precinct') return Object.values(states).find((s) => s.id === sel.p.g.slice(0, 2));
    return undefined;
  });

  const parentCounty = $derived.by((): USUnit | undefined => {
    if (sel.type !== 'precinct' || !map) return undefined;
    const fips = sel.p.g.slice(0, 5);
    const f = map.querySourceFeatures('us', { sourceLayer: 'counties', filter: ['==', ['get', 'id'], fips] })[0];
    return f ? (f.properties as unknown as USUnit) : undefined;
  });

  const m = (u: { dem: number; rep: number; tot: number }) => (u.dem - u.rep) / Math.max(u.tot, 1);
  const m20 = (u: USUnit) => (u.tot20 ? ((u.dem20 ?? 0) - (u.rep20 ?? 0)) / u.tot20 : null);

  const ladder = $derived(
    Object.values(states)
      .map((s) => ({ s, m: m(s) }))
      .sort((a, b) => a.m - b.m),
  );
  let showAll = $state(false);
  const close = $derived(showAll ? ladder : ladder.filter((x) => Math.abs(x.m) < 0.1));
</script>

{#if unit}
  <header class="hd">
    <div class="swatch" style:background={usMarginColor(unit.dem, unit.rep, unit.tot)}></div>
    <div>
      <h1>{unit.name}</h1>
      <div class="muted small">
        {#if unit.level === 'state'}2024 presidential · {unit.ev} electoral votes
        {:else if unit.level === 'precinct'}Precinct · {data.countyNames[(sel as { p: { g: string } }).p.g.slice(0, 5)] ?? ''}, {parentState?.name ?? ''}
        {:else}{unit.level === 'district' ? 'State house district' : 'County'} · {parentState?.name}{/if}
      </div>
    </div>
  </header>

  <div class="big">
    <div class="side d"><span class="nm">Harris</span><b class="tabular">{pct(unit.dem / unit.tot)}</b><span class="v tabular">{num(unit.dem)}</span></div>
    <div class="mg" style:color={unit.dem > unit.rep ? DEM : REP}>{lead(m(unit))}</div>
    <div class="side r"><span class="nm">Trump</span><b class="tabular">{pct(unit.rep / unit.tot)}</b><span class="v tabular">{num(unit.rep)}</span></div>
  </div>
  <div class="bar">
    <span style:width="{(unit.dem / unit.tot) * 100}%" style:background={DEM}></span>
    <span style:width="{(Math.max(0, unit.tot - unit.dem - unit.rep) / unit.tot) * 100}%" style:background={OTHER}></span>
    <span style:width="{(unit.rep / unit.tot) * 100}%" style:background={REP}></span>
  </div>
  <div class="row small muted tabular"><span>Other: {num(unit.tot - unit.dem - unit.rep)} ({pct((unit.tot - unit.dem - unit.rep) / unit.tot)})</span><span>Total: {num(unit.tot)}</span></div>

  <div class="facts">
    {#if unit.level === 'state'}
      <div><span>Electoral votes</span><b>{unit.ev_r ? `${unit.ev_r} Trump` : ''}{unit.ev_r && unit.ev_d ? ' · ' : ''}{unit.ev_d ? `${unit.ev_d} Harris` : ''}</b></div>
    {/if}
    {#if m20(unit) != null}
      <div><span>2020 margin</span><b>{lead(m20(unit))}</b></div>
      <div><span>Shift since 2020</span><b style:color={m(unit) - m20(unit)! > 0 ? DEM : REP}>{shift(m(unit) - m20(unit)!)}</b></div>
      <div><span>Turnout change</span><b>{unit.tot20 ? `${unit.tot >= unit.tot20 ? '+' : ''}${(((unit.tot - unit.tot20) / unit.tot20) * 100).toFixed(1)}%` : '—'}</b></div>
    {/if}
    {#if unit.aland}
      <div><span>Votes / km²</span><b>{num(unit.tot / (unit.aland / 1e6))}</b></div>
    {/if}
    {#if nat && unit.level === 'state'}
      <div><span>Share of US vote</span><b>{pct(unit.tot / nat.tot)}</b></div>
      <div><span>vs. national margin</span><b>{lead(m(unit) - m(nat))}</b></div>
    {/if}
  </div>

  {#if parentCounty}
    <h2>Compared with {parentCounty.name}</h2>
    <div class="cmp">
      <div><span class="muted">This precinct</span><b>{lead(m(unit))}</b></div>
      <div><span class="muted">County</span><b>{lead(m(parentCounty))}</b></div>
      <div><span class="muted">Precinct's share of county vote</span><b>{pct(unit.tot / parentCounty.tot, 2)}</b></div>
    </div>
  {/if}
  {#if parentState && unit.level !== 'state'}
    <h2>Compared with {parentState.name}</h2>
    <div class="cmp">
      <div><span class="muted">{unit.level === 'precinct' ? 'Precinct' : 'Here'}</span><b>{lead(m(unit))}</b></div>
      <div><span class="muted">State</span><b>{lead(m(parentState))}</b></div>
      <div><span class="muted">Difference</span><b>{lead(m(unit) - m(parentState))}</b></div>
    </div>
    <button class="link" onclick={() => selectState(parentState!.st)}>Open {parentState.name} →</button>
  {/if}

  {#if sel.type === 'precinct'}
    <p class="small muted note">
      {sel.p.o ? 'Official precinct boundary.' : 'Boundary estimated by The New York Times from voter-file locations.'}
      {#if sel.p.a}Area {sel.p.a < 1 ? sel.p.a.toFixed(2) : num(sel.p.a)} km².{/if}
      Data: <a href="https://github.com/nytimes/presidential-precinct-map-2024" target="_blank" rel="noopener">NYT precinct results</a>.
    </p>
  {:else}
    <p class="small muted note">County results compiled by <a href="https://github.com/tonmcg/US_County_Level_Election_Results_08-24" target="_blank" rel="noopener">Tony McGovern</a>. Zoom in for precincts.</p>
  {/if}
{/if}

{#if embedded && nat}
  <h2>States by margin</h2>
  <p class="small muted">The tipping-point state was Pennsylvania. States sorted from most Republican to most Democratic.</p>
  <ul class="ladder">
    {#each close as x (x.s.st)}
      <li>
        <button onclick={() => selectState(x.s.st)}>
          <span class="st">{x.s.name}</span>
          <span class="ev faint tabular">{x.s.ev}</span>
          <span class="track"><span class="mid"></span><span class="fill" style:background={x.m > 0 ? DEM : REP} style:left={x.m > 0 ? '50%' : `${50 + Math.max(-50, x.m * 125)}%`} style:width="{Math.min(50, Math.abs(x.m) * 125)}%"></span></span>
          <span class="lv tabular">{lead(x.m)}</span>
        </button>
      </li>
    {/each}
  </ul>
  <button class="link" onclick={() => (showAll = !showAll)}>{showAll ? 'Only close states' : 'Show all 51'}</button>
{/if}

<style>
  .hd { display: flex; gap: 12px; align-items: center; margin-bottom: 14px; padding-right: 26px; }
  .swatch { width: 14px; height: 40px; border-radius: 4px; flex: none; }
  h1 { font-family: var(--display); font-size: 22px; margin: 0; line-height: 1.15; }
  h2 { font-size: 11px; text-transform: uppercase; letter-spacing: 0.08em; color: var(--faint); margin: 18px 0 8px; }
  .small { font-size: 12px; }
  .big { display: flex; align-items: flex-end; justify-content: space-between; gap: 8px; }
  .side { display: flex; flex-direction: column; }
  .side.r { text-align: right; align-items: flex-end; }
  .side b { font-family: var(--display); font-size: 26px; line-height: 1.05; }
  .side.d b { color: var(--dem); }
  .side.r b { color: var(--rep); }
  .nm { font-size: 12px; color: var(--muted); }
  .v { font-size: 12px; color: var(--muted); }
  .mg { font-family: var(--display); font-weight: 700; font-size: 17px; padding-bottom: 18px; }
  .bar { display: flex; height: 10px; border-radius: 5px; overflow: hidden; margin: 8px 0 4px; background: rgba(255,255,255,.07); }
  .row { display: flex; justify-content: space-between; }
  .facts { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-top: 12px; }
  .facts div, .cmp div { background: rgba(255,255,255,.04); border: 1px solid var(--line); border-radius: 10px; padding: 8px 10px; display: flex; flex-direction: column; }
  .facts span { font-size: 11px; color: var(--muted); }
  .facts b { font-size: 14px; font-weight: 600; }
  .cmp { display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; margin-bottom: 8px; }
  .cmp span { font-size: 10.5px; }
  .cmp b { font-size: 14px; }
  .link { background: none; border: 0; color: var(--accent); font-size: 12.5px; padding: 0; margin-top: 4px; }
  .note { margin-top: 16px; line-height: 1.5; }
  .ladder { list-style: none; margin: 0 0 8px; padding: 0; }
  .ladder button { width: 100%; display: grid; grid-template-columns: 1fr 24px 110px 52px; align-items: center; gap: 8px; background: none; border: 0; padding: 4px 4px; border-radius: 6px; text-align: left; font-size: 12.5px; }
  .ladder button:hover { background: rgba(255,255,255,.05); }
  .st { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .track { position: relative; height: 8px; background: rgba(255,255,255,.06); border-radius: 4px; }
  .mid { position: absolute; left: 50%; top: -2px; bottom: -2px; width: 1px; background: rgba(255,255,255,.5); }
  .fill { position: absolute; top: 0; bottom: 0; border-radius: 3px; }
  .lv { text-align: right; font-weight: 600; }
</style>
