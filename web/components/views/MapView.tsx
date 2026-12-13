"use client";

import Link from "next/link";

import { MapClient } from "@/components/MapClient";
import { CAT_STYLE, CATEGORIES } from "@/lib/aqi";
import { shortName, type StationsFile } from "@/lib/data";
import { useLang } from "@/lib/i18n/context";
import { useLive } from "@/lib/useLive";

export function MapView() {
  const { t } = useLang();
  const data = useLive<StationsFile>("latest/stations.json");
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
        <h1 className="text-[22px] font-bold">{t.map.title}</h1>
        <p className="text-xs text-muted">{t.map.note}</p>
      </div>
      {data === null ? <p className="card p-6">{t.unavailable}</p> : <MapClient stations={stations} />}
      <ul className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted" aria-label="Legend">
        {CATEGORIES.map((c) => (
          <li key={c}>
            <span className="mr-1 inline-block h-2.5 w-2.5 rounded-full align-middle" style={{ background: CAT_STYLE[c].fill }} />
            {t.cat[c]}
          </li>
        ))}
      </ul>
      <noscript>
        <p className="text-sm">
          {t.map.noJs} <Link href="/">{t.map.asList}</Link>.
        </p>
      </noscript>
    </div>
  );
}
