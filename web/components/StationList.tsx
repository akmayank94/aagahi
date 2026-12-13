"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useMemo, useState } from "react";

import { CAT_STYLE, type Category } from "@/lib/aqi";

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

function km(a: { lat: number; lon: number }, b: { lat: number; lon: number }) {
  const r = Math.PI / 180;
  const x = (b.lon - a.lon) * r * Math.cos(((a.lat + b.lat) / 2) * r);
  const y = (b.lat - a.lat) * r;
  return 6371 * Math.hypot(x, y);
}

export function StationList({ stations }: { stations: StationCard[] }) {
  const [q, setQ] = useState("");
  const [sort, setSort] = useState<"worst" | "az">("worst");
  const [locMsg, setLocMsg] = useState<string | null>(null);
  const router = useRouter();

  const shown = useMemo(() => {
    const t = q.trim().toLowerCase();
    const list = stations.filter((s) => !t || `${s.name} ${s.area}`.toLowerCase().includes(t));
    return list.sort((a, b) => (sort === "az" ? a.name.localeCompare(b.name) : (b.aqi ?? -1) - (a.aqi ?? -1)));
  }, [stations, q, sort]);

  function nearMe() {
    if (!navigator.geolocation) return setLocMsg("Location is not available in this browser.");
    setLocMsg("Finding the nearest station…");
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const me = { lat: pos.coords.latitude, lon: pos.coords.longitude };
        const best = [...stations].sort((a, b) => km(me, a) - km(me, b))[0];
        if (km(me, best) > 60) return setLocMsg("You seem to be outside Delhi-NCR. Pick a station below.");
        router.push(`/station/${best.id}`);
      },
      () => setLocMsg("Location permission was not given. Pick a station below."),
      { timeout: 10000, maximumAge: 600000 },
    );
  }

  return (
    <section aria-labelledby="list-h" className="flex flex-col gap-3">
      <div className="flex flex-wrap items-center gap-2">
        <h2 id="list-h" className="mr-auto text-lg font-bold">
          All {stations.length} stations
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
          Station near me
        </button>
      </div>
      {locMsg && (
        <p role="status" className="text-sm text-muted">
          {locMsg}
        </p>
      )}
      <div className="flex flex-wrap gap-2">
        <label className="flex min-h-[44px] flex-1 items-center gap-2 rounded-full bg-white px-4">
          <span className="sr-only">Search stations</span>
          <svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#4A5866" strokeWidth="2">
            <circle cx="11" cy="11" r="7" />
            <path d="m20 20-3.5-3.5" />
          </svg>
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Search: ITO, Noida, Dwarka…"
            className="w-full bg-transparent text-[15px] outline-none placeholder:text-[#7A8794]"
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
              {s === "worst" ? "Worst first" : "A–Z"}
            </button>
          ))}
        </div>
      </div>
      <ul className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
        {shown.map((s) => {
          const c = s.category ? CAT_STYLE[s.category] : null;
          return (
            <li key={s.id}>
              <Link
                href={`/station/${s.id}`}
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
                    {s.category ?? "No recent data"}
                    {s.tomorrow ? ` · tomorrow ${s.tomorrow}` : ""}
                  </span>
                </span>
              </Link>
            </li>
          );
        })}
      </ul>
      {shown.length === 0 && <p className="text-sm text-muted">No station matches “{q}”.</p>}
    </section>
  );
}
