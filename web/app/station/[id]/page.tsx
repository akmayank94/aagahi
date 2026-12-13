import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";

import { Chart72 } from "@/components/Chart72";
import { CategoryChip, Orb } from "@/components/Orb";
import { ProfileAdvice } from "@/components/ProfileAdvice";
import { CAT_STYLE, categoryOfAqi } from "@/lib/aqi";
import { fmtDay, fmtTime, getForecast, getStations, istDate, shortName } from "@/lib/data";
import { bars72, bestWindow, headlineSeries, observedSeries, trendSentence } from "@/lib/forecast";

export const revalidate = 600;

// No pages at build time; each station page is rendered on its first visit and then cached for 10 minutes (ISR).
export async function generateStaticParams() {
  return [];
}

type Props = { params: Promise<{ id: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { id } = await params;
  const f = await getForecast(id);
  return { title: f ? shortName(f.station.name) : "Station" };
}

export default async function StationPage({ params }: Props) {
  const { id } = await params;
  const [f, all] = await Promise.all([getForecast(id), getStations()]);
  if (!f) notFound();
  const st = all?.stations.find((s) => s.id === id);
  const nowIso = f.issued_at;
  const today = istDate(nowIso);

  const nowAqi = st?.now.aqi_24h ?? null;
  const nowCat = nowAqi ? nowAqi.category : null;
  const lastObs = st?.now.pm25?.time ?? st?.now.pm10?.time ?? null;
  const fc = headlineSeries(f);
  const obs = observedSeries(f);
  const next = f.days.find((d) => d.date > today) ?? f.days[0];
  const best = bestWindow(fc, nowIso);
  const bars = bars72(fc, nowIso);
  const maxBar = Math.max(300, ...bars.map((b) => b.h));
  const adviceCat = next?.category ?? nowCat ?? categoryOfAqi(150);
  const factor = st?.cams_correction?.pm25;

  return (
    <div className="rise grid gap-4 md:grid-cols-[minmax(0,1fr)_minmax(0,1.15fr)] md:gap-6">
      <div className="flex flex-col gap-4">
        <div className="flex items-center justify-between gap-3">
          <h1 className="text-[22px] font-bold leading-tight">{shortName(f.station.name)}</h1>
          <span className="shrink-0 rounded-full bg-white px-3 py-1.5 text-xs font-medium text-muted">
            {f.station.agency} station
          </span>
        </div>

        <section className="flex items-center gap-4" aria-label="Air right now">
          <Orb aqi={nowAqi?.aqi ?? null} category={nowCat} />
          <div className="flex flex-col gap-1">
            <div className="text-[15px] text-muted">Right now the air is</div>
            <div className="text-[30px] font-bold leading-[1.05]">{nowCat ?? "No recent data"}</div>
            <div className="text-xs text-muted">
              24-hour average · latest reading {fmtTime(lastObs)} IST
              {nowAqi ? ` · mostly ${nowAqi.driver === "pm25" ? "PM2.5" : "PM10"}` : ""}
            </div>
          </div>
        </section>

        {next && (
          <section className="card flex flex-col gap-2 p-4" aria-labelledby="tomorrow-h">
            <div className="flex items-center justify-between">
              <h2 id="tomorrow-h" className="text-[13px] font-medium text-muted">
                {next.date === today ? "Today" : `Tomorrow · ${fmtDay(next.date)}`}
              </h2>
              <Link
                href="/about#forecast"
                className="rounded-full bg-tint px-2.5 py-1 text-[11px] font-medium text-action no-underline"
              >
                Baseline forecast
              </Link>
            </div>
            <p className="text-[21px] font-bold leading-snug">
              {trendSentence(nowCat ?? undefined, next.category)} Expected {next.category}.
            </p>
            <p className="text-[13px] text-muted">
              Forecast AQI about {next.aqi} (daily average, PM-based)
            </p>
            <div className="mt-1 flex h-[54px] items-end gap-[3px]" aria-hidden="true">
              {bars.map((b) => (
                <div
                  key={b.t}
                  title={`${fmtTime(b.t)}: ${b.v} µg/m³`}
                  className="flex-1 rounded"
                  style={{ height: `${Math.max(6, (b.h / maxBar) * 54)}px`, background: CAT_STYLE[b.cat].fill }}
                />
              ))}
            </div>
            <div className="flex justify-between text-[11px] text-muted">
              <span>Now</span>
              <span>+24 h</span>
              <span>+48 h</span>
              <span>+72 h</span>
            </div>
          </section>
        )}

        {best && (
          <section className="card flex items-center gap-3 px-4 py-3.5" aria-label="Best time to be outside">
            <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-[14px] bg-tint text-action">
              <svg aria-hidden="true" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <circle cx="12" cy="12" r="9" />
                <path d="M12 7v5l3 2" />
              </svg>
            </div>
            <div className="flex flex-col gap-0.5">
              <div className="text-[13px] text-muted">Cleanest time to be outside {best.day}</div>
              <div className="text-lg font-bold">{best.label}</div>
            </div>
          </section>
        )}

        <section className="flex flex-col gap-2" aria-labelledby="days-h">
          <h2 id="days-h" className="text-[13px] font-medium text-muted">
            Next days
          </h2>
          <ul className="flex flex-wrap gap-2">
            {f.days.map((d) => (
              <li key={d.date} className="card flex items-center gap-2 px-3 py-2 text-sm">
                <span className="font-medium">{d.date === today ? "Today" : fmtDay(d.date)}</span>
                <CategoryChip category={d.category} />
                <span className="text-muted">AQI ~{d.aqi}</span>
              </li>
            ))}
          </ul>
        </section>
      </div>

      <div className="flex flex-col gap-4">
        <ProfileAdvice category={adviceCat} when={next && next.date !== today ? "tomorrow" : "today"} />

        <section className="card flex flex-col gap-2 p-4" aria-labelledby="chart-h">
          <h2 id="chart-h" className="text-[13px] font-medium text-muted">
            PM2.5 hour by hour
          </h2>
          <Chart72 observed={obs} forecast={fc} nowIso={nowIso} />
        </section>

        <section className="card flex flex-col gap-1.5 p-4 text-[13px] leading-relaxed text-muted" aria-labelledby="why-h">
          <h2 id="why-h" className="font-medium text-ink">
            Where this forecast comes from
          </h2>
          <p>
            This is a baseline: the European CAMS air-quality model, adjusted to this station&apos;s readings over the
            last 7 days
            {factor ? ` (×${factor.factor.toFixed(2)} for PM2.5 here)` : ""}. Aagahi&apos;s own model, with the reasons
            behind each forecast (wind, crop fires, humidity), is in training.
          </p>
          <p>
            Forecast issued {fmtTime(f.issued_at)} IST. Station readings reach us about 3 hours late.{" "}
            <Link href="/about">How it works</Link>
          </p>
        </section>
      </div>
    </div>
  );
}
