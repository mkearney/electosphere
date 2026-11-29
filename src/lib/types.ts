export interface Entry {
  name?: string;
  name_link?: string;
  leader?: string;
  leader_link?: string;
  party?: string;
  party_link?: string;
  alliance?: string;
  color?: string;
  votes?: number;
  pct?: number;
  seats?: number;
  seats_before?: number;
  seat_change?: string;
  swing?: string;
  electoral_votes?: number;
  running_mate?: string;
  image?: string;
}

export interface Election {
  kind: 'exec' | 'leg';
  article: string;
  url: string;
  date: string;
  first_date?: string;
  title?: string;
  type?: string;
  turnout_pct?: number;
  turnout?: string;
  registered?: number;
  seats_total?: number;
  seats_for_election?: string;
  majority_seats?: number;
  before?: string;
  before_party?: string;
  after?: string;
  after_party?: string;
  map_image?: string;
  map_caption?: string;
  next_election?: string;
  previous_election?: string;
  winner: Entry;
  margin_pct?: number | null;
  total_votes_listed?: number;
  entries: Entry[];
  extra_rows: { label: string; values: Record<string, string> }[];
}

export interface Country {
  code: string;
  name: string;
  dependent?: boolean;
  iso2?: string | null;
  population?: number;
  gdp_md?: number;
  income_group?: string;
  continent?: string;
  subregion?: string;
  primary: 'exec' | 'leg';
  exec?: Election;
  leg?: Election;
}

export interface CountryMeta {
  name: string;
  iso2: string | null;
  label: [number, number];
  bbox: [number, number, number, number];
  pop: number;
  gdp_md: number;
  continent: string;
  subregion: string;
  income: string;
  sov: string;
  type: string;
}

export interface USUnit {
  id: string;
  name: string;
  st: string;
  dem: number;
  rep: number;
  tot: number;
  dem20?: number;
  rep20?: number;
  tot20?: number;
  ev?: number;
  ev_d?: number;
  ev_r?: number;
  aland?: number;
  bbox?: [number, number, number, number];
}

export interface USSummary {
  national: { dem: number; rep: number; tot: number; dem20: number; rep20: number; tot20: number; ev_d: number; ev_r: number };
  states: Record<string, USUnit>;
}

export interface Precinct {
  g: string;
  d: number;
  r: number;
  t: number;
  o: number;
  a?: number;
}

export type Selection =
  | { type: 'country'; code: string }
  | { type: 'state'; st: string }
  | { type: 'county'; unit: USUnit }
  | { type: 'precinct'; p: Precinct; st?: string }
  | { type: 'region'; country: string; layer: string; props: Record<string, unknown> }
  | { type: 'race'; race: 'house' | 'senate' | 'gov'; props: RaceProps };

export type USView = 'house26' | 'senate26' | 'gov26' | 'pres24';

export interface RaceProps {
  id?: string;
  st: string;
  name: string;
  w: string;
  win?: string;
  wp?: number;
  ru?: string;
  rup?: number;
  rp?: string;
  d?: number;
  r?: number;
  m?: number;
  unc?: number;
  flip?: number;
  note?: string;
  cands?: string;
  inc?: string;
  pvi?: string;
  race?: number;
  special?: number;
}

export type Mode = 'margin' | 'turnout' | 'swing' | 'density';
export type Kind = 'primary' | 'exec' | 'leg';
export type Basemap = 'dark' | 'light' | 'satellite';
