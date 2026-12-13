// Area search (D-034): visitors type their locality ("Uttam Nagar", "उत्तम नगर"); we point them to the nearest
// working monitor and say how far it is. The locality list lives in configs/delhi-ncr-areas.csv.

import areasJson from "./generated/areas.json";

export type Area = { en: string; hi: string; lat: number; lon: number; aliases: string[] };
export const AREAS = areasJson as Area[];

type Pt = { lat: number; lon: number };

/** Distance in km (equirectangular; accurate to well under 1% at Delhi's scale). */
export function km(a: Pt, b: Pt): number {
  const r = Math.PI / 180;
  const x = (b.lon - a.lon) * r * Math.cos(((a.lat + b.lat) / 2) * r);
  const y = (b.lat - a.lat) * r;
  return 6371 * Math.hypot(x, y);
}

const norm = (s: string) => s.toLowerCase().replace(/[\s\-.]/g, "");

/** Areas whose English name, Hindi name or alias contains the query; best matches (prefix) first. */
export function findAreas(query: string): Area[] {
  const q = norm(query.trim());
  if (q.length < 2) return [];
  const scored = AREAS.flatMap((a) => {
    const names = [a.en, a.hi, ...a.aliases].map(norm);
    if (names.some((n) => n.startsWith(q))) return [{ a, s: 0 }];
    if (names.some((n) => n.includes(q))) return [{ a, s: 1 }];
    return [];
  });
  return scored.sort((x, y) => x.s - y.s || x.a.en.localeCompare(y.a.en)).map((x) => x.a);
}

/** The nearest station that has a current reading (falls back to the nearest at all). */
export function nearestStation<S extends Pt & { aqi: number | null }>(p: Pt, stations: S[]): { station: S; km: number } | null {
  const ranked = stations.map((s) => ({ station: s, km: km(p, s) })).sort((a, b) => a.km - b.km);
  return ranked.find((r) => r.station.aqi !== null) ?? ranked[0] ?? null;
}
