import type { ExpressionSpecification } from 'maplibre-gl';

// Diverging partisan palette (negative = Republican lead, positive = Democratic lead).
export const MARGIN_STOPS: [number, string][] = [
  [-0.6, '#7f0d12'],
  [-0.4, '#b3202a'],
  [-0.2, '#dd5a4f'],
  [-0.08, '#f09a86'],
  [-0.01, '#f6d3c9'],
  [0, '#ece6ee'],
  [0.01, '#cfdcf3'],
  [0.08, '#8fb3e8'],
  [0.2, '#4f84d6'],
  [0.4, '#2154b0'],
  [0.6, '#0f2f78'],
];

// Swing (change in D-R margin). Negative = shift toward Republicans.
export const SWING_STOPS: [number, string][] = [
  [-0.15, '#a3161f'],
  [-0.08, '#d9534a'],
  [-0.03, '#f2a08f'],
  [-0.005, '#f7dcd5'],
  [0, '#eeeeee'],
  [0.005, '#d8e3f5'],
  [0.03, '#93b4e6'],
  [0.08, '#4a7fd3'],
  [0.15, '#173f96'],
];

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

export const NO_DATA = '#3e4452';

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

export const DEM = '#2f6bd6';
export const REP = '#d8343d';
export const OTHER = '#9a8fb0';

export function usMarginColor(dem: number, rep: number, tot: number): string {
  if (!tot) return NO_DATA;
  return rampColor(MARGIN_STOPS, (dem - rep) / tot);
}
