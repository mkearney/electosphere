<script lang="ts">
  import { data } from '../lib/data';
  import { app } from '../lib/state.svelte';
  import { selectCountry } from '../lib/map';
  import { electionFor } from '../lib/layers';
  import { flag, pctPts } from '../lib/format';

  type Key = 'name' | 'date' | 'margin' | 'turnout' | 'continent';
  let sortKey = $state<Key>('date');
  let asc = $state(false);
  let q = $state('');
  let continent = $state('All');
  let showTerritories = $state(false);

  const all = Object.values(data.world?.countries ?? {});
  const continents = ['All', ...Array.from(new Set(all.map((c) => c.continent).filter(Boolean))).sort()] as string[];

  const rows = $derived.by(() => {
    const ql = q.trim().toLowerCase();
    const list = all
      .map((c) => ({ c, e: electionFor(c, app.kind) }))
      .filter((r) => r.e)
      .filter((r) => showTerritories || !r.c.dependent)
      .filter((r) => continent === 'All' || r.c.continent === continent)
      .filter((r) => !ql || r.c.name.toLowerCase().includes(ql) || (r.e!.winner.name ?? r.e!.winner.party ?? '').toLowerCase().includes(ql) || (r.e!.winner.party ?? '').toLowerCase().includes(ql));
    const val = (r: (typeof list)[number]): string | number => {
      if (sortKey === 'name') return r.c.name;
      if (sortKey === 'date') return r.e!.date;
      if (sortKey === 'margin') return r.e!.margin_pct ?? 999;
      if (sortKey === 'turnout') return r.e!.turnout_pct ?? -1;
      return r.c.continent ?? '';
    };
    return list.sort((a, b) => {
      const A = val(a), B = val(b);
      const s = typeof A === 'number' ? (A as number) - (B as number) : String(A).localeCompare(String(B));
      return asc ? s : -s;
    });
  });

  function sortBy(k: Key) {
    if (sortKey === k) asc = !asc;
    else {
      sortKey = k;
      asc = k === 'name' || k === 'margin' || k === 'continent';
    }
  }

  function download() {
    const head = ['code', 'country', 'election', 'date', 'type', 'winner', 'party', 'winner_pct', 'margin_pts', 'turnout_pct', 'url'];
    const lines = [head.join(',')];
    for (const { c, e } of rows) {
      const w = e!.winner;
      lines.push([c.code, c.name, e!.article, e!.date, e!.kind, w.name ?? w.leader ?? '', w.party ?? '', w.pct ?? '', e!.margin_pct ?? '', e!.turnout_pct ?? '', e!.url].map((v) => `"${String(v).replace(/"/g, '""')}"`).join(','));
    }
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([lines.join('\n')], { type: 'text/csv' }));
    a.download = 'electosphere-elections.csv';
    a.click();
  }
</script>

<div class="backdrop" onclick={() => (app.listOpen = false)} role="presentation"></div>
<div class="modal glass" role="dialog" aria-label="All countries">
  <header>
    <h2>All countries <span class="faint">({rows.length})</span></h2>
    <input type="search" placeholder="Filter by country, winner or party…" bind:value={q} />
    <select bind:value={continent}>{#each continents as c}<option>{c}</option>{/each}</select>
    <label class="small"><input type="checkbox" bind:checked={showTerritories} /> Territories</label>
    <button class="btn" onclick={download}>CSV</button>
    <button class="x" onclick={() => (app.listOpen = false)} aria-label="Close">✕</button>
  </header>
  <div class="tablewrap scroll">
    <table>
      <thead>
        <tr>
          <th><button onclick={() => sortBy('name')}>Country</button></th>
          <th><button onclick={() => sortBy('date')}>Date</button></th>
          <th>Election</th>
          <th>Winner</th>
          <th class="num"><button onclick={() => sortBy('margin')}>Margin</button></th>
          <th class="num"><button onclick={() => sortBy('turnout')}>Turnout</button></th>
        </tr>
      </thead>
      <tbody>
        {#each rows as { c, e } (c.code)}
          <tr onclick={() => { app.listOpen = false; selectCountry(c.code); }}>
            <td class="cn">{#if c.iso2}<img src={flag(c.iso2)} alt="" loading="lazy" />{/if}{c.name}</td>
            <td class="tabular muted">{e!.date}</td>
            <td class="muted">{e!.kind === 'exec' ? 'President' : 'Legislature'}</td>
            <td><span class="w"><i class="dot" style:background={e!.winner.color ?? '#888'}></i>{e!.winner.name ?? e!.winner.leader ?? e!.winner.party}{#if e!.winner.party && (e!.winner.name || e!.winner.leader)}<span class="faint"> · {e!.winner.party}</span>{/if}</span></td>
            <td class="num tabular">{e!.margin_pct != null ? pctPts(e!.margin_pct) : '—'}</td>
            <td class="num tabular">{e!.turnout_pct != null ? pctPts(e!.turnout_pct) : '—'}</td>
          </tr>
        {/each}
      </tbody>
    </table>
  </div>
</div>

<style>
  .backdrop { position: fixed; inset: 0; background: rgba(0,0,0,.45); z-index: 50; }
  .modal { position: fixed; z-index: 51; top: 5vh; left: 50%; transform: translateX(-50%); width: min(1000px, 94vw); height: 88vh; display: flex; flex-direction: column; background: var(--panel-solid); }
  header { display: flex; gap: 10px; align-items: center; padding: 14px 16px; border-bottom: 1px solid var(--line); flex-wrap: wrap; }
  h2 { margin: 0; font-family: var(--display); font-size: 18px; margin-right: auto; }
  input[type='search'], select { background: rgba(255,255,255,.06); border: 1px solid var(--line); color: var(--text); border-radius: 8px; padding: 7px 10px; font: inherit; }
  input[type='search'] { width: 260px; }
  .small { font-size: 12.5px; color: var(--muted); display: flex; gap: 5px; align-items: center; }
  .btn { background: rgba(122,162,255,.18); border: 1px solid rgba(122,162,255,.35); border-radius: 8px; padding: 6px 10px; font-size: 12.5px; }
  .x { background: none; border: 0; color: var(--muted); font-size: 16px; }
  .tablewrap { flex: 1; }
  table { width: 100%; border-collapse: collapse; font-size: 13px; }
  thead th { position: sticky; top: 0; background: var(--panel-solid); text-align: left; font-weight: 600; color: var(--muted); font-size: 11.5px; text-transform: uppercase; letter-spacing: .05em; padding: 9px 12px; border-bottom: 1px solid var(--line); }
  thead button { background: none; border: 0; padding: 0; color: inherit; font: inherit; text-transform: inherit; letter-spacing: inherit; }
  thead button:hover { color: var(--text); }
  td { padding: 8px 12px; border-bottom: 1px solid rgba(255,255,255,.04); white-space: nowrap; }
  tbody tr { cursor: pointer; }
  tbody tr:hover { background: rgba(255,255,255,.04); }
  .cn { font-weight: 600; display: flex; align-items: center; gap: 9px; }
  .cn img { width: 22px; height: 15px; object-fit: cover; border-radius: 2px; }
  .w { display: inline-flex; align-items: center; gap: 7px; max-width: 360px; overflow: hidden; text-overflow: ellipsis; }
  .num { text-align: right; }
  @media (max-width: 700px) { td:nth-child(3), th:nth-child(3) { display: none; } input[type='search'] { width: 100%; } }
</style>
