<script lang="ts">
  import { onMount } from 'svelte';
  import { app } from '../lib/state.svelte';
  import { clearSelection } from '../lib/map';
  import WorldOverview from './WorldOverview.svelte';
  import CountryDetail from './CountryDetail.svelte';
  import USDetail from './USDetail.svelte';
  import RegionDetail from './RegionDetail.svelte';
  import RaceDetail from './RaceDetail.svelte';

  // Desktop: side panel that can be collapsed. Phones: bottom sheet with three snap points you can drag.
  type Snap = 'min' | 'mid' | 'full';
  let snap = $state<Snap>('min');
  let collapsed = $state(false);
  let dragH = $state<number | null>(null);
  let vh = $state(typeof window !== 'undefined' ? window.innerHeight : 800);
  let mobile = $state(typeof window !== 'undefined' ? window.innerWidth <= 900 : false);
  let scroller: HTMLDivElement | undefined = $state();

  const heights = $derived({ min: 76, mid: Math.round(vh * 0.44), full: Math.round(vh * 0.88) });
  const height = $derived(dragH ?? heights[snap]);

  let lastSel: unknown = null;
  $effect(() => {
    const sel = app.selection;
    if (sel && sel !== lastSel) {
      collapsed = false;
      if (snap === 'min') snap = 'mid';
      scroller?.scrollTo({ top: 0 });
    } else if (!sel && lastSel) {
      snap = 'min';
    }
    lastSel = sel;
  });

  // Tell the map how much of the screen the sheet covers, so map controls can sit above it.
  $effect(() => {
    document.documentElement.style.setProperty('--sheet-h', mobile && !collapsed ? `${height}px` : '0px');
  });

  onMount(() => {
    const onResize = () => {
      vh = window.innerHeight;
      mobile = window.innerWidth <= 900;
    };
    const onEmpty = () => {
      if (mobile) snap = 'min';
    };
    window.addEventListener('resize', onResize);
    window.addEventListener('map-empty-click', onEmpty);
    return () => {
      window.removeEventListener('resize', onResize);
      window.removeEventListener('map-empty-click', onEmpty);
    };
  });

  // ---- dragging (pointer events work for touch, pen and mouse)
  let startY = 0;
  let startH = 0;
  let lastY = 0;
  let lastT = 0;
  let vel = 0;
  let moved = false;

  function down(e: PointerEvent) {
    if (!mobile) return;
    (e.currentTarget as HTMLElement).setPointerCapture(e.pointerId);
    startY = lastY = e.clientY;
    startH = height;
    lastT = performance.now();
    vel = 0;
    moved = false;
    dragH = startH;
  }
  function move(e: PointerEvent) {
    if (dragH == null) return;
    const now = performance.now();
    const dy = e.clientY - lastY;
    vel = 0.8 * (dy / Math.max(1, now - lastT)) + 0.2 * vel;
    lastY = e.clientY;
    lastT = now;
    if (Math.abs(e.clientY - startY) > 4) moved = true;
    dragH = Math.max(56, Math.min(heights.full + 20, startH - (e.clientY - startY)));
  }
  function up() {
    if (dragH == null) return;
    const h = dragH;
    dragH = null;
    if (!moved) {
      // a tap on the handle steps the sheet up, or back down from full
      snap = snap === 'min' ? 'mid' : snap === 'mid' ? 'full' : 'mid';
      return;
    }
    // flick velocity wins; otherwise snap to the nearest point
    if (vel > 0.6) snap = h > heights.mid ? 'mid' : 'min';
    else if (vel < -0.6) snap = h < heights.mid ? 'mid' : 'full';
    else {
      const order: Snap[] = ['min', 'mid', 'full'];
      snap = order.reduce((best, s) => (Math.abs(heights[s] - h) < Math.abs(heights[best] - h) ? s : best), 'min' as Snap);
    }
  }

  function close() {
    clearSelection();
    snap = 'min';
  }
</script>

<aside
  class="panel glass"
  class:collapsed={collapsed && !mobile}
  class:dragging={dragH != null}
  class:sheet={mobile}
  style:height={mobile ? `${height}px` : null}
>
  {#if mobile}
    <div class="grabzone" role="slider" aria-label="Resize panel" aria-valuenow={height} tabindex="0"
      onpointerdown={down} onpointermove={move} onpointerup={up} onpointercancel={up}
      onkeydown={(e) => { if (e.key === 'ArrowUp') snap = snap === 'min' ? 'mid' : 'full'; if (e.key === 'ArrowDown') snap = snap === 'full' ? 'mid' : 'min'; }}>
      <span class="handle"></span>
    </div>
  {:else}
    <button class="collapse" onclick={() => (collapsed = !collapsed)} title={collapsed ? 'Show panel' : 'Hide panel'} aria-label="Toggle panel">
      <svg viewBox="0 0 24 24" width="16" height="16"><path d={collapsed ? 'M9 6l6 6-6 6' : 'M15 6l-6 6 6 6'} stroke="currentColor" stroke-width="2" fill="none" stroke-linecap="round" /></svg>
    </button>
  {/if}
  {#if !(collapsed && !mobile)}
    <div class="inner scroll" bind:this={scroller} class:locked={mobile && snap === 'min'}>
      {#if app.selection}
        <nav class="crumbs">
          <button onclick={close}>World</button>
          {#if ['state', 'county', 'precinct', 'race'].includes(app.selection.type)}
            <span>/</span><span>United States</span>
          {/if}
          <button class="close" onclick={close} aria-label="Close">✕</button>
        </nav>
        {#key app.selection}
          {#if app.selection.type === 'country'}
            <CountryDetail code={app.selection.code} />
          {:else if app.selection.type === 'region'}
            <RegionDetail sel={app.selection} />
          {:else if app.selection.type === 'race'}
            <RaceDetail race={app.selection.race} props={app.selection.props} />
          {:else}
            <USDetail sel={app.selection} />
          {/if}
        {/key}
      {:else}
        <WorldOverview />
      {/if}
    </div>
  {/if}
</aside>

<style>
  .panel { position: absolute; z-index: 5; top: 68px; left: 14px; bottom: 14px; width: 380px; display: flex; flex-direction: column; overflow: hidden; }
  .panel.collapsed { width: 40px; bottom: auto; height: 40px; }
  .inner { padding: 16px 18px 22px; flex: 1; }
  .collapse { position: absolute; top: 8px; right: 8px; z-index: 2; background: rgba(255,255,255,.06); border: 1px solid var(--line); border-radius: 8px; width: 26px; height: 26px; display: grid; place-items: center; color: var(--muted); }
  .crumbs { display: flex; align-items: center; gap: 6px; font-size: 12.5px; color: var(--muted); margin: -4px 30px 10px 0; }
  .crumbs button { background: none; border: 0; padding: 0; color: var(--accent); }
  .crumbs .close { margin-left: auto; color: var(--muted); font-size: 15px; padding: 4px 6px; }

  .panel.sheet { top: auto; left: 0; right: 0; bottom: 0; width: auto; border-radius: 18px 18px 0 0; border-bottom: 0;
    transition: height 0.32s cubic-bezier(0.2, 0.9, 0.2, 1); will-change: height; touch-action: none; }
  .panel.sheet.dragging { transition: none; }
  .sheet .inner { padding: 2px 16px calc(18px + env(safe-area-inset-bottom)); touch-action: pan-y; overscroll-behavior: contain; }
  .sheet .inner.locked { overflow: hidden; }
  .sheet .crumbs { margin-right: 0; }
  .grabzone { flex: none; height: 26px; display: grid; place-items: center; cursor: grab; touch-action: none; }
  .handle { width: 42px; height: 5px; border-radius: 3px; background: rgba(255,255,255,.32); }
</style>
