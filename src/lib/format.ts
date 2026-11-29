const nf = new Intl.NumberFormat('en-US');
const cf = new Intl.NumberFormat('en-US', { notation: 'compact', maximumFractionDigits: 1 });

export const num = (n: number | null | undefined) => (n == null ? '—' : nf.format(Math.round(n)));
export const compact = (n: number | null | undefined) => (n == null ? '—' : cf.format(n));
export const pct = (v: number | null | undefined, digits = 1) => (v == null || !isFinite(v) ? '—' : `${(v * 100).toFixed(digits)}%`);
export const pctPts = (v: number | null | undefined, digits = 1) => (v == null ? '—' : `${v.toFixed(digits)}%`);

/** "R+12.3" / "D+4.0" style margin from a signed D-minus-R share. */
export function lead(m: number | null | undefined, digits = 1): string {
  if (m == null || !isFinite(m)) return '—';
  const v = Math.abs(m * 100).toFixed(digits);
  if (Number(v) === 0) return 'Even';
  return m > 0 ? `D+${v}` : `R+${v}`;
}

export function shift(m: number | null | undefined, digits = 1): string {
  if (m == null || !isFinite(m)) return '—';
  const v = Math.abs(m * 100).toFixed(digits);
  if (Number(v) === 0) return 'No change';
  return m > 0 ? `${v} pts toward D` : `${v} pts toward R`;
}

export function date(iso: string | undefined): string {
  if (!iso) return '—';
  const d = new Date(iso + 'T12:00:00Z');
  return d.toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric', timeZone: 'UTC' });
}

export function ago(iso: string | undefined): string {
  if (!iso) return '';
  const days = Math.round((Date.now() - new Date(iso + 'T12:00:00Z').getTime()) / 86400000);
  if (days < 0) return 'upcoming';
  if (days < 45) return `${days} days ago`;
  const months = Math.round(days / 30.4);
  if (months < 24) return `${months} months ago`;
  return `${(days / 365.25).toFixed(1)} years ago`;
}

export const wikiImg = (file: string | undefined, width = 160) =>
  file ? `https://en.wikipedia.org/wiki/Special:FilePath/${encodeURIComponent(file.replace(/ /g, '_'))}?width=${width}` : undefined;

export const wikiLink = (title: string | undefined) =>
  title ? `https://en.wikipedia.org/wiki/${encodeURIComponent(title.replace(/ /g, '_'))}` : undefined;

export const flag = (iso2: string | null | undefined) => (iso2 ? `https://flagcdn.com/w80/${iso2.toLowerCase()}.png` : undefined);

/** Precinct display name from NYT GEOID ("39091-WEST MANSFIELD" -> "West Mansfield"). */
export function precinctName(geoid: string): string {
  const i = geoid.indexOf('-');
  const raw = i >= 0 ? geoid.slice(i + 1) : geoid;
  return raw
    .replace(/_/g, '.')
    .toLowerCase()
    .replace(/\b([a-z])/g, (c) => c.toUpperCase());
}
