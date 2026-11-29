<script lang="ts">
  import { app } from '../lib/state.svelte';
  import { data } from '../lib/data';
  import { parseCands } from '../lib/map';
  import { partyColor, rampColor, MARGIN_STOPS } from '../lib/colors';
  import { num, pctPts } from '../lib/format';
  import type { RaceProps } from '../lib/types';

  let { race, props }: { race: 'house' | 'senate' | 'gov'; props: RaceProps } = $props();
  const p = $derived(props);
  const cands = $derived(parseCands(p.cands));
  const label = $derived(race === 'house' ? 'U.S. House' : race === 'senate' ? 'U.S. Senate' : 'Governor');
  const party = (k: string | undefined) => (k === 'D' ? 'Democratic' : k === 'R' ? 'Republican' : k === 'I' ? 'Independent' : k === 'U' ? 'Not yet called' : (k ?? ''));
  const swatch = $derived.by(() => {
    void app.palette;
    return p.d != null && p.r != null && p.d + p.r > 0 ? rampColor(MARGIN_STOPS, (p.d - p.r) / 100) : partyColor(p.w);
  });
  const maxPct = $derived(Math.max(1, ...cands.map((c) => c.pct ?? 0)));
  const statewide = $derived(race === 'senate' ? data.us26?.senate : race === 'gov' ? data.us26?.gov : null);
</script>

<header class="hd">
  <div class="sw" style:background={swatch}></div>
  <div>
    <h1>{p.name}</h1>
    <div class="muted small">2026 {label}{p.pvi ? ` · Cook PVI ${p.pvi}` : ''}{p.special ? ' · special election' : ''}</div>
  </div>
</header>

{#if race !== 'house' && !p.race}
  <p class="muted">No {race === 'gov' ? 'governor' : 'Senate'} race in {p.name} in 2026.</p>
{:else}
  <div class="winner" style:--wc={partyColor(p.w)}>
    {#if p.w === 'U'}
      <span class="wl">Status</span><b>Not yet called</b>
    {:else}
      <span class="wl">{p.flip ? 'Flipped · winner' : 'Winner'}</span>
      <b>{p.win}</b>
      <span class="muted small">{party(p.w)}{p.m != null ? ` · won by ${pctPts(p.m)} pts` : ''}{p.unc ? ' · uncontested' : ''}</span>
    {/if}
  </div>

  <ul class="bars">
    {#each cands as c, i}
      <li>
        <div class="top">
          <span><i class="dot" style:background={partyColor(c.party)}></i> {c.name} <span class="faint">({c.party})</span>{#if c.name === p.win}<span class="won"> ✓</span>{/if}</span>
          <b class="tabular">{c.pct != null ? pctPts(c.pct) : ''}</b>
        </div>
        {#if c.pct != null}<div class="track"><span style:width="{(c.pct / maxPct) * 100}%" style:background={partyColor(c.party)}></span></div>{/if}
      </li>
    {/each}
  </ul>
  {#if cands.some((c) => c.pct == null) && p.w !== 'U'}<p class="small faint">Vote shares not yet published for this race.</p>{/if}

  <div class="facts">
    {#if p.inc}<div><span>Previous incumbent</span><b>{p.inc}</b></div>{/if}
    {#if (p as RaceProps & { votes?: number }).votes}<div><span>Votes counted</span><b>{num((p as RaceProps & { votes?: number }).votes!)}</b></div>{/if}
    {#if p.flip}<div><span>Seat change</span><b style:color="#ffd166">{party(p.w)} gain</b></div>{/if}
  </div>
  {#if p.note}<p class="small muted note">{p.note}</p>{/if}
{/if}

{#if statewide}
  <h2>All 2026 {race === 'gov' ? 'governor' : 'Senate'} races</h2>
  <p class="small muted">Democrats won {statewide.races.D ?? 0}, Republicans {statewide.races.R ?? 0}. {statewide.flips} changed party.</p>
{/if}

<p class="small faint note">Results from Wikipedia's 2026 race tables (sourced to AP and state officials). District maps: Census 2026 congressional districts.</p>

<style>
  .hd { display: flex; gap: 12px; align-items: center; margin-bottom: 14px; padding-right: 26px; }
  .sw { width: 14px; height: 40px; border-radius: 4px; flex: none; }
  h1 { font-family: var(--display); font-size: 21px; margin: 0; line-height: 1.15; }
  h2 { font-size: 11px; text-transform: uppercase; letter-spacing: 0.08em; color: var(--faint); margin: 18px 0 6px; }
  .small { font-size: 12px; }
  .winner { display: flex; flex-direction: column; padding: 11px 12px; border-radius: 12px; margin-bottom: 12px;
    background: linear-gradient(135deg, color-mix(in srgb, var(--wc) 26%, transparent), rgba(255,255,255,.02));
    border: 1px solid color-mix(in srgb, var(--wc) 45%, transparent); }
  .wl { font-size: 10.5px; text-transform: uppercase; letter-spacing: .08em; color: var(--muted); }
  .winner b { font-family: var(--display); font-size: 18px; }
  .bars { list-style: none; padding: 0; margin: 0; display: flex; flex-direction: column; gap: 8px; }
  .top { display: flex; justify-content: space-between; font-size: 13px; gap: 8px; }
  .top span { display: flex; align-items: center; gap: 6px; min-width: 0; }
  .won { color: #6fe39a; }
  .track { height: 5px; background: rgba(255,255,255,.07); border-radius: 3px; margin-top: 4px; overflow: hidden; }
  .track span { display: block; height: 100%; }
  .facts { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-top: 14px; }
  .facts div { background: rgba(255,255,255,.04); border: 1px solid var(--line); border-radius: 10px; padding: 8px 10px; display: flex; flex-direction: column; }
  .facts span { font-size: 11px; color: var(--muted); }
  .note { margin-top: 12px; line-height: 1.5; }
</style>
