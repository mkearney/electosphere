<script lang="ts">
  import { app } from '../lib/state.svelte';
  import { clearSelection } from '../lib/map';
  import WorldOverview from './WorldOverview.svelte';
  import CountryDetail from './CountryDetail.svelte';
  import USDetail from './USDetail.svelte';
  import RegionDetail from './RegionDetail.svelte';

  let sheet = $state<'peek' | 'full'>('peek');
  let collapsed = $state(false);
  $effect(() => {
    if (app.selection) {
      sheet = 'full';
      collapsed = false;
    }
  });
</script>

<aside class="panel glass" class:full={sheet === 'full'} class:collapsed>
  <button class="grab" onclick={() => (sheet = sheet === 'full' ? 'peek' : 'full')} aria-label="Expand panel"><span></span></button>
  <button class="collapse" onclick={() => (collapsed = !collapsed)} title={collapsed ? 'Show panel' : 'Hide panel'} aria-label="Toggle panel">
    <svg viewBox="0 0 24 24" width="16" height="16"><path d={collapsed ? 'M9 6l6 6-6 6' : 'M15 6l-6 6 6 6'} stroke="currentColor" stroke-width="2" fill="none" stroke-linecap="round" /></svg>
  </button>
  {#if !collapsed}
    <div class="inner scroll">
      {#if app.selection}
        <nav class="crumbs">
          <button onclick={clearSelection}>World</button>
          {#if app.selection.type === 'state' || app.selection.type === 'county' || app.selection.type === 'precinct'}
            <span>/</span><span>United States</span>
          {/if}
          <button class="close" onclick={clearSelection} aria-label="Close">✕</button>
        </nav>
        {#key app.selection}
          {#if app.selection.type === 'country'}
            <CountryDetail code={app.selection.code} />
          {:else if app.selection.type === 'region'}
            <RegionDetail sel={app.selection} />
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
  .collapsed .collapse { top: 6px; right: 6px; }
  .grab { display: none; }
  .crumbs { display: flex; align-items: center; gap: 6px; font-size: 12.5px; color: var(--muted); margin: -4px 30px 10px 0; }
  .crumbs button { background: none; border: 0; padding: 0; color: var(--accent); }
  .crumbs .close { margin-left: auto; color: var(--muted); font-size: 13px; }
  @media (max-width: 900px) {
    .panel { top: auto; left: 0; right: 0; bottom: 0; width: auto; max-height: 34vh; border-radius: 16px 16px 0 0; transition: max-height 0.25s ease; }
    .panel.full { max-height: 72vh; }
    .panel.collapsed { width: auto; height: auto; max-height: 34vh; }
    .collapse { display: none; }
    .grab { display: block; background: none; border: 0; padding: 8px 0 2px; width: 100%; }
    .grab span { display: block; margin: 0 auto; width: 40px; height: 4px; border-radius: 2px; background: rgba(255,255,255,.25); }
    .inner { padding-top: 6px; }
  }
</style>
