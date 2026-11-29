<script lang="ts">
  import Fuse from 'fuse.js';
  import { data, type SearchItem } from '../lib/data';
  import { selectCountry, selectState, selectCountyById, flyToPoint, flyToBbox } from '../lib/map';

  let q = $state('');
  let open = $state(false);
  let active = $state(0);

  const fuse = new Fuse(data.search, {
    keys: [{ name: 'n', weight: 3 }, { name: 'st', weight: 0.5 }, { name: 'extra', weight: 1 }],
    threshold: 0.32,
    ignoreLocation: true,
  });
  const kindRank: Record<string, number> = { country: 0, state: 1, region: 2, county: 3 };

  let results = $derived.by(() => {
    if (q.trim().length < 2) return [] as SearchItem[];
    return fuse
      .search(q.trim(), { limit: 30 })
      .sort((a, b) => (a.score! - b.score!) * 4 + (kindRank[a.item.k] - kindRank[b.item.k]) * 0.05)
      .slice(0, 9)
      .map((r) => r.item);
  });

  function label(r: SearchItem) {
    if (r.k === 'country') return 'Country';
    if (r.k === 'state') return 'US state';
    if (r.k === 'county') return `${r.st}`;
    return r.extra ?? 'Region';
  }

  function choose(r: SearchItem) {
    open = false;
    q = '';
    (document.activeElement as HTMLElement)?.blur();
    if (r.k === 'country') selectCountry(r.c);
    else if (r.k === 'state' && r.st) selectState(r.st);
    else if (r.k === 'county' && r.id) selectCountyById(r.id, r.p);
    else if (r.bbox) flyToBbox(r.bbox, 9);
    else flyToPoint(r.p, 8);
  }

  function onKey(e: KeyboardEvent) {
    if (e.key === 'ArrowDown') {
      active = Math.min(active + 1, results.length - 1);
      e.preventDefault();
    } else if (e.key === 'ArrowUp') {
      active = Math.max(active - 1, 0);
      e.preventDefault();
    } else if (e.key === 'Enter' && results[active]) choose(results[active]);
    else if (e.key === 'Escape') {
      q = '';
      (e.target as HTMLElement).blur();
    }
  }
</script>

<div class="search glass" class:has={open && results.length}>
  <svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><circle cx="11" cy="11" r="7" fill="none" stroke="currentColor" stroke-width="2" /><path d="M20 20l-4-4" stroke="currentColor" stroke-width="2" stroke-linecap="round" /></svg>
  <input
    id="search-input"
    type="search"
    placeholder="Search countries, states, counties…"
    autocomplete="off"
    bind:value={q}
    onfocus={() => (open = true)}
    onblur={() => setTimeout(() => (open = false), 150)}
    oninput={() => ((active = 0), (open = true))}
    onkeydown={onKey}
    aria-label="Search"
  />
  <kbd class="hint">/</kbd>
  {#if open && results.length}
    <ul class="results" role="listbox">
      {#each results as r, i (r.k + r.n + (r.id ?? r.c))}
        <li role="option" aria-selected={i === active}>
          <button class:active={i === active} onmousedown={() => choose(r)} onmouseenter={() => (active = i)}>
            {#if r.k === 'country' && data.meta[r.c]?.iso2}
              <img class="flag" alt="" src={`https://flagcdn.com/w40/${data.meta[r.c].iso2!.toLowerCase()}.png`} loading="lazy" />
            {:else}
              <span class="flag ph"></span>
            {/if}
            <span class="n">{r.n}</span>
            <span class="k">{label(r)}</span>
          </button>
        </li>
      {/each}
    </ul>
  {/if}
</div>

<style>
  .search { position: relative; display: flex; align-items: center; gap: 8px; padding: 0 10px 0 12px; height: 42px; width: 340px; color: var(--muted); }
  input { flex: 1; min-width: 0; background: none; border: 0; outline: 0; color: var(--text); font: inherit; font-size: 14px; height: 100%; }
  input::-webkit-search-cancel-button { filter: invert(1); }
  .hint { opacity: 0.7; }
  .results { position: absolute; top: calc(100% + 6px); left: 0; right: 0; margin: 0; padding: 6px; list-style: none; background: var(--panel-solid); border: 1px solid var(--line); border-radius: 12px; box-shadow: var(--shadow); }
  .results button { width: 100%; display: flex; align-items: center; gap: 10px; padding: 8px 10px; background: none; border: 0; border-radius: 8px; text-align: left; }
  .results button.active { background: rgba(122, 162, 255, 0.14); }
  .flag { width: 22px; height: 15px; object-fit: cover; border-radius: 2px; flex: none; }
  .flag.ph { background: rgba(255,255,255,.08); }
  .n { flex: 1; color: var(--text); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .k { font-size: 12px; color: var(--faint); }
  @media (max-width: 700px) { .search { width: auto; flex: 1; } .hint { display: none; } }
</style>
