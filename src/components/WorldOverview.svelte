<script lang="ts">
  import { data } from '../lib/data';
  import { app } from '../lib/state.svelte';
  import { selectCountry, flyToBbox } from '../lib/map';
  import { electionFor } from '../lib/layers';
  import { ago, flag, pct, pctPts, num } from '../lib/format';
  import { DEM, REP } from '../lib/colors';
  import type { Country, Election } from '../lib/types';

  const countries = Object.values(data.world?.countries ?? {});
  const rows = $derived(
    countries
      .map((c) => ({ c, e: electionFor(c, app.kind) }))
      .filter((r): r is { c: Country; e: Election } => !!r.e),
  );
  const recent = $derived([...rows].sort((a, b) => b.e.date.localeCompare(a.e.date)).slice(0, 8));
  const closest = $derived(
    rows
      .filter((r) => r.e.margin_pct != null && r.e.margin_pct > 0 && !r.c.dependent && (r.e.entries[0]?.pct ?? 0) > 0 && r.e.entries.filter((x) => x.pct != null).length > 1)
      .sort((a, b) => (a.e.margin_pct ?? 99) - (b.e.margin_pct ?? 99))
      .slice(0, 6),
  );
  const us = data.us?.national;
  const sovereign = countries.filter((c) => !c.dependent).length;
  const name = (r: { c: Country; e: Election }) => r.e.winner.name ?? r.e.winner.leader ?? r.e.winner.party ?? '';
</script>

<h1>The world, by its last vote</h1>
<p class="lede">
  The latest national election in <b>{sovereign}</b> countries and <b>{countries.length - sovereign}</b> territories.
  In the US, see every 2026 House district, Senate and governor race, or switch to 2024 and zoom down to {num(163962)} precincts.
</p>

{#if us || data.us26}
  <section class="card us">
    <div class="tabs">
      {#each [['house26', 'House ’26'], ['senate26', 'Senate ’26'], ['gov26', 'Gov ’26'], ['pres24', 'Pres ’24']] as [id, label]}
        <button class:on={app.us === id} onclick={() => { app.us = id as typeof app.us; if (id !== 'pres24' && (app.mode === 'swing' || app.mode === 'density')) app.mode = 'margin'; }}>{label}</button>
      {/each}
    </div>
    {#if app.us === 'pres24' && us}
      <div class="row head"><span>2024 president · electoral votes</span><button class="link" onclick={() => selectCountry('USA')}>Map →</button></div>
      <div class="ev">
        <div><b style:color={REP}>{us.ev_r}</b><span>Trump</span></div>
        <div class="evbar"><span style:width="{(us.ev_r / 538) * 100}%" style:background={REP}></span><i></i><span style:width="{(us.ev_d / 538) * 100}%" style:background={DEM}></span></div>
        <div class="r"><b style:color={DEM}>{us.ev_d}</b><span>Harris</span></div>
      </div>
      <div class="row small muted tabular"><span>{pct(us.rep / us.tot)} popular vote</span><span>270 to win</span><span>{pct(us.dem / us.tot)}</span></div>
    {:else if data.us26}
      {@const block = app.us === 'house26' ? { t: data.us26.house.seats, total: 435, need: 218, unit: 'seats', title: '2026 House · seats won' } : app.us === 'senate26' ? { t: data.us26.senate.races, total: data.us26.senate.total, need: 0, unit: 'races', title: `2026 Senate · ${data.us26.senate.total} races` } : { t: data.us26.gov.races, total: data.us26.gov.total, need: 0, unit: 'races', title: `2026 governors · ${data.us26.gov.total} races` }}
      {@const flips = app.us === 'house26' ? data.us26.house.flips : app.us === 'senate26' ? data.us26.senate.flips : data.us26.gov.flips}
      {@const pending = block.total - (block.t.D ?? 0) - (block.t.R ?? 0) - (block.t.I ?? 0)}
      <div class="row head"><span>{block.title}</span><button class="link" onclick={() => selectCountry('USA')}>Map →</button></div>
      <div class="ev">
        <div><b style:color={DEM}>{block.t.D ?? 0}</b><span>Democrats</span></div>
        <div class="evbar">
          <span style:width="{((block.t.D ?? 0) / block.total) * 100}%" style:background={DEM}></span>
          {#if block.need}<i style:left="{(block.need / block.total) * 100}%"></i>{/if}
          <span style:width="{((block.t.R ?? 0) / block.total) * 100}%" style:background={REP}></span>
        </div>
        <div class="r"><b style:color={REP}>{block.t.R ?? 0}</b><span>Republicans</span></div>
      </div>
      <div class="row small muted tabular">
        <span>{flips} {flips === 1 ? 'seat' : 'seats'} flipped</span>
        {#if block.need}<span>{block.need} for majority</span>{/if}
        {#if pending > 0}<span>{pending} not called</span>{/if}
      </div>
    {/if}
  </section>
{/if}

<section>
  <h2>Most recent</h2>
  <ul class="list">
    {#each recent as r (r.c.code)}
      <li>
        <button onclick={() => selectCountry(r.c.code)}>
          {#if r.c.iso2}<img src={flag(r.c.iso2)} alt="" class="flag" loading="lazy" />{:else}<span class="flag"></span>{/if}
          <span class="grow">
            <span class="cn">{r.c.name}</span>
            <span class="meta">{r.e.kind === 'exec' ? 'Presidential' : 'Legislative'} · {ago(r.e.date)}</span>
          </span>
          <span class="win"><i class="dot" style:background={r.e.winner.color ?? '#888'}></i>{name(r)}</span>
        </button>
      </li>
    {/each}
  </ul>
</section>

<section>
  <h2>Closest races</h2>
  <ul class="list">
    {#each closest as r (r.c.code)}
      <li>
        <button onclick={() => selectCountry(r.c.code)}>
          {#if r.c.iso2}<img src={flag(r.c.iso2)} alt="" class="flag" loading="lazy" />{:else}<span class="flag"></span>{/if}
          <span class="grow">
            <span class="cn">{r.c.name}</span>
            <span class="meta">{r.e.date.slice(0, 4)} · {name(r)}</span>
          </span>
          <span class="margin tabular">{pctPts(r.e.margin_pct, 2)} pts</span>
        </button>
      </li>
    {/each}
  </ul>
</section>

{#if data.sub.layers.length}
  <section>
    <h2>Zoom deeper</h2>
    <p class="small muted">These countries also have results by district. Zoom in to see them.</p>
    <div class="chips">
      <button class="chip" onclick={() => flyToBbox([-125, 24, -66.5, 49.5], 4.2)}>🇺🇸 US precincts</button>
      {#each data.sub.layers as l}
        <button class="chip" onclick={() => flyToBbox(data.meta[l.country]?.bbox, l.minzoom + 0.6)}>{data.meta[l.country]?.name ?? l.country} · {l.unit}</button>
      {/each}
    </div>
  </section>
{/if}

<section class="tips small muted">
  <div><kbd>/</kbd> search · <kbd>L</kbd> all countries · <kbd>1–4</kbd> color modes · <kbd>R</kbd> reset · <kbd>Space</kbd> spin</div>
</section>

<style>
  h1 { font-family: var(--display); font-size: 22px; margin: 0 30px 6px 0; line-height: 1.2; }
  h2 { font-size: 11px; text-transform: uppercase; letter-spacing: 0.08em; color: var(--faint); margin: 18px 0 6px; }
  .lede { color: var(--muted); margin: 0 0 14px; line-height: 1.5; }
  .lede b { color: var(--text); }
  .card { background: rgba(255,255,255,.04); border: 1px solid var(--line); border-radius: 12px; padding: 11px 12px; }
  .row { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
  .head { font-weight: 600; font-size: 12.5px; margin-bottom: 8px; }
  .tabs { display: flex; gap: 2px; margin: -3px -4px 10px; }
  .tabs button { flex: 1; background: none; border: 0; border-radius: 7px; padding: 5px 2px; font-size: 12px; color: var(--muted); }
  .tabs button.on { background: rgba(122,162,255,.18); color: #fff; }
  .link { background: none; border: 0; color: var(--accent); font-size: 12.5px; padding: 0; }
  .ev { display: flex; align-items: center; gap: 10px; }
  .ev b { font-family: var(--display); font-size: 24px; display: block; line-height: 1; }
  .ev span { font-size: 11.5px; color: var(--muted); }
  .ev .r { text-align: right; }
  .evbar { flex: 1; height: 12px; display: flex; justify-content: space-between; position: relative; background: rgba(255,255,255,.07); border-radius: 6px; overflow: hidden; }
  .evbar i { position: absolute; left: 50.2%; top: -2px; bottom: -2px; width: 2px; background: #fff; opacity: 0.8; }
  .small { font-size: 12px; margin-top: 6px; }
  .list { list-style: none; margin: 0; padding: 0; }
  .list button { width: 100%; display: flex; align-items: center; gap: 10px; background: none; border: 0; padding: 7px 6px; border-radius: 8px; text-align: left; }
  .list button:hover { background: rgba(255,255,255,.05); }
  .flag { width: 24px; height: 16px; border-radius: 2px; object-fit: cover; flex: none; background: rgba(255,255,255,.08); }
  .grow { flex: 1; min-width: 0; display: flex; flex-direction: column; }
  .cn { font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .meta { font-size: 11.5px; color: var(--muted); }
  .win { display: flex; align-items: center; gap: 6px; font-size: 12px; color: var(--muted); max-width: 45%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .margin { font-size: 12.5px; color: var(--text); font-weight: 600; }
  .chips { display: flex; flex-wrap: wrap; gap: 6px; }
  .chips .chip { cursor: pointer; }
  .chips .chip:hover { color: var(--text); border-color: var(--line-strong); }
  .tips { margin-top: 18px; padding-top: 12px; border-top: 1px solid var(--line); line-height: 1.8; }
</style>
