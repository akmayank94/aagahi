"use client";

import Link from "next/link";
import { useEffect } from "react";

import { Chart72 } from "@/components/Chart72";
import { GroupAdvice } from "@/components/GroupAdvice";
import { CategoryChip, Orb } from "@/components/Orb";
import { CAT_STYLE, categoryOfAqi } from "@/lib/aqi";
import { type ForecastFile, istDate, shortName, type StationsFile } from "@/lib/data";
import { bars72, bestWindow, headlineSeries, observedSeries, trend } from "@/lib/forecast";
import { fmtDay, fmtTime, fmtWindow } from "@/lib/i18n/dict";
import { useLang } from "@/lib/i18n/context";
import { useLive } from "@/lib/useLive";

export function StationView({ id, name }: { id: string; name: string }) {
  const { lang, t } = useLang();
  const f = useLive<ForecastFile>(`latest/forecast/${id}.json`);
  const all = useLive<StationsFile>("latest/stations.json");
  useEffect(() => {
    document.title = `${shortName(name)} · Aagahi`;
  }, [name]);

  if (f === undefined) return <p className="card p-6 text-muted">{t.loading}</p>;
  if (f === null)
    return (
      <div className="card flex flex-col gap-2 p-6">
        <h1 className="text-xl font-bold">{shortName(name)}</h1>
        <p>{t.unavailable}</p>
        <Link href="/">{t.station.back}</Link>
      </div>
    );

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
  const bestLabel = best ? fmtWindow(best.start, lang) : null;
  const bars = bars72(fc, nowIso);
  const maxBar = Math.max(300, ...bars.map((b) => b.h));
  const adviceCat = next?.category ?? nowCat ?? categoryOfAqi(150);
  const factor = st?.cams_correction?.pm25;
  const tr = trend(nowCat ?? undefined, next?.category);
  const whenWord = next && next.date !== today ? t.station.dayWord.tomorrow : t.station.dayWord.today;

  return (
    <div className="rise grid gap-4 md:grid-cols-[minmax(0,1fr)_minmax(0,1.15fr)] md:gap-6">
      <div className="flex flex-col gap-4">
        <div className="flex items-center justify-between gap-3">
          <h1 className="text-[22px] font-bold leading-tight">{shortName(f.station.name)}</h1>
          <span className="shrink-0 rounded-full bg-white px-3 py-1.5 text-xs font-medium text-muted">
            {t.station.agencyStation(f.station.agency)}
          </span>
        </div>

        <section className="flex items-center gap-4" aria-label={t.station.rightNow}>
          <Orb aqi={nowAqi?.aqi ?? null} category={nowCat} caption="AQI" />
          <div className="flex flex-col gap-1">
            <div className="text-[15px] text-muted">{t.station.rightNow}</div>
            <div className="text-[30px] font-bold leading-[1.05]">{nowCat ? t.cat[nowCat] : t.station.noRecent}</div>
            <div className="text-xs text-muted">
              {t.station.nowLine(fmtTime(lastObs, lang), nowAqi ? t.station.mostly(nowAqi.driver === "pm25" ? "PM2.5" : "PM10") : "")}
            </div>
          </div>
        </section>

        {next && (
          <section className="card flex flex-col gap-2 p-4" aria-labelledby="tomorrow-h">
            <div className="flex items-center justify-between">
              <h2 id="tomorrow-h" className="text-[13px] font-medium text-muted">
                {next.date === today ? t.station.today : t.station.tomorrowDay(fmtDay(next.date, lang))}
              </h2>
              <Link href="/about/#forecast" className="rounded-full bg-tint px-2.5 py-1 text-[11px] font-medium text-action no-underline">
                {t.station.baselineChip}
              </Link>
            </div>
            <p className="text-[21px] font-bold leading-snug">
              {tr ? `${t.station.trend[tr]} ` : ""}
              {t.station.expected(t.cat[next.category])}
            </p>
            <p className="text-[13px] text-muted">{t.station.forecastAqi(next.aqi)}</p>
            <div className="mt-1 flex h-[54px] items-end gap-[3px]" aria-hidden="true">
              {bars.map((b) => (
                <div
                  key={b.t}
                  title={`${fmtTime(b.t, lang)}: ${b.v} µg/m³`}
                  className="flex-1 rounded"
                  style={{ height: `${Math.max(6, (b.h / maxBar) * 54)}px`, background: CAT_STYLE[b.cat].fill }}
                />
              ))}
            </div>
            <div className="flex justify-between text-[11px] text-muted">
              <span>{t.station.now}</span>
              <span>+24 h</span>
              <span>+48 h</span>
              <span>+72 h</span>
            </div>
          </section>
        )}

        {best && bestLabel && (
          <section className="card flex items-center gap-3 px-4 py-3.5" aria-label={t.station.cleanest(t.station.dayWord[best.day])}>
            <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-[14px] bg-tint text-action">
              <svg aria-hidden="true" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <circle cx="12" cy="12" r="9" />
                <path d="M12 7v5l3 2" />
              </svg>
            </div>
            <div className="flex flex-col gap-0.5">
              <div className="text-[13px] text-muted">{t.station.cleanest(t.station.dayWord[best.day])}</div>
              <div className="text-lg font-bold">{bestLabel}</div>
            </div>
          </section>
        )}

        <section className="flex flex-col gap-2" aria-labelledby="days-h">
          <h2 id="days-h" className="text-[13px] font-medium text-muted">
            {t.station.nextDays}
          </h2>
          <ul className="flex flex-wrap gap-2">
            {f.days.map((d) => (
              <li key={d.date} className="card flex items-center gap-2 px-3 py-2 text-sm">
                <span className="font-medium">{d.date === today ? t.station.today : fmtDay(d.date, lang)}</span>
                <CategoryChip category={d.category} />
                <span className="text-muted">{t.station.aqiAbout(d.aqi)}</span>
              </li>
            ))}
          </ul>
        </section>
      </div>

      <div className="flex flex-col gap-4">
        <GroupAdvice category={adviceCat} when={whenWord} best={bestLabel} />
        <section className="card flex flex-col gap-2 p-4" aria-labelledby="chart-h">
          <h2 id="chart-h" className="text-[13px] font-medium text-muted">
            {t.station.chart}
          </h2>
          <Chart72 observed={obs} forecast={fc} nowIso={nowIso} />
        </section>
        <section className="card flex flex-col gap-1.5 p-4 text-[13px] leading-relaxed text-muted" aria-labelledby="why-h">
          <h2 id="why-h" className="font-medium text-ink">
            {t.station.whereFrom}
          </h2>
          <p>{t.station.whereBody(factor ? t.station.factor(factor.factor.toFixed(2)) : "")}</p>
          <p>
            {t.station.issued(fmtTime(f.issued_at, lang))} <Link href="/about/">{t.nav.how}</Link>
          </p>
        </section>
      </div>
    </div>
  );
}
