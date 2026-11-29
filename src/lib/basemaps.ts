import type { StyleSpecification, LayerSpecification } from 'maplibre-gl';
import type { Basemap } from './types';

const OFM = 'https://tiles.openfreemap.org/styles/';
const cache = new Map<string, StyleSpecification>();

async function fetchStyle(name: string): Promise<StyleSpecification> {
  if (cache.has(name)) return structuredClone(cache.get(name)!);
  const r = await fetch(OFM + name);
  const s = (await r.json()) as StyleSpecification;
  cache.set(name, s);
  return structuredClone(s);
}

const SKY_DARK = {
  'sky-color': '#05070d',
  'horizon-color': '#1a2a4a',
  'fog-color': '#0b1020',
  'sky-horizon-blend': 0.6,
  'horizon-fog-blend': 0.6,
  'fog-ground-blend': 0.9,
  'atmosphere-blend': ['interpolate', ['linear'], ['zoom'], 0, 1, 5, 1, 7, 0],
};
const SKY_LIGHT = { ...SKY_DARK, 'sky-color': '#cfe3ff', 'horizon-color': '#ffffff', 'fog-color': '#eef3fb' };

/** Tone a basemap down so election colours carry the map. */
function tone(style: StyleSpecification, dark: boolean) {
  for (const l of style.layers) {
    const id = l.id;
    if (l.type === 'background') {
      l.paint = { ...(l.paint || {}), 'background-color': dark ? '#0e1118' : '#eef0f3' };
    }
    if (id === 'water' && l.type === 'fill') {
      l.paint = { ...(l.paint || {}), 'fill-color': dark ? '#0a1a2c' : '#c9d8e6' };
    }
    if (l.type === 'symbol' && l.layout && 'text-field' in l.layout) {
      l.paint = {
        ...(l.paint || {}),
        'text-color': dark ? '#e8ebf2' : '#1f2430',
        'text-halo-color': dark ? 'rgba(10,12,18,0.85)' : 'rgba(255,255,255,0.9)',
        'text-halo-width': 1.4,
      };
    }
    if (l.type === 'line' && /^(highway|railway|road|aeroway)/.test(id)) {
      (l as LayerSpecification & { paint: Record<string, unknown> }).paint = { ...(l.paint || {}), 'line-opacity': dark ? 0.45 : 0.6 };
    }
    if (id.startsWith('boundary_country')) {
      (l as LayerSpecification & { paint: Record<string, unknown> }).paint = {
        ...(l.paint || {}),
        'line-color': dark ? 'rgba(255,255,255,0.55)' : 'rgba(30,30,40,0.55)',
      };
    }
  }
}

export async function buildBasemap(kind: Basemap): Promise<StyleSpecification> {
  if (kind === 'satellite') {
    const labels = await fetchStyle('dark');
    tone(labels, true);
    const keep = labels.layers.filter(
      (l) => (l.type === 'symbol' && /^place_|water_name|highway_name/.test(l.id)) || l.id.startsWith('boundary_'),
    );
    return {
      version: 8,
      glyphs: labels.glyphs,
      sprite: labels.sprite,
      sources: {
        ...labels.sources,
        imagery: {
          type: 'raster',
          tiles: ['https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}'],
          tileSize: 256,
          maxzoom: 19,
          attribution:
            'Imagery © <a href="https://www.esri.com/">Esri</a>, Maxar, Earthstar Geographics, and the GIS User Community',
        },
      },
      layers: [
        { id: 'background', type: 'background', paint: { 'background-color': '#000' } },
        { id: 'imagery', type: 'raster', source: 'imagery', paint: { 'raster-saturation': -0.15 } },
        { id: 'waterway', type: 'background', layout: { visibility: 'none' } },
        ...keep,
      ],
      sky: SKY_DARK as StyleSpecification['sky'],
      projection: { type: 'globe' },
    } as StyleSpecification;
  }
  const s = await fetchStyle(kind === 'dark' ? 'dark' : 'positron');
  tone(s, kind === 'dark');
  s.sky = (kind === 'dark' ? SKY_DARK : SKY_LIGHT) as StyleSpecification['sky'];
  s.projection = { type: 'globe' };
  return s;
}
