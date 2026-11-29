<script lang="ts">
  import { app } from '../lib/state.svelte';

  let w = $state(0);
  let h = $state(0);
  let pos = $derived.by(() => {
    const hv = app.hover;
    if (!hv) return { left: 0, top: 0 };
    const W = window.innerWidth;
    const H = window.innerHeight;
    let left = hv.x + 16;
    let top = hv.y + 16;
    if (left + w > W - 8) left = hv.x - w - 16;
    if (top + h > H - 8) top = hv.y - h - 16;
    return { left, top };
  });
</script>

{#if app.hover && window.matchMedia('(hover: hover)').matches}
  <div class="tip" style:left="{pos.left}px" style:top="{pos.top}px" bind:clientWidth={w} bind:clientHeight={h}>
    <div class="t">{app.hover.title}</div>
    {#if app.hover.subtitle}<div class="s">{app.hover.subtitle}</div>{/if}
    {#if app.hover.bar}
      <div class="bar">
        {#each app.hover.bar as b}<span style:background={b.color} style:width="{Math.max(0, b.frac * 100)}%"></span>{/each}
      </div>
    {/if}
    {#each app.hover.lines as l}
      <div class="row">
        <span class="lab">{#if l.color}<i class="dot" style:background={l.color}></i>{/if}{l.label}</span>
        <span class="val tabular">{l.value}</span>
      </div>
    {/each}
    <div class="hint">Click for details</div>
  </div>
{/if}

<style>
  .tip { position: absolute; z-index: 10; pointer-events: none; min-width: 210px; max-width: 300px; padding: 10px 12px; background: rgba(12, 15, 23, 0.94); border: 1px solid var(--line-strong); border-radius: 10px; box-shadow: var(--shadow); font-size: 12.5px; }
  .t { font-weight: 700; font-size: 14px; }
  .s { color: var(--muted); font-size: 11.5px; margin-bottom: 6px; }
  .bar { display: flex; height: 6px; border-radius: 3px; overflow: hidden; margin: 6px 0 7px; background: rgba(255,255,255,.08); }
  .row { display: flex; justify-content: space-between; gap: 12px; padding: 2px 0; }
  .lab { display: flex; align-items: center; gap: 6px; color: #d4d9e4; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .val { color: #fff; font-weight: 600; white-space: nowrap; }
  .dot { width: 8px; height: 8px; }
  .hint { margin-top: 6px; font-size: 10.5px; color: var(--faint); }
</style>
