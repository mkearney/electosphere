import type { Country, CountryMeta, RaceProps, USSummary } from './types';

export interface US2026 {
  house: { seats: Record<string, number>; flips: number; total: number };
  senate: { races: Record<string, number>; flips: number; total: number; states: Record<string, RaceProps> };
  gov: { races: Record<string, number>; flips: number; total: number; states: Record<string, RaceProps> };
  house_districts: Record<string, { name: string; w: string; m?: number; win?: string; flip: number }>;
}

const base = new URL('./', document.baseURI).href;
export const asset = (p: string) => new URL(p, base).href;

async function getJSON<T>(path: string, fallback: T): Promise<T> {
  try {
    const r = await fetch(asset(path));
    if (!r.ok) throw new Error(r.statusText);
    return (await r.json()) as T;
  } catch (e) {
    console.warn('failed to load', path, e);
    return fallback;
  }
}

export interface WorldData {
  generated: string;
  source: string;
  countries: Record<string, Country>;
}

export interface SubnationalIndex {
  layers: {
    id: string;
    country: string;
    name: string;
    election: string;
    date: string;
    unit: string;
    file: string;
    minzoom: number;
    source: string;
    source_url: string;
    parties: Record<string, { name: string; color: string }>;
  }[];
}

export const data = {
  world: null as WorldData | null,
  meta: {} as Record<string, CountryMeta>,
  us: null as USSummary | null,
  us26: null as US2026 | null,
  countyNames: {} as Record<string, string>,
  search: [] as SearchItem[],
  sub: { layers: [] } as SubnationalIndex,
};

export interface SearchItem {
  n: string;
  k: 'country' | 'state' | 'county' | 'region';
  c: string;
  st?: string;
  id?: string;
  p: [number, number];
  bbox?: [number, number, number, number];
  extra?: string;
}

export async function loadAll() {
  const [world, meta, us, names, usSearch, sub, subSearch, us26, us26Search] = await Promise.all([
    getJSON<WorldData>('data/world_elections.json', { generated: '', source: '', countries: {} }),
    getJSON<Record<string, CountryMeta>>('data/countries_meta.json', {}),
    getJSON<USSummary | null>('data/us_summary.json', null),
    getJSON<Record<string, string>>('data/us_county_names.json', {}),
    getJSON<SearchItem[]>('data/us_search.json', []),
    getJSON<SubnationalIndex>('data/subnational/index.json', { layers: [] }),
    getJSON<SearchItem[]>('data/subnational/search.json', []),
    getJSON<US2026 | null>('data/us2026.json', null),
    getJSON<SearchItem[]>('data/us2026_search.json', []),
  ]);
  data.us26 = us26;
  data.world = world;
  data.meta = meta;
  data.us = us;
  data.countyNames = names;
  data.sub = sub;
  const countries: SearchItem[] = Object.entries(meta)
    .filter(([code]) => world.countries[code] || meta[code].type !== 'Indeterminate')
    .map(([code, m]) => ({ n: m.name, k: 'country', c: code, p: m.label, bbox: m.bbox }));
  data.search = [...countries, ...usSearch, ...us26Search, ...subSearch];
}
