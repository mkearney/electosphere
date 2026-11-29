import type { ExpressionSpecification, LayerSpecification, Map as MLMap } from 'maplibre-gl';
import {
  DEM, DENSITY_STOPS, MARGIN_STOPS, NO_DATA, REP, SWING_STOPS, TURNOUT_STOPS, interp, rampColor, winnerShade,
} from './colors';
import { data } from './data';
import type { Country, Election, Kind, Mode } from './types';

type E = ExpressionSpecification;

// Zoom handoffs
export const Z = { stateIn: [2.4, 3.1], countyIn: [4.6, 5.3], precinctIn: [7.4, 8.1] } as const;

const g = (k: string): E => ['to-number', ['get', k], 0] as E;
const marginExpr = (d: string, r: string, t: string): E => ['/', ['-', g(d), g(r)], ['max', g(t), 1]] as E;
const usMargin = marginExpr('dem', 'rep', 'tot');
const usMargin20 = marginExpr('dem20', 'rep20', 'tot20');
const precMargin = marginExpr('d', 'r', 't');

export function electionFor(c: Country, kind: Kind): Election | undefined {
  if (kind === 'primary') return c[c.primary] ?? c.exec ?? c.leg;
  return c[kind];
}

export function countryColor(c: Country | undefined, mode: Mode, kind: Kind): string {
  if (!c) return NO_DATA;
  const e = electionFor(c, kind);
  if (!e) return NO_DATA;
  if (mode === 'turnout') return e.turnout_pct != null ? rampColor(TURNOUT_STOPS, e.turnout_pct) : NO_DATA;
  if (mode === 'margin') return winnerShade(e.winner.color, e.margin_pct ?? null);
  return NO_DATA;
}

function worldColorExpr(mode: Mode, kind: Kind): E {
  const pairs: string[] = [];
  const world = data.world?.countries ?? {};
  for (const code of Object.keys(data.meta)) {
    pairs.push(code, countryColor(world[code], mode, kind));
  }
  if (!pairs.length) return NO_DATA as unknown as E;
  return ['match', ['get', 'a3'], ...pairs, NO_DATA] as unknown as E;
}

function usColor(mode: Mode, level: 'state' | 'county' | 'precinct'): E {
  if (level === 'precinct') {
    if (mode === 'density')
      return ['case', ['>', g('a'), 0], interp(['/', g('t'), g('a')] as E, DENSITY_STOPS), NO_DATA] as E;
    if (mode === 'swing') return NO_DATA as unknown as E;
    return ['case', ['>', g('t'), 0], interp(precMargin, MARGIN_STOPS), NO_DATA] as E;
  }
  if (mode === 'swing')
    return ['case', ['>', g('tot20'), 0], interp(['-', usMargin, usMargin20] as E, SWING_STOPS), NO_DATA] as E;
  if (mode === 'density')
    return ['case', ['>', g('aland'), 0], interp(['/', g('tot'), ['/', g('aland'), 1e6]] as E, DENSITY_STOPS), NO_DATA] as E;
  return ['case', ['>', g('tot'), 0], interp(usMargin, MARGIN_STOPS), NO_DATA] as E;
}

const hoverOp = (on: number, off = 0): E =>
  ['case', ['boolean', ['feature-state', 'sel'], false], on, ['boolean', ['feature-state', 'hover'], false], on * 0.85, off] as E;

/** All election layers (inserted below basemap labels). */
export function electionLayers(): { below: LayerSpecification[]; above: LayerSpecification[] } {
  const below: LayerSpecification[] = [
    { id: 'world-fill', type: 'fill', source: 'world', 'source-layer': 'countries', paint: { 'fill-color': NO_DATA } },
    { id: 'us-states-fill', type: 'fill', source: 'us', 'source-layer': 'states', minzoom: 2, maxzoom: 7, paint: { 'fill-color': NO_DATA } },
    { id: 'us-counties-fill', type: 'fill', source: 'us', 'source-layer': 'counties', minzoom: 4.4, paint: { 'fill-color': NO_DATA } },
    { id: 'us-precincts-fill', type: 'fill', source: 'prec', 'source-layer': 'precincts', minzoom: 7.2, paint: { 'fill-color': NO_DATA } },
  ];
  for (const s of data.sub.layers) {
    below.push({ id: `sub-${s.id}-fill`, type: 'fill', source: `sub-${s.id}`, 'source-layer': 'units', minzoom: Math.max(0, s.minzoom - 0.8), paint: { 'fill-color': NO_DATA } });
  }
  const lineColor = 'rgba(255,255,255,0.5)';
  const above: LayerSpecification[] = [
    { id: 'us-precincts-line', type: 'line', source: 'prec', 'source-layer': 'precincts', minzoom: 9, paint: { 'line-color': lineColor, 'line-width': ['interpolate', ['linear'], ['zoom'], 9, 0.15, 13, 0.8], 'line-opacity': ['interpolate', ['linear'], ['zoom'], 9, 0, 10, 0.6] } },
    { id: 'us-counties-line', type: 'line', source: 'us', 'source-layer': 'counties', minzoom: 4.6, paint: { 'line-color': lineColor, 'line-width': ['interpolate', ['linear'], ['zoom'], 5, 0.3, 9, 1.2, 12, 2], 'line-opacity': ['interpolate', ['linear'], ['zoom'], 4.6, 0, 5.4, 0.7] } },
    { id: 'us-states-line', type: 'line', source: 'us', 'source-layer': 'states', minzoom: 2.4, paint: { 'line-color': 'rgba(255,255,255,0.85)', 'line-width': ['interpolate', ['linear'], ['zoom'], 3, 0.6, 6, 1.6, 10, 3] } },
    { id: 'world-line', type: 'line', source: 'world', 'source-layer': 'countries', paint: { 'line-color': 'rgba(255,255,255,0.6)', 'line-width': ['interpolate', ['linear'], ['zoom'], 0, 0.3, 4, 0.8, 8, 1.5] } },
  ];
  for (const s of data.sub.layers) {
    above.unshift({ id: `sub-${s.id}-line`, type: 'line', source: `sub-${s.id}`, 'source-layer': 'units', minzoom: s.minzoom - 0.6, paint: { 'line-color': lineColor, 'line-width': ['interpolate', ['linear'], ['zoom'], 4, 0.3, 9, 1.2], 'line-opacity': ['interpolate', ['linear'], ['zoom'], s.minzoom - 0.6, 0, s.minzoom + 0.2, 0.7] } });
    above.push({ id: `sub-${s.id}-hover`, type: 'line', source: `sub-${s.id}`, 'source-layer': 'units', minzoom: s.minzoom - 0.6, paint: { 'line-color': '#fff', 'line-width': 2.5, 'line-opacity': hoverOp(1) } });
  }
  above.push(
    // 3D extrusions (off by default)
    { id: 'us-counties-3d', type: 'fill-extrusion', source: 'us', 'source-layer': 'counties', minzoom: 3, layout: { visibility: 'none' }, paint: { 'fill-extrusion-color': NO_DATA, 'fill-extrusion-opacity': 0.9 } },
    { id: 'us-precincts-3d', type: 'fill-extrusion', source: 'prec', 'source-layer': 'precincts', minzoom: 7.2, layout: { visibility: 'none' }, paint: { 'fill-extrusion-color': NO_DATA, 'fill-extrusion-opacity': 0.9 } },
    // Hover / selection outlines
    { id: 'world-hover', type: 'line', source: 'world', 'source-layer': 'countries', paint: { 'line-color': '#ffffff', 'line-width': ['interpolate', ['linear'], ['zoom'], 0, 1.5, 6, 3], 'line-opacity': hoverOp(1) } },
    { id: 'us-states-hover', type: 'line', source: 'us', 'source-layer': 'states', minzoom: 2, paint: { 'line-color': '#ffffff', 'line-width': 2.5, 'line-opacity': hoverOp(1) } },
    { id: 'us-counties-hover', type: 'line', source: 'us', 'source-layer': 'counties', minzoom: 4.4, paint: { 'line-color': '#ffffff', 'line-width': 2.2, 'line-opacity': hoverOp(1) } },
    { id: 'us-precincts-hover', type: 'line', source: 'prec', 'source-layer': 'precincts', minzoom: 7.2, paint: { 'line-color': '#ffffff', 'line-width': 2, 'line-opacity': hoverOp(1) } },
    // Bubbles: vote margin
    {
      id: 'us-state-bubbles', type: 'circle', source: 'us', 'source-layer': 'state_points', maxzoom: 4.8, layout: { visibility: 'none' },
      paint: {
        'circle-color': ['case', ['>', g('dem'), g('rep')], DEM, REP],
        'circle-opacity': 0.75, 'circle-stroke-color': '#fff', 'circle-stroke-width': 0.6,
        'circle-radius': ['interpolate', ['linear'], ['zoom'], 2, ['*', ['sqrt', ['abs', ['-', g('dem'), g('rep')]]], 0.012], 4.8, ['*', ['sqrt', ['abs', ['-', g('dem'), g('rep')]]], 0.04]],
      },
    },
    {
      id: 'us-county-bubbles', type: 'circle', source: 'us', 'source-layer': 'county_points', minzoom: 4.4, layout: { visibility: 'none' },
      paint: {
        'circle-color': ['case', ['>', g('dem'), g('rep')], DEM, REP],
        'circle-opacity': 0.75, 'circle-stroke-color': '#fff', 'circle-stroke-width': 0.5,
        'circle-radius': ['interpolate', ['exponential', 2], ['zoom'], 4.4, ['*', ['sqrt', ['abs', ['-', g('dem'), g('rep')]]], 0.02], 10, ['*', ['sqrt', ['abs', ['-', g('dem'), g('rep')]]], 1.0]],
      },
    },
    // Margin labels
    {
      id: 'us-state-labels', type: 'symbol', source: 'us', 'source-layer': 'state_points', minzoom: 3.2, maxzoom: 6,
      layout: {
        'text-field': ['format', ['get', 'st'], { 'font-scale': 0.85 }, '\n', {}, ['concat', ['case', ['>', g('dem'), g('rep')], 'D+', 'R+'], ['number-format', ['*', 100, ['abs', usMargin]], { 'max-fraction-digits': 1 }]], { 'font-scale': 1 }],
        'text-font': ['Noto Sans Bold'], 'text-size': ['interpolate', ['linear'], ['zoom'], 3, 10, 6, 14],
        'text-allow-overlap': false,
      },
      paint: { 'text-color': '#fff', 'text-halo-color': 'rgba(0,0,0,0.65)', 'text-halo-width': 1.3 },
    },
    {
      id: 'us-county-labels', type: 'symbol', source: 'us', 'source-layer': 'county_points', minzoom: 6.6, maxzoom: 9,
      layout: {
        'text-field': ['format', ['get', 'name'], { 'font-scale': 0.8 }, '\n', {}, ['concat', ['case', ['>', g('dem'), g('rep')], 'D+', 'R+'], ['number-format', ['*', 100, ['abs', usMargin]], { 'max-fraction-digits': 0 }]], {}],
        'text-font': ['Noto Sans Regular'], 'text-size': 11, 'symbol-sort-key': ['-', 0, g('tot')],
      },
      paint: { 'text-color': '#fff', 'text-halo-color': 'rgba(0,0,0,0.6)', 'text-halo-width': 1.2 },
    },
  );
  return { below, above };
}

/** Push the current app state (mode, kind, opacity, toggles) into the map's paint properties. */
export function applyState(map: MLMap, s: { mode: Mode; kind: Kind; opacity: number; extrude: boolean; bubbles: boolean }) {
  const op = s.opacity;
  const usVisible = s.mode !== 'turnout';
  const worldColors = worldColorExpr(s.mode, s.kind);
  const isUS: E = ['==', ['get', 'a3'], 'USA'] as E;
  const subCodes = data.sub.layers.map((l) => l.country);
  const firstSubZoom: Record<string, number> = {};
  for (const l of data.sub.layers) firstSubZoom[l.country] = Math.min(firstSubZoom[l.country] ?? 99, l.minzoom);

  const has = (id: string) => !!map.getLayer(id);
  const set = (id: string, k: string, v: unknown) => has(id) && map.setPaintProperty(id, k as never, v as never);
  const vis = (id: string, on: boolean) => has(id) && map.setLayoutProperty(id, 'visibility', on ? 'visible' : 'none');

  set('world-fill', 'fill-color', worldColors);
  // World fill fades out for countries that have finer-grained layers at that zoom.
  const usFade = usVisible ? 0 : op;
  const subFadeCase = (zoomIdx: number): E => {
    if (!subCodes.length || s.mode !== 'margin') return op as unknown as E;
    const pairs: (string | number)[] = [];
    for (const [code, z] of Object.entries(firstSubZoom)) pairs.push(code, zoomIdx >= z ? 0 : op);
    return ['match', ['get', 'a3'], ...pairs, op] as unknown as E;
  };
  const stops: (number | E)[] = [];
  const zs = Array.from(new Set([0, Z.stateIn[0], Z.stateIn[1], ...Object.values(firstSubZoom).flatMap((z) => [z - 0.8, z]), 8, 12])).sort((a, b) => a - b);
  for (const z of zs) {
    const usOp = z >= Z.stateIn[1] ? usFade : op;
    const other = z >= 12 ? op * 0.55 : z >= 8 ? op * 0.7 : op;
    stops.push(z, ['case', isUS, usOp, subFadeCase(z) === (op as unknown as E) ? other : ['min', other, subFadeCase(z)]] as E);
  }
  set('world-fill', 'fill-opacity', ['interpolate', ['linear'], ['zoom'], ...stops]);

  for (const l of data.sub.layers) {
    const id = `sub-${l.id}-fill`;
    const color: E = s.mode === 'turnout'
      ? (['case', ['>', g('to'), 0], interp(g('to'), TURNOUT_STOPS), NO_DATA] as E)
      : s.mode === 'margin' ? (['coalesce', ['get', 'c'], NO_DATA] as E) : (NO_DATA as unknown as E);
    set(id, 'fill-color', color);
    const on = s.mode === 'margin' || s.mode === 'turnout';
    set(id, 'fill-opacity', on ? ['interpolate', ['linear'], ['zoom'], l.minzoom - 0.8, 0, l.minzoom, op, 12, op * 0.75] : 0);
  }

  set('us-states-fill', 'fill-color', usColor(s.mode, 'state'));
  set('us-states-fill', 'fill-opacity', usVisible ? ['interpolate', ['linear'], ['zoom'], Z.stateIn[0], 0, Z.stateIn[1], op, Z.countyIn[0], op, Z.countyIn[1], 0] : 0);
  set('us-counties-fill', 'fill-color', usColor(s.mode, 'county'));
  const precinctsOn = usVisible && s.mode !== 'swing';
  set('us-counties-fill', 'fill-opacity', usVisible ? ['interpolate', ['linear'], ['zoom'], Z.countyIn[0], 0, Z.countyIn[1], op, Z.precinctIn[0], op, Z.precinctIn[1], precinctsOn ? op * 0.3 : op * 0.85, 12, precinctsOn ? op * 0.25 : op * 0.6] : 0);
  set('us-precincts-fill', 'fill-color', usColor(s.mode, 'precinct'));
  set('us-precincts-fill', 'fill-opacity', precinctsOn ? ['interpolate', ['linear'], ['zoom'], Z.precinctIn[0], 0, Z.precinctIn[1], Math.min(1, op + 0.05), 12, op * 0.85, 15, op * 0.6] : 0);

  for (const id of ['us-states-line', 'us-counties-line', 'us-precincts-line', 'us-state-labels', 'us-county-labels']) vis(id, usVisible);
  vis('us-precincts-line', precinctsOn);
  vis('us-state-labels', usVisible && s.mode === 'margin' && !s.bubbles);
  vis('us-county-labels', usVisible && s.mode === 'margin' && !s.bubbles);

  // 3D
  const ext = s.extrude && usVisible;
  vis('us-counties-3d', ext);
  vis('us-precincts-3d', ext && precinctsOn);
  if (ext) {
    set('us-counties-3d', 'fill-extrusion-color', usColor(s.mode, 'county'));
    set('us-counties-3d', 'fill-extrusion-height', ['*', ['sqrt', ['/', g('tot'), ['max', ['/', g('aland'), 1e6], 0.5]]], 2500]);
    set('us-counties-3d', 'fill-extrusion-opacity', 0.92);
    set('us-precincts-3d', 'fill-extrusion-color', usColor(s.mode, 'precinct'));
    set('us-precincts-3d', 'fill-extrusion-height', ['*', ['sqrt', ['/', g('t'), ['max', g('a'), 0.05]]], 60]);
    // hide counties 3d where precincts take over
    map.setLayerZoomRange('us-counties-3d', 3, precinctsOn ? 7.8 : 24);
  }
  vis('us-state-bubbles', s.bubbles && usVisible);
  vis('us-county-bubbles', s.bubbles && usVisible);
}
