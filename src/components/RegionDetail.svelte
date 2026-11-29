<script lang="ts">
  import { data } from '../lib/data';
  import { selectCountry } from '../lib/map';
  import { num, pctPts } from '../lib/format';

  let { sel }: { sel: { type: 'region'; country: string; layer: string; props: Record<string, unknown> } } = $props();
  const meta = $derived(data.sub.layers.find((l) => l.id === sel.layer));
  const p = $derived(sel.props);
  const rows = $derived(
    String(p.top ?? '')
      .split('|')
      .filter(Boolean)
      .map((s) => {
        const [k, v] = s.split(':');
        const party = meta?.parties[k];
        return { k, name: party?.name ?? k, color: party?.color ?? '#888', pct: Number(v) };
      }),
  );
  const maxPct = $derived(Math.max(1, ...rows.map((r) => r.pct)));
</script>

<header class="hd">
  <div class="sw" style:background={(p.c as string) ?? '#888'}></div>
  <div>
    <h1>{p.name}</h1>
    <div class="muted small">{meta?.unit} · {meta?.election}</div>
  </div>
</header>

{#if p.cand}
  <div class="winner"><span class="faint small">{p.cl ?? 'Elected'}</span><b>{p.cand}</b>{#if !p.cl}<span class="muted small">{meta?.parties[p.w as string]?.name ?? p.w}</span>{/if}</div>
{/if}

{#if !rows.length && p.w}
  <div class="winner"><span class="faint small">Winning party</span><b><i class="dot" style:background={meta?.parties[p.w as string]?.color}></i> {meta?.parties[p.w as string]?.name ?? p.w}</b></div>
{/if}

<ul class="bars">
  {#each rows as r, i}
    <li>
      <div class="top"><span><i class="dot" style:background={r.color}></i> {r.name}{#if i === 0}<span class="won"> ✓</span>{/if}</span><b class="tabular">{pctPts(r.pct)}</b></div>
      <div class="track"><span style:width="{(r.pct / maxPct) * 100}%" style:background={r.color}></span></div>
    </li>
  {/each}
</ul>

<div class="facts">
  {#if p.m != null}<div><span>Margin</span><b>{pctPts(Number(p.m))} pts</b></div>{/if}
  {#if p.to}<div><span>Turnout</span><b>{pctPts(Number(p.to))}</b></div>{/if}
  {#if p.v}<div><span>Valid votes</span><b>{num(Number(p.v))}</b></div>{/if}
  {#if p.el}<div><span>Electorate</span><b>{num(Number(p.el))}</b></div>{/if}
</div>

<p class="small muted note">
  Source: <a href={meta?.source_url} target="_blank" rel="noopener">{meta?.source}</a>.
  <button class="link" onclick={() => selectCountry(sel.country, false)}>National result →</button>
</p>

<style>
  .hd { display: flex; gap: 12px; align-items: center; margin-bottom: 14px; padding-right: 26px; }
  .sw { width: 14px; height: 40px; border-radius: 4px; flex: none; }
  h1 { font-family: var(--display); font-size: 21px; margin: 0; line-height: 1.15; }
  .small { font-size: 12px; }
  .winner { display: flex; flex-direction: column; background: rgba(255,255,255,.04); border: 1px solid var(--line); border-radius: 10px; padding: 9px 11px; margin-bottom: 12px; }
  .winner b { font-size: 16px; }
  .bars { list-style: none; padding: 0; margin: 0; display: flex; flex-direction: column; gap: 8px; }
  .top { display: flex; justify-content: space-between; font-size: 13px; }
  .top span { display: flex; align-items: center; gap: 6px; }
  .won { color: #6fe39a; }
  .track { height: 5px; background: rgba(255,255,255,.07); border-radius: 3px; margin-top: 4px; overflow: hidden; }
  .track span { display: block; height: 100%; }
  .facts { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-top: 14px; }
  .facts div { background: rgba(255,255,255,.04); border: 1px solid var(--line); border-radius: 10px; padding: 8px 10px; display: flex; flex-direction: column; }
  .facts span { font-size: 11px; color: var(--muted); }
  .note { margin-top: 16px; }
  .link { background: none; border: 0; color: var(--accent); padding: 0; font-size: 12px; }
</style>
