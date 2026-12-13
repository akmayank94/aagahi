"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useMemo, useState } from "react";

import { CAT_STYLE, type Category } from "@/lib/aqi";
import { useLang } from "@/lib/i18n/context";
import { type Area, findAreas, nearestStation } from "@/lib/places";

export type StationCard = {
  id: string;
  name: string;
  area: string;
  agency: string;
  lat: number;
  lon: number;
  aqi: number | null;
  category: Category | null;
  tomorrow: Category | null;
};

const FAR_KM = 5;

export function StationList({ stations }: { stations: StationCard[] }) {
  const { lang, t } = useLang();
  const [q, setQ] = useState("");
  const [sort, setSort] = useState<"worst" | "az">("worst");
  const [locMsg, setLocMsg] = useState<string | null>(null);
  const router = useRouter();

  const areaHits = useMemo(() => findAreas(q).slice(0, 3), [q]);
  const shown = useMemo(() => {
    const s = q.trim().toLowerCase();
    const list = stations.filter((x) => !s || `${x.name} ${x.area}`.toLowerCase().includes(s));
    return list.sort((a, b) => (sort === "az" ? a.name.localeCompare(b.name) : (b.aqi ?? -1) - (a.aqi ?? -1)));
  }, [stations, q, sort]);

  function nearMe() {
    if (!navigator.geolocation) return setLocMsg(t.search.locFailed);
    setLocMsg(t.search.locating);
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const near = nearestStation({ lat: pos.coords.latitude, lon: pos.coords.longitude }, stations);
        if (!near || near.km > 60) return setLocMsg(t.search.locFailed);
        router.push(`/station/${near.station.id}/`);
      },
      () => setLocMsg(t.search.locFailed),
      { timeout: 10000, maximumAge: 600000 },
    );
  }

  const areaRow = (a: Area) => {
    const near = nearestStation(a, stations);
    if (!near) return null;
    const c = near.station.category ? CAT_STYLE[near.station.category] : null;
    return (
      <li key={a.en}>
        <Link
          href={`/station/${near.station.id}/`}
          className="card flex items-center gap-3 border-2 border-action/30 p-3 text-ink no-underline hover:text-ink hover:shadow-md"
        >
          <span
            className="flex h-12 w-12 shrink-0 items-center justify-center rounded-full text-[15px] font-bold"
            style={{ background: c?.fill ?? "#D5DDE3", color: c?.text ?? "#4A5866" }}
          >
            {near.station.aqi ?? "–"}
          </span>
          <span className="min-w-0 flex-1">
            <span className="block text-[15px] font-medium">
              {t.search.areaResult(lang === "hi" ? a.hi : a.en, near.station.name, near.km.toFixed(1))}
            </span>
            <span className="block text-xs text-muted">
              {near.station.category ? t.cat[near.station.category] : t.station.noRecent}
              {near.km > FAR_KM ? ` · ${t.search.farNote}` : ""}
            </span>
          </span>
        </Link>
      </li>
    );
  };

  return (
    <section aria-labelledby="list-h" className="flex flex-col gap-3">
      <div className="flex flex-wrap items-center gap-2">
        <h2 id="list-h" className="mr-auto text-lg font-bold">
          {t.search.stationsCount(stations.length)}
        </h2>
        <button
          type="button"
          onClick={nearMe}
          className="flex min-h-[44px] items-center gap-1.5 rounded-full bg-action px-4 text-sm font-medium text-white hover:bg-action-dark"
        >
          <svg aria-hidden="true" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M12 21s-7-6.2-7-11a7 7 0 0 1 14 0c0 4.8-7 11-7 11z" />
            <circle cx="12" cy="10" r="2.5" />
          </svg>
          {t.search.nearMe}
        </button>
      </div>
      {locMsg && (
        <p role="status" className="text-sm text-muted">
          {locMsg}
        </p>
      )}
      <div className="flex flex-wrap gap-2">
        <label className="flex min-h-[44px] flex-1 items-center gap-2 rounded-full bg-white px-4">
          <span className="sr-only">{t.search.label}</span>
          <svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#4A5866" strokeWidth="2">
            <circle cx="11" cy="11" r="7" />
            <path d="m20 20-3.5-3.5" />
          </svg>
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder={t.search.placeholder}
            className="w-full bg-transparent text-[15px] outline-none placeholder:text-[#6B7884]"
          />
        </label>
        <div className="flex rounded-full bg-white p-1" role="group" aria-label="Sort">
          {(["worst", "az"] as const).map((s) => (
            <button
              key={s}
              type="button"
              aria-pressed={sort === s}
              onClick={() => setSort(s)}
              className={`min-h-[36px] rounded-full px-3 text-[13px] font-medium ${sort === s ? "bg-ink text-white" : "text-ink"}`}
            >
              {s === "worst" ? t.search.sortWorst : t.search.sortName}
            </button>
          ))}
        </div>
      </div>
      {areaHits.length > 0 && <ul className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">{areaHits.map(areaRow)}</ul>}
      <ul className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
        {shown.map((s) => {
          const c = s.category ? CAT_STYLE[s.category] : null;
          return (
            <li key={s.id}>
              <Link
                href={`/station/${s.id}/`}
                className="card flex items-center gap-3 p-3 text-ink no-underline transition-shadow hover:text-ink hover:shadow-md"
              >
                <span
                  className="flex h-12 w-12 shrink-0 items-center justify-center rounded-full text-[15px] font-bold"
                  style={{ background: c?.fill ?? "#D5DDE3", color: c?.text ?? "#4A5866" }}
                >
                  {s.aqi ?? "–"}
                </span>
                <span className="min-w-0 flex-1">
                  <span className="block truncate text-[15px] font-medium">{s.name}</span>
                  <span className="block truncate text-xs text-muted">
                    {s.category ? t.cat[s.category] : t.station.noRecent}
                    {s.tomorrow ? ` · ${t.search.tomorrow} ${t.cat[s.tomorrow]}` : ""}
                  </span>
                </span>
              </Link>
            </li>
          );
        })}
      </ul>
      {shown.length === 0 && areaHits.length === 0 && <p className="text-sm text-muted">{t.search.noMatch}</p>}
    </section>
  );
}

