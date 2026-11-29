<script lang="ts">
  import type { Entry } from '../lib/types';
  import { num, pctPts, wikiImg, wikiLink } from '../lib/format';

  let { entries, kind, showImages = true }: { entries: Entry[]; kind: 'exec' | 'leg'; showImages?: boolean } = $props();
  let expanded = $state(false);
  const maxPct = $derived(Math.max(1, ...entries.map((e) => e.pct ?? 0)));
  const shown = $derived(expanded ? entries : entries.slice(0, 6));
</script>

<ol class="bars">
  {#each shown as e, i}
    {@const title = kind === 'exec' ? (e.name ?? e.party) : (e.party ?? e.alliance ?? e.name ?? e.leader)}
    {@const subtitle = kind === 'exec' ? (e.party ?? e.alliance) : e.leader}
    <li class:winner={i === 0}>
      {#if showImages && e.image && i < 4}
        <img class="ph" src={wikiImg(e.image, 96)} alt="" loading="lazy" onerror={(ev) => ((ev.currentTarget as HTMLImageElement).style.display = 'none')} />
      {:else}
        <span class="sw" style:background={e.color ?? '#888'}></span>
      {/if}
      <div class="body">
        <div class="top">
          <span class="name">
            {#if (kind === 'exec' ? e.name_link : e.party_link) && title}
              <a href={wikiLink(kind === 'exec' ? e.name_link : e.party_link)} target="_blank" rel="noopener">{title}</a>
            {:else}{title ?? '—'}{/if}
            {#if i === 0}<span class="won">✓</span>{/if}
          </span>
          <span class="nums tabular">
            {#if e.electoral_votes != null}<b>{e.electoral_votes}</b> EV ·{/if}
            {#if e.seats != null && kind === 'leg'}<b>{e.seats}</b> seats{#if e.pct != null} · {/if}{/if}
            {#if e.pct != null}<b>{pctPts(e.pct)}</b>{/if}
          </span>
        </div>
        {#if subtitle}<div class="sub">{subtitle}{#if e.votes} · {num(e.votes)} votes{/if}</div>{:else if e.votes}<div class="sub">{num(e.votes)} votes</div>{/if}
        {#if e.pct != null}
          <div class="track"><span style:width="{(e.pct / maxPct) * 100}%" style:background={e.color ?? '#888'}></span></div>
        {/if}
      </div>
    </li>
  {/each}
</ol>
{#if entries.length > 6}
  <button class="more" onclick={() => (expanded = !expanded)}>{expanded ? 'Show fewer' : `Show all ${entries.length}`}</button>
{/if}

<style>
  .bars { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 9px; }
  li { display: flex; gap: 10px; align-items: flex-start; }
  .ph { width: 40px; height: 40px; border-radius: 50%; object-fit: cover; object-position: center 20%; flex: none; background: #222; box-shadow: 0 0 0 2px rgba(255,255,255,.08); }
  .winner .ph { box-shadow: 0 0 0 2px var(--accent); }
  .sw { width: 12px; height: 12px; border-radius: 3px; margin-top: 3px; flex: none; }
  .body { flex: 1; min-width: 0; }
  .top { display: flex; justify-content: space-between; gap: 10px; align-items: baseline; }
  .name { font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .name a { color: var(--text); }
  .won { color: #6fe39a; margin-left: 4px; font-size: 12px; }
  .nums { color: var(--muted); white-space: nowrap; font-size: 12.5px; }
  .nums b { color: var(--text); font-weight: 600; }
  .sub { color: var(--muted); font-size: 12px; margin-top: 1px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .track { height: 5px; border-radius: 3px; background: rgba(255,255,255,.07); margin-top: 5px; overflow: hidden; }
  .track span { display: block; height: 100%; border-radius: 3px; }
  .more { margin-top: 8px; background: none; border: 0; color: var(--accent); font-size: 12.5px; padding: 0; }
</style>
