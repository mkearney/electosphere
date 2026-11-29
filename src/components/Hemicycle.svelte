<script lang="ts">
  interface Group { label: string; seats: number; color: string }
  let { groups, total, majority }: { groups: Group[]; total?: number; majority?: number } = $props();

  const seats = $derived.by(() => {
    const listed = groups.reduce((a, g) => a + g.seats, 0);
    const N = Math.max(listed, total ?? 0);
    if (!N || N > 3000) return { pts: [] as { x: number; y: number; c: string; l: string }[], r: 0, N };
    const all = [...groups];
    if (N > listed) all.push({ label: 'Others / unlisted', seats: N - listed, color: '#59606e' });
    const rows = Math.max(1, Math.round(Math.sqrt(N / 4.2)));
    const r0 = rows === 1 ? 1 : 0.38;
    const radii = Array.from({ length: rows }, (_, i) => (rows === 1 ? 1 : r0 + ((1 - r0) * i) / (rows - 1)));
    const sumR = radii.reduce((a, b) => a + b, 0);
    const per = radii.map((r) => Math.max(1, Math.round((N * r) / sumR)));
    let diff = N - per.reduce((a, b) => a + b, 0);
    for (let i = rows - 1; diff !== 0; i = (i - 1 + rows) % rows) {
      per[i] += Math.sign(diff);
      diff -= Math.sign(diff);
    }
    const spots: { a: number; r: number }[] = [];
    radii.forEach((r, i) => {
      const n = per[i];
      for (let j = 0; j < n; j++) spots.push({ a: n === 1 ? Math.PI / 2 : Math.PI - (Math.PI * j) / (n - 1), r });
    });
    spots.sort((p, q) => q.a - p.a || p.r - q.r);
    const pts: { x: number; y: number; c: string; l: string }[] = [];
    let k = 0;
    for (const g of all) for (let s = 0; s < g.seats && k < spots.length; s++, k++) {
      const p = spots[k];
      pts.push({ x: p.r * Math.cos(p.a), y: -p.r * Math.sin(p.a), c: g.color, l: g.label });
    }
    const r = Math.min(0.06, ((1 - r0) / Math.max(rows - 1, 1)) * 0.42, (Math.PI / Math.max(...per)) * 0.45);
    return { pts, r, N };
  });
</script>

{#if seats.pts.length}
  <figure class="hemi">
    <svg viewBox="-1.08 -1.08 2.16 1.16" role="img" aria-label="Seat distribution">
      {#each seats.pts as p}
        <circle cx={p.x} cy={p.y} r={seats.r} fill={p.c}><title>{p.l}</title></circle>
      {/each}
      <text x="0" y="-0.08" text-anchor="middle" class="n">{seats.N}</text>
      <text x="0" y="0.04" text-anchor="middle" class="m">{majority ? `${majority} for majority` : 'seats'}</text>
    </svg>
  </figure>
{/if}

<style>
  .hemi { margin: 6px 0 0; }
  svg { width: 100%; display: block; }
  .n { font: 700 0.2px var(--display); font-size: 0.2px; fill: var(--text); }
  .m { font-size: 0.075px; fill: var(--muted); }
</style>
