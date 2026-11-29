import {
  Map as MLMap, NavigationControl, ScaleControl, GeolocateControl, AttributionControl, addProtocol, setWorkerUrl,
  type MapGeoJSONFeature, type LngLatBoundsLike, type StyleSpecification,
} from 'maplibre-gl';
import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url';
import 'maplibre-gl/dist/maplibre-gl.css';
import { Protocol } from 'pmtiles';
import { buildBasemap } from './basemaps';
import * as C from './colors';
import { asset, data } from './data';
import { compact, lead, num, pctPts, precinctName, shift } from './format';
import { Z, applyState, electionFor, electionLayers, countryColor } from './layers';
import { app, type HoverInfo } from './state.svelte';
import type { Precinct, RaceProps, USUnit } from './types';

setWorkerUrl(workerUrl);
const protocol = new Protocol({ metadata: true });
addProtocol('pmtiles', protocol.tile);

export let map: MLMap;

const ATTR = [
  'Results: <a href="https://en.wikipedia.org/wiki/List_of_elections">Wikipedia</a> (CC BY-SA)',
  'US precincts: <a href="https://github.com/nytimes/presidential-precinct-map-2024">The New York Times</a>',
  'US counties: <a href="https://github.com/tonmcg/US_County_Level_Election_Results_08-24">tonmcg</a>',
  'Boundaries: <a href="https://www.naturalearthdata.com/">Natural Earth</a>, US Census',
  'Basemap: <a href="https://openfreemap.org">OpenFreeMap</a> © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
].join(' · ');

function sources(): StyleSpecification['sources'] {
  const s: StyleSpecification['sources'] = {
    world: { type: 'vector', url: 'pmtiles://' + asset('tiles/world.pmtiles'), promoteId: undefined },
    us: { type: 'vector', url: 'pmtiles://' + asset('tiles/us.pmtiles') },
    prec: { type: 'vector', url: 'pmtiles://' + asset('tiles/us_precincts.pmtiles') },
    us26: { type: 'vector', url: 'pmtiles://' + asset('tiles/us2026.pmtiles') },
    dem: {
      type: 'raster-dem',
      tiles: ['https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png'],
      encoding: 'terrarium',
      tileSize: 256,
      maxzoom: 14,
      attribution: 'Terrain: <a href="https://registry.opendata.aws/terrain-tiles/">Mapzen/AWS Terrain Tiles</a>',
    },
  };
  for (const l of data.sub.layers) s[`sub-${l.id}`] = { type: 'vector', url: 'pmtiles://' + asset(`tiles/${l.file}`) };
  return s;
}

function installElectionLayers() {
  const style = map.getStyle();
  for (const [id, src] of Object.entries(sources())) if (!map.getSource(id)) map.addSource(id, src);
  const layers = style.layers;
  const anchor = layers.find((l) => l.id === 'waterway')?.id ?? layers.find((l) => l.type === 'symbol')?.id;
  const firstSymbol = layers.find((l) => l.type === 'symbol')?.id;
  const { below, above } = electionLayers();
  for (const l of below) if (!map.getLayer(l.id)) map.addLayer(l, anchor);
  // re-draw water above the choropleth so lakes stay blue
  const water = layers.find((l) => l.id === 'water');
  if (water && !map.getLayer('water-top')) map.addLayer({ ...(water as object), id: 'water-top' } as never, anchor);
  for (const l of above) if (!map.getLayer(l.id)) map.addLayer(l, firstSymbol);
  // put our labels above basemap labels
  for (const id of ['us-state-labels', 'us-county-labels', 'us26-house-labels']) if (map.getLayer(id)) map.moveLayer(id);
  applyAll();
  if (app.terrain) map.setTerrain({ source: 'dem', exaggeration: 1.4 });
}

export function applyAll() {
  if (!map || !map.getLayer('world-fill')) return;
  applyState(map, app);
}

export async function createMap(container: HTMLElement) {
  const style = await buildBasemap(app.basemap);
  const start = parseHash();
  map = new MLMap({
    container,
    style,
    center: start?.center ?? [-40, 28],
    zoom: start?.zoom ?? (window.innerWidth < 700 ? 0.9 : 1.6),
    bearing: start?.bearing ?? 0,
    pitch: start?.pitch ?? 0,
    maxPitch: 80,
    attributionControl: false,
    hash: false,
    canvasContextAttributes: { antialias: true },
  });
  map.addControl(new AttributionControl({ compact: true, customAttribution: ATTR }), 'bottom-right');
  map.addControl(new NavigationControl({ visualizePitch: true, showCompass: true }), 'bottom-right');
  map.addControl(new GeolocateControl({ positionOptions: { enableHighAccuracy: false } }), 'bottom-right');
  map.addControl(new ScaleControl({ unit: 'imperial' }), 'bottom-right');

  map.on('style.load', installElectionLayers);
  map.on('load', () => {
    app.ready = true;
    app.zoom = map.getZoom();
    const c0 = map.getCenter();
    app.center = [c0.lng, c0.lat];
    // start with the attribution collapsed to its (i) button
    container.querySelector('.maplibregl-ctrl-attrib')?.classList.remove('maplibregl-compact-show');
    if (start?.sel) restoreSelection(start.sel);
    else if (!start) startSpin();
  });
  map.on('zoom', () => (app.zoom = map.getZoom()));
  map.on('moveend', () => {
    const c = map.getCenter();
    app.center = [c.lng, c.lat];
    writeHash();
  });
  for (const ev of ['mousedown', 'touchstart', 'wheel', 'dragstart'] as const) map.on(ev, stopSpin);
  map.on('mousemove', onMove);
  map.on('mouseout', clearHover);
  map.on('click', onClick);
  map.on('dataloading', () => (app.loadingTiles = true));
  map.on('idle', () => (app.loadingTiles = false));
  return map;
}

export async function setBasemap(kind: typeof app.basemap) {
  app.basemap = kind;
  const style = await buildBasemap(kind);
  map.setStyle(style, { diff: false });
}

export function setTerrain(on: boolean) {
  app.terrain = on;
  if (!map) return;
  if (on) {
    map.setTerrain({ source: 'dem', exaggeration: 1.4 });
    if (map.getPitch() < 40) map.easeTo({ pitch: 60, duration: 900 });
  } else {
    map.setTerrain(null);
    map.easeTo({ pitch: 0, duration: 700 });
  }
}

export function setExtrude(on: boolean) {
  app.extrude = on;
  applyAll();
  if (on && map.getPitch() < 30) map.easeTo({ pitch: 55, bearing: map.getBearing() || -12, duration: 900 });
  if (!on && !app.terrain) map.easeTo({ pitch: 0, duration: 700 });
}

// ---------------------------------------------------------------- spin
let spinRaf = 0;
function startSpin() {
  app.spinning = true;
  let last = performance.now();
  const step = (t: number) => {
    if (!app.spinning) return;
    const dt = t - last;
    last = t;
    if (map.getZoom() < 3 && !map.isMoving()) {
      const c = map.getCenter();
      c.lng -= dt * 0.0035;
      map.jumpTo({ center: c });
    }
    spinRaf = requestAnimationFrame(step);
  };
  spinRaf = requestAnimationFrame(step);
}
export function stopSpin() {
  app.spinning = false;
  cancelAnimationFrame(spinRaf);
}
export function toggleSpin() {
  if (app.spinning) stopSpin();
  else startSpin();
}

// ---------------------------------------------------------------- hover / click
type Hit = { f: MapGeoJSONFeature; level: 'country' | 'state' | 'county' | 'precinct' | 'region' | 'race'; sub?: string };
const raceOf = () => (app.us === 'house26' ? 'house' : app.us === 'senate26' ? 'senate' : app.us === 'gov26' ? 'gov' : null);

function activeLevels(): string[] {
  const z = map.getZoom();
  const out: string[] = [];
  const usOn = app.mode !== 'turnout';
  const race = raceOf();
  if (race && usOn && z >= Z.stateIn[0] + 0.3) out.push(`us26-${race}-fill`);
  const precinctsOn = usOn && app.mode !== 'swing' && !race;
  if (precinctsOn && z >= Z.precinctIn[0] + 0.3) out.push('us-precincts-fill');
  if (!race && usOn && z >= Z.countyIn[0] + 0.3) out.push('us-counties-fill');
  else if (!race && usOn && z >= Z.stateIn[0] + 0.3) out.push('us-states-fill');
  if (app.mode === 'margin' || app.mode === 'turnout')
    for (const l of data.sub.layers) if (z >= l.minzoom - 0.4) out.push(`sub-${l.id}-fill`);
  out.push('world-fill');
  return out.filter((id) => map.getLayer(id));
}

function pick(point: { x: number; y: number }): Hit | null {
  const layers = activeLevels();
  const feats = map.queryRenderedFeatures([point.x, point.y], { layers });
  if (!feats.length) return null;
  // honour priority order rather than draw order
  for (const id of layers) {
    const f = feats.find((x) => x.layer.id === id);
    if (!f) continue;
    if (id.startsWith('us26-')) return { f, level: 'race', sub: id.split('-')[1] };
    if (id === 'us-precincts-fill') return { f, level: 'precinct' };
    if (id === 'us-counties-fill') return { f, level: 'county' };
    if (id === 'us-states-fill') return { f, level: 'state' };
    if (id.startsWith('sub-')) {
      // only when the cursor is in that country (sub layers are never shown elsewhere)
      return { f, level: 'region', sub: id.slice(4, -5) };
    }
    if (id === 'world-fill') {
      const a3 = f.properties.a3 as string;
      if (a3 === 'USA' && layers.some((l) => l === 'us-states-fill' || l.startsWith('us26-'))) continue;
      return { f, level: 'country' };
    }
  }
  return null;
}

const srcOf = (h: Hit) =>
  h.level === 'precinct' ? { source: 'prec', sourceLayer: 'precincts' }
    : h.level === 'county' ? { source: 'us', sourceLayer: 'counties' }
      : h.level === 'state' ? { source: 'us', sourceLayer: 'states' }
        : h.level === 'region' ? { source: `sub-${h.sub}`, sourceLayer: 'units' }
          : h.level === 'race' ? { source: 'us26', sourceLayer: h.sub! }
          : { source: 'world', sourceLayer: 'countries' };

let hovered: { source: string; sourceLayer: string; id: string | number } | null = null;
let selected: { source: string; sourceLayer: string; id: string | number } | null = null;

function setFS(t: typeof hovered, key: string, v: boolean) {
  if (!t || t.id == null) return;
  try {
    map.setFeatureState({ source: t.source, sourceLayer: t.sourceLayer, id: t.id }, { [key]: v });
  } catch {
    /* source may be gone after a style switch */
  }
}

function clearHover() {
  setFS(hovered, 'hover', false);
  hovered = null;
  app.hover = null;
  map.getCanvas().style.cursor = '';
}

let moveRaf = 0;
function onMove(e: { point: { x: number; y: number } }) {
  cancelAnimationFrame(moveRaf);
  moveRaf = requestAnimationFrame(() => {
    const h = pick(e.point);
    if (!h) return clearHover();
    const t = { ...srcOf(h), id: h.f.id as string | number };
    if (!hovered || hovered.id !== t.id || hovered.source !== t.source) {
      setFS(hovered, 'hover', false);
      hovered = t;
      setFS(hovered, 'hover', true);
    }
    map.getCanvas().style.cursor = 'pointer';
    const info = hoverInfo(h);
    app.hover = info ? { ...info, x: e.point.x, y: e.point.y } : null;
  });
}

function usBar(d: number, r: number, t: number) {
  return t ? [{ color: C.DEM, frac: d / t }, { color: C.OTHER, frac: Math.max(0, (t - d - r) / t) }, { color: C.REP, frac: r / t }] : undefined;
}

function hoverInfo(h: Hit): Omit<HoverInfo, 'x' | 'y'> | null {
  const p = h.f.properties as Record<string, unknown>;
  if (h.level === 'country') {
    const code = p.a3 as string;
    const c = data.world?.countries[code];
    const name = data.meta[code]?.name ?? (p.name as string);
    if (!c) return { title: name, lines: [{ label: 'No recent national election data', value: '' }] };
    const e = electionFor(c, app.kind);
    if (!e) return { title: name, lines: [{ label: `No ${app.kind === 'exec' ? 'presidential' : 'legislative'} election`, value: '' }] };
    const w = e.winner;
    const lines: HoverInfo['lines'] = [];
    lines.push({ label: w.name || w.leader || w.party || 'Winner', value: w.pct != null ? pctPts(w.pct) : w.seats != null ? `${w.seats} seats` : '', color: w.color });
    const r2 = e.entries[1];
    if (r2) lines.push({ label: r2.name || r2.leader || r2.party || '', value: r2.pct != null ? pctPts(r2.pct) : r2.seats != null ? `${r2.seats} seats` : '', color: r2.color });
    if (app.mode === 'turnout') lines.push({ label: 'Turnout', value: e.turnout_pct != null ? pctPts(e.turnout_pct) : '—' });
    return {
      title: name,
      subtitle: `${e.kind === 'exec' ? 'Presidential' : 'Legislative'} · ${e.date.slice(0, 4)}`,
      lines,
      bar: e.entries.filter((x) => x.pct != null).slice(0, 6).map((x) => ({ color: x.color ?? '#999', frac: (x.pct ?? 0) / 100 })),
    };
  }
  if (h.level === 'region') {
    const meta = data.sub.layers.find((l) => l.id === h.sub);
    const lines: HoverInfo['lines'] = [];
    const top = (p.top as string | undefined)?.split('|').filter(Boolean) ?? [];
    for (const item of top.slice(0, 3)) {
      const [k, v] = item.split(':');
      const party = meta?.parties[k];
      lines.push({ label: party?.name ?? k, value: `${Number(v).toFixed(1)}%`, color: party?.color });
    }
    if (!lines.length && p.w) {
      const party = meta?.parties[p.w as string];
      lines.push({ label: party?.name ?? String(p.w), value: 'won', color: party?.color });
    }
    if (p.cand) lines.push({ label: String(p.cand), value: '' });
    if (p.to) lines.push({ label: 'Turnout', value: `${Number(p.to).toFixed(1)}%` });
    return { title: p.name as string, subtitle: meta ? `${meta.unit} · ${meta.election}` : '', lines };
  }
  if (h.level === 'race') {
    const r = p as unknown as RaceProps;
    const label = h.sub === 'house' ? '2026 House' : h.sub === 'senate' ? '2026 Senate' : '2026 governor';
    if (h.sub !== 'house' && !r.race) return { title: r.name, subtitle: label, lines: [{ label: `No ${h.sub === 'gov' ? 'governor' : 'Senate'} race in 2026`, value: '' }] };
    const cands = parseCands(r.cands);
    const lines: HoverInfo['lines'] = cands.slice(0, 3).map((c) => ({ label: c.name, value: c.pct != null ? pctPts(c.pct) : (c.name === r.win ? 'won' : ''), color: C.partyColor(c.party) }));
    if (r.w === 'U') lines.push({ label: 'Not yet called', value: '' });
    else if (r.m != null) lines.push({ label: 'Margin', value: `${r.w}+${r.m.toFixed(1)}` });
    if (r.flip) lines.push({ label: 'Flipped', value: `to ${r.w === 'D' ? 'Democrats' : r.w === 'R' ? 'Republicans' : r.w}`, color: '#ffd166' });
    return {
      title: r.name,
      subtitle: `${label}${r.pvi ? ' · PVI ' + r.pvi : ''}`,
      lines,
      bar: cands.filter((c) => c.pct != null).map((c) => ({ color: C.partyColor(c.party), frac: (c.pct ?? 0) / 100 })),
    };
  }
  if (h.level === 'precinct') {
    const pr = p as unknown as Precinct;
    const fips = pr.g.slice(0, 5);
    const county = data.countyNames[fips] ?? '';
    const st = data.us ? Object.values(data.us.states).find((s) => s.id === fips.slice(0, 2)) : undefined;
    return {
      title: precinctName(pr.g),
      subtitle: `Precinct · ${county}${st ? ', ' + st.st : ''}`,
      lines: [
        { label: 'Harris', value: `${num(pr.d)} · ${pctPts((pr.d / Math.max(pr.t, 1)) * 100)}`, color: C.DEM },
        { label: 'Trump', value: `${num(pr.r)} · ${pctPts((pr.r / Math.max(pr.t, 1)) * 100)}`, color: C.REP },
        { label: 'Margin', value: lead((pr.d - pr.r) / Math.max(pr.t, 1)) },
        ...(app.mode === 'density' && pr.a ? [{ label: 'Votes / km²', value: num(pr.t / pr.a) }] : []),
      ],
      bar: usBar(pr.d, pr.r, pr.t),
    };
  }
  const u = p as unknown as USUnit;
  const m = (u.dem - u.rep) / Math.max(u.tot, 1);
  const lines: HoverInfo['lines'] = [
    { label: 'Harris', value: `${compact(u.dem)} · ${pctPts((u.dem / u.tot) * 100)}`, color: C.DEM },
    { label: 'Trump', value: `${compact(u.rep)} · ${pctPts((u.rep / u.tot) * 100)}`, color: C.REP },
    { label: 'Margin', value: lead(m) },
  ];
  if (app.mode === 'swing' || u.tot20) {
    if (u.tot20) lines.push({ label: 'Shift since 2020', value: shift(m - ((u.dem20 ?? 0) - (u.rep20 ?? 0)) / u.tot20) });
  }
  if (app.mode === 'density' && u.aland) lines.push({ label: 'Votes / km²', value: num(u.tot / (u.aland / 1e6)) });
  if (h.level === 'state') lines.push({ label: 'Electoral votes', value: String(u.ev ?? '') });
  return {
    title: u.name,
    subtitle: h.level === 'state' ? '2024 presidential · state' : `2024 presidential · ${u.st}`,
    lines,
    bar: usBar(u.dem, u.rep, u.tot),
  };
}

export function parseCands(s: string | undefined) {
  return (s ?? '').split('|').filter(Boolean).map((x) => {
    const [name, party, pct] = x.split('~');
    return { name, party, pct: pct ? Number(pct) : null };
  });
}

function onClick(e: { point: { x: number; y: number }; lngLat: { lng: number; lat: number } }) {
  stopSpin();
  const h = pick(e.point);
  if (!h) {
    window.dispatchEvent(new CustomEvent('map-empty-click'));
    return;
  }
  const p = h.f.properties as Record<string, unknown>;
  setSelectedFeature({ ...srcOf(h), id: h.f.id as string | number });
  if (h.level === 'country') {
    const code = p.a3 as string;
    app.selection = { type: 'country', code };
    if (code === 'USA') flyToBbox(data.us?.states ? [-125, 24, -66.5, 49.5] : data.meta[code]?.bbox, 2.4);
    else flyToBbox(data.meta[code]?.bbox);
  } else if (h.level === 'state') {
    const st = p.st as string;
    app.selection = { type: 'state', st };
    flyToBbox(data.us?.states[st]?.bbox);
  } else if (h.level === 'county') {
    app.selection = { type: 'county', unit: { ...(p as unknown as USUnit) } };
    if (map.getZoom() < 6.5) map.flyTo({ center: e.lngLat, zoom: 7, duration: 1100 });
  } else if (h.level === 'precinct') {
    app.selection = { type: 'precinct', p: { ...(p as unknown as Precinct) } };
  } else if (h.level === 'race') {
    app.selection = { type: 'race', race: h.sub as 'house' | 'senate' | 'gov', props: { ...(p as unknown as RaceProps) } };
    if (h.sub === 'house' && map.getZoom() < 5.5) map.flyTo({ center: e.lngLat, zoom: 6, duration: 1100 });
  } else if (h.level === 'region') {
    app.selection = { type: 'region', country: data.sub.layers.find((l) => l.id === h.sub)?.country ?? '', layer: h.sub!, props: { ...p } };
  }
  app.panel = 'detail';
}

function setSelectedFeature(t: typeof selected) {
  setFS(selected, 'sel', false);
  selected = t;
  setFS(selected, 'sel', true);
}

export function clearSelection() {
  setFS(selected, 'sel', false);
  selected = null;
  app.selection = null;
  app.panel = 'world';
  writeHash();
}

export function flyToBbox(b: [number, number, number, number] | undefined, maxZoom = 6.5) {
  if (!b) return;
  const wide = window.innerWidth > 900;
  map.fitBounds(b as LngLatBoundsLike, {
    padding: { top: 70, bottom: wide ? 70 : window.innerHeight * 0.45, left: wide ? 420 : 30, right: wide ? 80 : 30 },
    maxZoom,
    duration: 1600,
    essential: true,
  });
}

/** Select by code without a click (search, list, URL). */
export function selectCountry(code: string, fly = true) {
  stopSpin();
  app.selection = { type: 'country', code };
  app.panel = 'detail';
  const f = map.querySourceFeatures('world', { sourceLayer: 'countries', filter: ['==', ['get', 'a3'], code] })[0];
  setSelectedFeature(f ? { source: 'world', sourceLayer: 'countries', id: f.id as number } : null);
  if (fly) {
    if (code === 'USA') flyToBbox([-125, 24, -66.5, 49.5], 3.2);
    else flyToBbox(data.meta[code]?.bbox);
  }
}

export function selectState(st: string, fly = true) {
  stopSpin();
  app.selection = { type: 'state', st };
  app.panel = 'detail';
  const id = Number(data.us?.states[st]?.id);
  setSelectedFeature(id ? { source: 'us', sourceLayer: 'states', id } : null);
  if (fly) flyToBbox(data.us?.states[st]?.bbox);
}

export function flyToPoint(p: [number, number], zoom: number) {
  stopSpin();
  map.flyTo({ center: p, zoom, duration: 1800, essential: true });
}

/** After flying to a county from search, select it once tiles are in. */
export function selectCountyById(id: string, p: [number, number]) {
  flyToPoint(p, 7.2);
  map.once('idle', () => {
    const f = map.querySourceFeatures('us', { sourceLayer: 'counties', filter: ['==', ['get', 'id'], id] })[0];
    if (f) {
      setSelectedFeature({ source: 'us', sourceLayer: 'counties', id: f.id as number });
      app.selection = { type: 'county', unit: { ...(f.properties as unknown as USUnit) } };
      app.panel = 'detail';
    }
  });
}

export function resetView() {
  clearSelection();
  map.flyTo({ center: [-40, 28], zoom: window.innerWidth < 700 ? 0.9 : 1.6, pitch: 0, bearing: 0, duration: 1800 });
}

// ---------------------------------------------------------------- URL hash
interface HashState {
  center: [number, number];
  zoom: number;
  bearing: number;
  pitch: number;
  sel?: string;
}

function parseHash(): HashState | null {
  const h = new URLSearchParams(location.hash.slice(1));
  const m = h.get('map');
  if (h.get('mode')) app.mode = h.get('mode') as typeof app.mode;
  if (h.get('kind')) app.kind = h.get('kind') as typeof app.kind;
  if (h.get('base')) app.basemap = h.get('base') as typeof app.basemap;
  if (h.get('us')) app.us = h.get('us') as typeof app.us;
  if (h.get('pal')) app.palette = h.get('pal') as typeof app.palette;
  if (!m) return null;
  const [z, lat, lng, b, p] = m.split('/').map(Number);
  if (![z, lat, lng].every(isFinite)) return null;
  return { zoom: z, center: [lng, lat], bearing: b || 0, pitch: p || 0, sel: h.get('sel') ?? undefined };
}

export function writeHash() {
  if (!map) return;
  const c = map.getCenter();
  const h = new URLSearchParams();
  h.set('map', [map.getZoom().toFixed(2), c.lat.toFixed(4), c.lng.toFixed(4), Math.round(map.getBearing()), Math.round(map.getPitch())].join('/'));
  if (app.mode !== 'margin') h.set('mode', app.mode);
  if (app.kind !== 'primary') h.set('kind', app.kind);
  if (app.basemap !== 'dark') h.set('base', app.basemap);
  if (app.us !== 'house26') h.set('us', app.us);
  if (app.palette !== 'modern') h.set('pal', app.palette);
  const s = app.selection;
  if (s?.type === 'country') h.set('sel', `c:${s.code}`);
  if (s?.type === 'state') h.set('sel', `s:${s.st}`);
  if (s?.type === 'county') h.set('sel', `k:${s.unit.id}`);
  history.replaceState(null, '', '#' + h.toString().replace(/%2F/g, '/').replace(/%3A/g, ':'));
}

function restoreSelection(sel: string) {
  const [t, v] = sel.split(':');
  if (t === 'c') selectCountry(v, false);
  if (t === 's') selectState(v, false);
  if (t === 'k') {
    map.once('idle', () => {
      const f = map.querySourceFeatures('us', { sourceLayer: 'counties', filter: ['==', ['get', 'id'], v] })[0];
      if (f) {
        setSelectedFeature({ source: 'us', sourceLayer: 'counties', id: f.id as number });
        app.selection = { type: 'county', unit: { ...(f.properties as unknown as USUnit) } };
        app.panel = 'detail';
      }
    });
  }
}

export { countryColor };
