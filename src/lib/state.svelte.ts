import type { Basemap, Kind, Mode, Selection, USView } from './types';
import type { PaletteName } from './colors';

export interface HoverInfo {
  x: number;
  y: number;
  title: string;
  subtitle?: string;
  lines: { label: string; value: string; color?: string }[];
  bar?: { color: string; frac: number }[];
}

export const app = $state({
  mode: 'margin' as Mode,
  us: 'house26' as USView,
  palette: 'modern' as PaletteName,
  flips: true,
  kind: 'primary' as Kind,
  basemap: 'dark' as Basemap,
  terrain: false,
  extrude: false,
  bubbles: false,
  opacity: 0.85,
  hover: null as HoverInfo | null,
  selection: null as Selection | null,
  panel: 'world' as 'world' | 'detail',
  listOpen: false,
  aboutOpen: false,
  zoom: 1.6,
  center: [-40, 28] as [number, number],
  ready: false,
  loadingTiles: false,
  spinning: true,
});
