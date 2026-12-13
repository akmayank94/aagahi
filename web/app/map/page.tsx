import type { Metadata } from "next";
import Link from "next/link";

import { MapClient } from "@/components/MapClient";
import { CAT_STYLE, CATEGORIES } from "@/lib/aqi";
import { getStations, shortName } from "@/lib/data";

export const revalidate = 600;
export const metadata: Metadata = { title: "Map" };

export default async function MapPage() {
  const data = await getStations();
  const stations =
    data?.stations.map((s) => ({
      id: s.id,
      name: shortName(s.name),
      lat: s.lat,
      lon: s.lon,
      aqi: s.now.aqi_24h?.aqi ?? null,
      category: s.now.aqi_24h?.category ?? null,
    })) ?? [];
  return (
    <div className="rise flex flex-col gap-3">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h1 className="text-[22px] font-bold">Air quality now, by station</h1>
        <p className="text-xs text-muted">24-hour average, PM-based Indian AQI · tap a circle for its forecast</p>
      </div>
      <MapClient stations={stations} />
      <ul className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted" aria-label="Legend">
        {CATEGORIES.map((c) => (
          <li key={c}>
            <span className="mr-1 inline-block h-2.5 w-2.5 rounded-full align-middle" style={{ background: CAT_STYLE[c].fill }} />
            {c}
          </li>
        ))}
      </ul>
      <noscript>
        <p className="text-sm">
          The map needs JavaScript. <Link href="/">See all stations as a list</Link>.
        </p>
      </noscript>
    </div>
  );
}
