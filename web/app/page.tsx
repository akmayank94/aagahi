import Link from "next/link";

import { Orb } from "@/components/Orb";
import { type StationCard, StationList } from "@/components/StationList";
import { CAT_STYLE, CATEGORIES, type Category, categoryOfAqi } from "@/lib/aqi";
import { fmtDay, fmtTime, getStations, istDate, shortName } from "@/lib/data";

export const revalidate = 600;

function mode(cats: Category[]): Category | null {
  if (!cats.length) return null;
  const n = new Map<Category, number>();
  cats.forEach((c) => n.set(c, (n.get(c) ?? 0) + 1));
  return [...n.entries()].sort((a, b) => b[1] - a[1] || CATEGORIES.indexOf(b[0]) - CATEGORIES.indexOf(a[0]))[0][0];
}

function Distribution({ cats, label }: { cats: Category[]; label: string }) {
  const counts = CATEGORIES.map((c) => ({ c, n: cats.filter((x) => x === c).length })).filter((x) => x.n > 0);
  return (
    <div className="flex flex-col gap-1.5">
      <div className="text-xs font-medium text-muted">{label}</div>
      <div className="flex h-3 overflow-hidden rounded-full" aria-hidden="true">
        {counts.map(({ c, n }) => (
          <div key={c} style={{ flex: n, background: CAT_STYLE[c].fill }} />
        ))}
      </div>
      <ul className="flex flex-wrap gap-x-3 gap-y-0.5 text-xs text-muted">
        {counts.map(({ c, n }) => (
          <li key={c}>
            <span className="mr-1 inline-block h-2 w-2 rounded-full align-middle" style={{ background: CAT_STYLE[c].fill }} />
            {c} {n}
          </li>
        ))}
      </ul>
    </div>
  );
}

export default async function Home() {
  const data = await getStations();
  if (!data) {
    return <p className="card p-6">Live data is not available right now. Please try again in a few minutes.</p>;
  }
  const today = istDate(data.issued_at);
  const tomorrowDate = data.stations.flatMap((s) => s.days.map((d) => d.date)).find((d) => d > today);

  const cards: StationCard[] = data.stations.map((s) => {
    const parts = shortName(s.name).split(",");
    return {
      id: s.id,
      name: parts[0].trim(),
      area: parts.slice(1).join(",").trim(),
      agency: s.agency,
      lat: s.lat,
      lon: s.lon,
      aqi: s.now.aqi_24h?.aqi ?? null,
      category: s.now.aqi_24h?.category ?? null,
      tomorrow: s.days.find((d) => d.date === tomorrowDate)?.category ?? null,
    };
  });
  const nowCats = cards.flatMap((c) => (c.category ? [c.category] : []));
  const tomCats = cards.flatMap((c) => (c.tomorrow ? [c.tomorrow] : []));
  const aqis = cards.flatMap((c) => (c.aqi !== null ? [c.aqi] : [])).sort((a, b) => a - b);
  const median = aqis.length ? aqis[Math.floor(aqis.length / 2)] : null;
  const nowMode = mode(nowCats);
  const tomMode = mode(tomCats);
  const worst = [...cards].filter((c) => c.aqi !== null).sort((a, b) => (b.aqi as number) - (a.aqi as number))[0];
  const latest = data.stations
    .map((s) => s.now.pm25?.time)
    .filter(Boolean)
    .sort()
    .at(-1);

  return (
    <div className="rise flex flex-col gap-6">
      <section className="card grid gap-5 p-5 sm:grid-cols-[auto_1fr] sm:items-center sm:p-6" aria-labelledby="city-h">
        <Orb aqi={median} category={median !== null ? categoryOfAqi(median) : null} size={136} caption="Delhi-NCR" />
        <div className="flex flex-col gap-3">
          <div>
            <h1 id="city-h" className="text-[15px] text-muted">
              Delhi-NCR right now
            </h1>
            <p className="text-[26px] font-bold leading-tight sm:text-[30px]">
              Most stations: {nowMode ?? "no data"}.
              {tomMode && tomorrowDate ? ` Tomorrow: mostly ${tomMode}.` : ""}
            </p>
            <p className="mt-1 text-[13px] text-muted">
              Median station AQI {median ?? "–"} (24-hour average, PM-based)
              {worst ? ` · worst: ${worst.name} ${worst.aqi}` : ""} · latest reading {fmtTime(latest)} IST
            </p>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <Distribution cats={nowCats} label="Now, by station" />
            {tomorrowDate && <Distribution cats={tomCats} label={`Tomorrow (${fmtDay(tomorrowDate)}), forecast`} />}
          </div>
          <p className="text-xs text-muted">
            Forecasts are a <Link href="/about#forecast">baseline</Link> for now: the CAMS model adjusted to each
            station&apos;s recent readings. <Link href="/map">See the map</Link>
          </p>
        </div>
      </section>

      <StationList stations={cards} />
    </div>
  );
}
