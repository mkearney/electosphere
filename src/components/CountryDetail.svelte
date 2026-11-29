<script lang="ts">
  import { data } from '../lib/data';
  import { app } from '../lib/state.svelte';
  import { ago, compact, date, flag, num, pctPts, wikiImg, wikiLink } from '../lib/format';
  import ResultBars from './ResultBars.svelte';
  import Hemicycle from './Hemicycle.svelte';
  import USDetail from './USDetail.svelte';

  let { code }: { code: string } = $props();
  const c = $derived(data.world?.countries[code]);
  const meta = $derived(data.meta[code]);
  let tab = $state<'exec' | 'leg'>('leg');
  $effect(() => {
    const cc = data.world?.countries[code];
    if (!cc) return;
    tab = app.kind === 'exec' && cc.exec ? 'exec' : app.kind === 'leg' && cc.leg ? 'leg' : cc.primary;
  });
  const e = $derived(c ? (c[tab] ?? c.exec ?? c.leg) : undefined);
  const seatGroups = $derived(
    e?.entries.filter((x) => x.seats != null && x.seats > 0).map((x) => ({ label: x.party ?? x.name ?? '', seats: x.seats!, color: x.color ?? '#888' })) ?? [],
  );
  const w = $derived(e?.winner);
  const sub = $derived(data.sub.layers.filter((l) => l.country === code));
</script>

<header class="hd">
  {#if meta?.iso2}<img src={flag(meta.iso2)} alt="" class="flag" />{/if}
  <div>
    <h1>{c?.name ?? meta?.name ?? code}</h1>
    <div class="muted small">
      {meta?.subregion ?? ''}{#if meta?.pop} · {compact(meta.pop)} people{/if}{#if c?.dependent} · territory{/if}
    </div>
  </div>
</header>

{#if !c || !e}
  <p class="muted">No recent national election results found for this place. Some countries hold no direct national elections, and a few results aren't published in a form we can read.</p>
{:else}
  {#if c.exec && c.leg}
    <div class="tabs">
      <button class:on={tab === 'leg'} onclick={() => (tab = 'leg')}>Legislature · {c.leg.date.slice(0, 4)}</button>
      <button class:on={tab === 'exec'} onclick={() => (tab = 'exec')}>President · {c.exec.date.slice(0, 4)}</button>
    </div>
  {/if}

  <section class="election">
    <a class="ename" href={e.url} target="_blank" rel="noopener">{e.article}</a>
    <div class="muted small">{date(e.date)} · {ago(e.date)}{#if c.primary === e.kind} · <span class="chip">decides government</span>{/if}</div>

    {#if w}
      <div class="winner" style:--wc={w.color ?? '#888'}>
        {#if w.image}
          <img src={wikiImg(w.image, 200)} alt="" onerror={(ev) => ((ev.currentTarget as HTMLImageElement).style.display = 'none')} />
        {/if}
        <div>
          <div class="wl">{e.kind === 'exec' ? 'Winner' : 'Largest party'}</div>
          <div class="wn">{e.kind === 'exec' ? (w.name ?? w.party) : (w.party ?? w.name ?? w.leader)}</div>
          <div class="ws muted">
            {#if e.kind === 'exec'}{w.party ?? ''}{:else}{w.leader ?? w.name ?? ''}{/if}
          </div>
          <div class="wstats tabular">
            {#if w.pct != null}<span><b>{pctPts(w.pct)}</b> of vote</span>{/if}
            {#if w.seats != null && e.kind === 'leg'}<span><b>{w.seats}</b>{e.seats_total ? ` / ${e.seats_total}` : ''} seats</span>{/if}
            {#if w.electoral_votes}<span><b>{w.electoral_votes}</b> electoral votes</span>{/if}
            {#if e.margin_pct != null}<span>won by <b>{pctPts(e.margin_pct)}</b> pts</span>{/if}
          </div>
        </div>
      </div>
    {/if}

    <div class="facts">
      {#if e.turnout_pct != null}<div><span>Turnout</span><b>{pctPts(e.turnout_pct)}</b></div>{/if}
      {#if e.registered}<div><span>Registered</span><b>{compact(e.registered)}</b></div>{/if}
      {#if e.total_votes_listed}<div><span>Votes counted</span><b>{compact(e.total_votes_listed)}</b></div>{/if}
      {#if e.majority_seats}<div><span>Majority</span><b>{e.majority_seats} seats</b></div>{/if}
    </div>

    {#if e.kind === 'leg' && seatGroups.length}
      <Hemicycle groups={seatGroups} total={e.seats_total} majority={e.majority_seats} />
    {/if}

    <h2>Results</h2>
    <ResultBars entries={e.entries} kind={e.kind} />

    {#if e.extra_rows.length}
      <h2>More</h2>
      <table class="extra">
        <tbody>
          {#each e.extra_rows as r}
            <tr><th>{r.label}</th>{#each Object.values(r.values) as v}<td>{v}</td>{/each}</tr>
          {/each}
        </tbody>
      </table>
    {/if}

    {#if e.before || e.after}
      <h2>Change of power</h2>
      <div class="power">
        <div><span class="faint">Before</span><b>{e.before ?? '—'}</b><span class="muted small">{e.before_party ?? ''}</span></div>
        <span class="arrow">→</span>
        <div><span class="faint">After</span><b>{e.after ?? '—'}</b><span class="muted small">{e.after_party ?? ''}</span></div>
      </div>
    {/if}

    {#if e.map_image}
      <h2>Results map (Wikipedia)</h2>
      <a href={wikiLink('File:' + e.map_image)} target="_blank" rel="noopener" class="mapimg">
        <img src={wikiImg(e.map_image, 640)} alt="Results map" loading="lazy" onerror={(ev) => ((ev.currentTarget as HTMLImageElement).parentElement!.style.display = 'none')} />
      </a>
      {#if e.map_caption}<p class="small muted">{e.map_caption}</p>{/if}
    {/if}

    {#if sub.length}
      <h2>District results</h2>
      {#each sub as l}
        <p class="small">Zoom in to see {l.election} results by {l.unit.toLowerCase()}. <span class="muted">Source: <a href={l.source_url} target="_blank" rel="noopener">{l.source}</a></span></p>
      {/each}
    {/if}

    <div class="links small">
      <a href={e.url} target="_blank" rel="noopener">Full results on Wikipedia ↗</a>
      {#if e.next_election}<span class="muted">Next: {e.next_election}</span>{/if}
    </div>
  </section>
{/if}

{#if code === 'USA'}
  <USDetail sel={{ type: 'country', code: 'USA' }} embedded />
{/if}

{#if meta}
  <section class="ctx small muted">
    {#if meta.gdp_md}GDP ≈ ${compact(meta.gdp_md * 1e6)} · {/if}{meta.income?.replace(/^\d\.\s*/, '')}
    {#if meta.pop && e?.registered} · {Math.round((e.registered / meta.pop) * 100)}% of the population registered{/if}
  </section>
{/if}

<style>
  .hd { display: flex; gap: 12px; align-items: center; margin-bottom: 12px; padding-right: 26px; }
  .flag { width: 44px; height: 30px; border-radius: 3px; object-fit: cover; box-shadow: 0 0 0 1px rgba(255,255,255,.15); }
  h1 { font-family: var(--display); font-size: 22px; margin: 0; line-height: 1.15; }
  h2 { font-size: 11px; text-transform: uppercase; letter-spacing: 0.08em; color: var(--faint); margin: 18px 0 8px; }
  .small { font-size: 12px; }
  .tabs { display: flex; gap: 4px; margin-bottom: 12px; background: rgba(255,255,255,.04); padding: 3px; border-radius: 10px; border: 1px solid var(--line); }
  .tabs button { flex: 1; background: none; border: 0; padding: 7px; border-radius: 7px; color: var(--muted); font-size: 12.5px; font-weight: 500; }
  .tabs button.on { background: rgba(122,162,255,.2); color: #fff; }
  .ename { font-weight: 600; font-size: 15px; color: var(--text); }
  .winner { display: flex; gap: 12px; margin: 14px 0 10px; padding: 12px; border-radius: 12px; background: linear-gradient(135deg, color-mix(in srgb, var(--wc) 28%, transparent), rgba(255,255,255,.02)); border: 1px solid color-mix(in srgb, var(--wc) 45%, transparent); }
  .winner img { width: 72px; height: 84px; object-fit: cover; object-position: center 20%; border-radius: 9px; flex: none; background: #222; }
  .wl { font-size: 10.5px; text-transform: uppercase; letter-spacing: 0.08em; color: var(--muted); }
  .wn { font-family: var(--display); font-weight: 700; font-size: 18px; line-height: 1.2; }
  .ws { font-size: 12.5px; }
  .wstats { display: flex; flex-wrap: wrap; gap: 4px 12px; margin-top: 6px; font-size: 12px; color: var(--muted); }
  .wstats b { color: var(--text); }
  .facts { display: grid; grid-template-columns: repeat(auto-fit, minmax(100px, 1fr)); gap: 8px; }
  .facts div { background: rgba(255,255,255,.04); border: 1px solid var(--line); border-radius: 10px; padding: 8px 10px; display: flex; flex-direction: column; }
  .facts span { font-size: 11px; color: var(--muted); }
  .facts b { font-size: 15px; font-weight: 600; }
  .extra { width: 100%; border-collapse: collapse; font-size: 12px; }
  .extra th { text-align: left; color: var(--muted); font-weight: 500; padding: 4px 6px 4px 0; }
  .extra td { padding: 4px 6px; }
  .power { display: flex; align-items: center; gap: 10px; }
  .power > div { flex: 1; display: flex; flex-direction: column; background: rgba(255,255,255,.04); border: 1px solid var(--line); border-radius: 10px; padding: 8px 10px; min-width: 0; }
  .power .faint { font-size: 11px; }
  .arrow { color: var(--muted); }
  .mapimg img { width: 100%; border-radius: 10px; background: #fff; display: block; }
  .links { display: flex; justify-content: space-between; gap: 10px; margin-top: 16px; padding-top: 12px; border-top: 1px solid var(--line); flex-wrap: wrap; }
  .ctx { margin-top: 12px; }
</style>
