import type { ExpressionSpecification } from 'maplibre-gl';

// Partisan palettes. Negative = Republican lead, positive = Democratic lead.
// Values are `let` exports so importers see the active palette (ES live bindings); setPalette() swaps them.
export type PaletteName = 'modern' | 'classic' | 'colorblind';

interface Palette {
  label: string;
  dem: string;
  rep: string;
  other: string;
  margin: [number, string][];
  swing: [number, string][];
}

export const PALETTES: Record<PaletteName, Palette> = {
  modern: {
    label: 'Modern',
    dem: '#4d7dff',
    rep: '#ff4d6a',
    other: '#a99bd6',
    margin: [
      [-0.7, '#ffb8ab'], [-0.5, '#ff7d82'], [-0.3, '#ff4565'], [-0.12, '#c4304f'], [-0.03, '#6f2c48'],
      [0, '#2f2b42'],
      [0.03, '#2f3f7c'], [0.12, '#2f5bd2'], [0.3, '#3f7dff'], [0.5, '#66a3ff'], [0.7, '#a6c9ff'],
    ],
    swing: [
      [-0.15, '#ff7d82'], [-0.08, '#e23f5e'], [-0.03, '#8e2f4c'], [-0.005, '#3d2e44'], [0, '#2f2b42'],
      [0.005, '#2f3557'], [0.03, '#2f4f9e'], [0.08, '#3f7dff'], [0.15, '#8ab8ff'],
    ],
  },
  classic: {
    label: 'Classic',
    dem: '#2f6bd6',
    rep: '#d8343d',
    other: '#9a8fb0',
    margin: [
      [-0.6, '#7f0d12'], [-0.4, '#b3202a'], [-0.2, '#dd5a4f'], [-0.08, '#f09a86'], [-0.01, '#f6d3c9'],
      [0, '#ece6ee'],
      [0.01, '#cfdcf3'], [0.08, '#8fb3e8'], [0.2, '#4f84d6'], [0.4, '#2154b0'], [0.6, '#0f2f78'],
    ],
    swing: [
      [-0.15, '#a3161f'], [-0.08, '#d9534a'], [-0.03, '#f2a08f'], [-0.005, '#f7dcd5'], [0, '#eeeeee'],
      [0.005, '#d8e3f5'], [0.03, '#93b4e6'], [0.08, '#4a7fd3'], [0.15, '#173f96'],
    ],
  },
  colorblind: {
    label: 'Colorblind-safe',
    dem: '#7b6cc4',
    rep: '#e8892a',
    other: '#9aa0a6',
    margin: [
      [-0.6, '#7f3b08'], [-0.4, '#b35806'], [-0.2, '#e08214'], [-0.08, '#fdb863'], [-0.01, '#fee0b6'],
      [0, '#f2efe9'],
      [0.01, '#d8daeb'], [0.08, '#b2abd2'], [0.2, '#8073ac'], [0.4, '#542788'], [0.6, '#2d004b'],
    ],
    swing: [
      [-0.15, '#b35806'], [-0.08, '#e08214'], [-0.03, '#fdb863'], [-0.005, '#fee0b6'], [0, '#f2efe9'],
      [0.005, '#d8daeb'], [0.03, '#b2abd2'], [0.08, '#8073ac'], [0.15, '#542788'],
    ],
  },
};

export let MARGIN_STOPS = PALETTES.modern.margin;
export let SWING_STOPS = PALETTES.modern.swing;
export let DEM = PALETTES.modern.dem;
export let REP = PALETTES.modern.rep;
export let OTHER = PALETTES.modern.other;

export function setPalette(name: PaletteName) {
  const p = PALETTES[name] ?? PALETTES.modern;
  MARGIN_STOPS = p.margin;
  SWING_STOPS = p.swing;
  DEM = p.dem;
  REP = p.rep;
  OTHER = p.other;
}

export const TURNOUT_STOPS: [number, string][] = [
  [20, '#2b1a4a'],
  [40, '#5a2a7a'],
  [55, '#9b3f82'],
  [65, '#d6656b'],
  [75, '#f39a51'],
  [85, '#f9dd6a'],
];

// votes per km² (log-ish ramp)
export const DENSITY_STOPS: [number, string][] = [
  [0, '#14213d'],
  [1, '#1f3b6e'],
  [10, '#335c9e'],
  [100, '#4f8fc0'],
  [1000, '#8fd0c8'],
  [5000, '#e8f6a0'],
];

export const NO_DATA = '#575c69';

export function interp(input: ExpressionSpecification, stops: [number, string][]): ExpressionSpecification {
  const flat: (number | string)[] = [];
  for (const [v, c] of stops) flat.push(v, c);
  return ['interpolate', ['linear'], input, ...flat] as unknown as ExpressionSpecification;
}

export function rampColor(stops: [number, string][], v: number): string {
  if (v <= stops[0][0]) return stops[0][1];
  for (let i = 1; i < stops.length; i++) {
    if (v <= stops[i][0]) {
      const [v0, c0] = stops[i - 1];
      const [v1, c1] = stops[i];
      return mix(c0, c1, (v - v0) / (v1 - v0));
    }
  }
  return stops[stops.length - 1][1];
}

export function hexToRgb(hex: string): [number, number, number] {
  let h = hex.replace('#', '');
  if (h.length === 3) h = h.split('').map((c) => c + c).join('');
  const n = parseInt(h, 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

export function rgbToHex([r, g, b]: [number, number, number]): string {
  return '#' + [r, g, b].map((x) => Math.round(Math.max(0, Math.min(255, x))).toString(16).padStart(2, '0')).join('');
}

export function mix(a: string, b: string, t: number): string {
  const A = hexToRgb(a);
  const B = hexToRgb(b);
  return rgbToHex([A[0] + (B[0] - A[0]) * t, A[1] + (B[1] - A[1]) * t, A[2] + (B[2] - A[2]) * t]);
}

export function luminance(hex: string): number {
  const [r, g, b] = hexToRgb(hex).map((v) => {
    const c = v / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

/** Winner colour softened toward neutral when the race was close. */
export function winnerShade(color: string | undefined, marginPts: number | null | undefined): string {
  const c = color ?? '#9a9aa5';
  if (marginPts == null) return mix(c, '#d9d9df', 0.15);
  const t = Math.max(0, Math.min(1, marginPts / 30));
  // very dark party colours (e.g. CDU/CSU black) would wash out to "no data" gray, so keep them dark
  if (luminance(c) < 0.03) return mix('#77737f', c, 0.45 + 0.55 * t);
  return mix('#e6e3ea', c, 0.35 + 0.65 * t);
}


export const partyColor = (p: string | null | undefined) => (p === 'D' ? DEM : p === 'R' ? REP : OTHER);

export function usMarginColor(dem: number, rep: number, tot: number): string {
  if (!tot) return NO_DATA;
  return rampColor(MARGIN_STOPS, (dem - rep) / tot);
}
