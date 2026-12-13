// Build step (runs before `next build` and `next dev`): turns the city config into small JSON files the
// static site can import. Station pages are generated from this list (D-033), and area search uses the
// localities file (D-034). Nothing here is secret; both inputs live in configs/.
import { readFileSync, writeFileSync, mkdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { parse } from "yaml";

const here = dirname(fileURLToPath(import.meta.url));
const root = join(here, "..", "..");
const out = join(here, "..", "lib", "generated");
mkdirSync(out, { recursive: true });

const cfg = parse(readFileSync(join(root, "configs", "delhi-ncr.yaml"), "utf8"));
const stations = cfg.stations.map((s) => ({ id: s.id, name: s.name, agency: s.agency, lat: s.lat, lon: s.lon, city: s.cpcb_city ?? null }));
writeFileSync(join(out, "stations.json"), JSON.stringify(stations));

const rows = readFileSync(join(root, "configs", "delhi-ncr-areas.csv"), "utf8")
  .split("\n")
  .filter((l) => l.trim() && !l.startsWith("#"));
const [header, ...body] = rows;
if (header.trim() !== "name_en,name_hi,lat,lon,aliases") throw new Error(`unexpected areas header: ${header}`);
const areas = body.map((l, i) => {
  const [en, hi, lat, lon, aliases = ""] = l.split(",");
  const a = { en: en.trim(), hi: hi.trim(), lat: Number(lat), lon: Number(lon), aliases: aliases.trim() ? aliases.trim().split("|") : [] };
  if (!a.en || !a.hi || !(a.lat > 28 && a.lat < 29.3) || !(a.lon > 76.6 && a.lon < 77.8)) throw new Error(`bad area row ${i + 2}: ${l}`);
  return a;
});
writeFileSync(join(out, "areas.json"), JSON.stringify(areas));
console.log(`gen-data: ${stations.length} stations, ${areas.length} areas`);
