"use client";

import Link from "next/link";

import type { StatusFile } from "@/lib/data";
import { useLang } from "@/lib/i18n/context";
import { fmtDateTime } from "@/lib/i18n/dict";
import { useLive } from "@/lib/useLive";

// Numbers from docs/OUTPUTS.md §3.5–3.6 (validation winter 1 Nov 2024 – 28 Feb 2025, hourly PM2.5, MAE µg/m³).
const SCORES = [
  { h: 6, simple: 60.8, raw: 75.6, adj: 59.0 },
  { h: 12, simple: 60.8, raw: 75.7, adj: 60.1 },
  { h: 24, simple: 70.2, raw: 76.2, adj: 61.7 },
  { h: 48, simple: 75.9, raw: 77.5, adj: 65.5 },
  { h: 72, simple: 81.0, raw: 77.9, adj: 68.0 },
];

function Card({ id, title, children }: { id?: string; title: string; children: React.ReactNode }) {
  return (
    <section id={id} className="card flex scroll-mt-6 flex-col gap-2 p-5 text-[15px] leading-relaxed">
      <h2 className="text-lg font-bold">{title}</h2>
      {children}
    </section>
  );
}

export function AboutView() {
  const { lang, t } = useLang();
  const st = useLive<StatusFile>("latest/status.json");
  return (
    <div className="rise mx-auto flex max-w-3xl flex-col gap-4">
      <h1 className="text-[26px] font-bold">How Aagahi works</h1>
      {lang === "hi" && <p className="card p-4 text-[15px]" lang="hi">{t.about.englishOnly}</p>}
      <p className="text-[15px] text-muted">
        Aagahi (आगाही, “advance knowledge”) forecasts PM2.5 and PM10 for the next 72 hours at every official
        monitoring station in Delhi-NCR, and turns them into the Indian AQI, in plain English.
      </p>

      <Card title="Right now">
        <ul className="list-disc pl-5">
          <li>
            Last update: forecast issued {fmtDateTime(st?.issued_at, "en")};  newest station reading{" "}
            {fmtDateTime(st?.observations.latest_time_utc, "en")} ({st?.observations.stations_reporting ?? "–"} of{" "}
            {st?.observations.stations_configured ?? "–"} stations reporting).
          </li>
          <li>Everything is recomputed every hour. Station readings reach us about 3 hours after they are measured.</li>
        </ul>
      </Card>

      <Card id="forecast" title="Today's forecast is a baseline">
        <p>
          Aagahi&apos;s own machine-learning model is still in training. Until it beats the baselines in a fair test, the
          forecast you see is the best baseline we measured: the European <strong>CAMS</strong> air-quality model,
          adjusted to each station&apos;s readings over the last 7 days.
        </p>
        <p>
          Why adjust it? Raw CAMS under-predicts Delhi by about 40% in winter. Scaling it by how far off it has been at
          each station recently removes most of that bias. Tested on last winter, with only information available at
          forecast time, the error was:
        </p>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <caption className="pb-2 text-left text-xs text-muted">
              Average error of hourly PM2.5 forecasts (µg/m³), 1 Nov 2024 – 28 Feb 2025. Lower is better.
            </caption>
            <thead>
              <tr className="border-b border-[#dfe7ec] text-muted">
                <th className="py-1.5 pr-3 font-medium">Hours ahead</th>
                <th className="py-1.5 pr-3 font-medium">Best simple rule</th>
                <th className="py-1.5 pr-3 font-medium">CAMS raw</th>
                <th className="py-1.5 font-medium">CAMS adjusted (shown)</th>
              </tr>
            </thead>
            <tbody>
              {SCORES.map((r) => (
                <tr key={r.h} className="border-b border-[#eef2f5]">
                  <td className="py-1.5 pr-3">{r.h}</td>
                  <td className="py-1.5 pr-3">{r.simple}</td>
                  <td className="py-1.5 pr-3">{r.raw}</td>
                  <td className="py-1.5 font-bold">{r.adj}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="text-sm text-muted">
          “Best simple rule” is the better of “the latest reading stays the same” and “same hour as the previous day”,
          allowing for the 3-hour data delay. Winter PM2.5 in Delhi is often 150–300 µg/m³, so these errors are roughly a
          third of the level. Aagahi&apos;s model has to beat the adjusted CAMS by at least 10% at 24 hours, on a winter
          it has never seen, before it replaces it.
        </p>
      </Card>

      <Card title="What the numbers mean">
        <ul className="list-disc pl-5">
          <li>
            <strong>AQI</strong> is the Indian National AQI computed from PM2.5 and PM10 only (“PM-based”). CPCB&apos;s
            official AQI uses at least three pollutants, so official numbers can differ.
          </li>
          <li>
            <strong>“AQI now”</strong> is the 24-hour average, as in the official method, and needs at least 16 hours of
            readings. Daily forecast AQI uses the average of each forecast day (IST).
          </li>
          <li>
            Charts show <strong>hourly PM2.5</strong>. The colour bands use the CPCB PM2.5 breakpoints as a guide; one
            hour is not an official AQI.
          </li>
        </ul>
      </Card>

      <Card title="Known limits">
        <ul className="list-disc pl-5">
          <li>Station data can be missing or delayed. When it is, a yellow banner says so at the top of every page.</li>
          <li>Some instruments are affected by humidity or siting; we remove impossible and stuck values but cannot fix everything.</li>
          <li>Satellites miss many evening crop fires, so fire effects are hard to measure.</li>
          <li>Aagahi is not an official forecast and does not give medical advice.</li>
        </ul>
      </Card>

      <Card title="Data and credits">
        <ul className="list-disc pl-5">
          <li>Station measurements: CPCB, DPCC, IMD, IITM, UPPCB and HSPCB, live via OpenAQ; history from the CPCB data repository.</li>
          <li>CAMS forecasts: Copernicus Atmosphere Monitoring Service, live via Open-Meteo (CC BY 4.0), history from the Copernicus Atmosphere Data Store.</li>
          <li>Weather: Open-Meteo (GFS model). Map: OpenFreeMap, © OpenStreetMap contributors.</li>
          <li>
            Open source: <a href="https://github.com/akmayank94/aagahi">github.com/akmayank94/aagahi</a> · every number on
            this page is recorded in the project&apos;s OUTPUTS log.
          </li>
        </ul>
      </Card>
      <p className="text-sm">
        <Link href="/">{t.station.back}</Link>
      </p>
    </div>
  );
}
