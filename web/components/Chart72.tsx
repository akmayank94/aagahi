"use client";

import { CAT_STYLE, CATEGORIES, PM25_BANDS } from "@/lib/aqi";
import { istHour } from "@/lib/data";
import type { Point } from "@/lib/forecast";
import { useLang } from "@/lib/i18n/context";

const PAD = { l: 40, r: 14, t: 16, b: 30 };

/**
 * Last 48 h observed + next 72 h forecast of hourly PM2.5 (µg/m³), on PM2.5 category bands.
 * The dashed line marks 250 µg/m³, where the 24-hour average turns Severe (borrowed from direction A).
 */
export function Chart72(props: { observed: Point[]; forecast: Point[]; nowIso: string }) {
  const { lang, t } = useLang();
  // Two drawings of the same data: SVG text scales with the picture, so phones get a narrower canvas
  // (readable labels) and wider screens a wider one.
  return (
    <figure className="m-0">
      <div className="md:hidden">
        <ChartSvg {...props} W={400} H={260} fs={12} lang={lang} nowLabel={t.chart.now} label={t.chart.label} />
      </div>
      <div className="hidden md:block">
        <ChartSvg {...props} W={720} H={280} fs={14} lang={lang} nowLabel={t.chart.now} label={t.chart.label} />
      </div>
      <figcaption className="mt-1 flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted">
        <span>
          <span className="mr-1 inline-block h-0.5 w-4 bg-ink align-middle" /> {t.chart.measured} (48 h)
        </span>
        <span>
          <span className="mr-1 inline-block h-0.5 w-4 bg-action align-middle" /> {t.chart.forecast} (72 h)
        </span>
        <span>PM2.5 · µg/m³</span>
      </figcaption>
    </figure>
  );
}

function ChartSvg({ observed, forecast, nowIso, W, H, fs, lang, nowLabel, label }: {
  observed: Point[];
  forecast: Point[];
  nowIso: string;
  W: number;
  H: number;
  fs: number;
  lang: "en" | "hi";
  nowLabel: string;
  label: string;
}) {
  const now = new Date(nowIso).getTime();
  const t0 = now - 48 * 3600e3;
  const t1 = now + 72 * 3600e3;
  const obs = observed.filter((p) => p.v !== null && +new Date(p.t) >= t0 && +new Date(p.t) <= now);
  const fc = forecast.filter((p) => p.v !== null && +new Date(p.t) > now && +new Date(p.t) <= t1);
  const vmax = Math.max(300, ...obs.map((p) => p.v as number), ...fc.map((p) => p.v as number)) * 1.08;

  const x = (iso: string) => PAD.l + ((+new Date(iso) - t0) / (t1 - t0)) * (W - PAD.l - PAD.r);
  const y = (v: number) => PAD.t + (1 - v / vmax) * (H - PAD.t - PAD.b);
  const path = (pts: Point[]) => {
    let d = "";
    let prev: number | null = null;
    for (const p of pts) {
      const t = +new Date(p.t);
      const gap = prev !== null && t - prev > 3 * 3600e3; // break the line over gaps longer than 3 h
      d += `${d === "" || gap ? "M" : "L"}${x(p.t).toFixed(1)} ${y(p.v as number).toFixed(1)}`;
      prev = t;
    }
    return d;
  };

  const edges = [0, ...PM25_BANDS, vmax];
  const midnights: string[] = [];
  for (let t = t0; t <= t1; t += 3600e3) {
    const iso = new Date(t).toISOString();
    if (istHour(iso) === 0 && new Date(t).getUTCMinutes() === 30) midnights.push(iso);
  }
  const last = fc.at(-1);
  const peak = fc.reduce<Point | null>((m, p) => (m === null || (p.v as number) > (m.v as number) ? p : m), null);
  const summary = `Hourly PM2.5: last observed ${obs.at(-1)?.v ?? "n/a"} µg/m³; forecast peak ${
    peak ? Math.round(peak.v as number) : "n/a"
  } µg/m³; ${last ? Math.round(last.v as number) : "n/a"} µg/m³ at 72 hours.`;

  return (
      <svg viewBox={`0 0 ${W} ${H}`} className="h-auto w-full" role="img" aria-label={`${label}. ${summary}`}>
        {edges.slice(0, -1).map((lo, i) => {
          const hi = Math.min(edges[i + 1], vmax);
          if (lo >= vmax) return null;
          return (
            <rect
              key={lo}
              x={PAD.l}
              width={W - PAD.l - PAD.r}
              y={y(hi)}
              height={y(lo) - y(hi)}
              fill={CAT_STYLE[CATEGORIES[i]].fill}
              opacity={0.09}
            />
          );
        })}
        {[0, 100, 200, 300, 400, 500, 600, 800, 1000]
          .filter((v) => v < vmax)
          .map((v) => (
            <g key={v}>
              <line x1={PAD.l} x2={W - PAD.r} y1={y(v)} y2={y(v)} stroke="#15202B" strokeOpacity={0.07} />
              <text x={PAD.l - 6} y={y(v) + 4} textAnchor="end" fontSize={fs} fill="#4A5866">
                {v}
              </text>
            </g>
          ))}
        <line x1={PAD.l} x2={W - PAD.r} y1={y(250)} y2={y(250)} stroke="#7E1F4E" strokeDasharray="5 4" strokeWidth={1.2} />
        <text x={W - PAD.r - 4} y={y(250) - 5} textAnchor="end" fontSize={fs} fill="#7E1F4E">
          {lang === "hi" ? "गंभीर स्तर (250)" : "Severe level (250)"}
        </text>
        {midnights.map((m) => (
          <g key={m}>
            <line x1={x(m)} x2={x(m)} y1={PAD.t} y2={H - PAD.b} stroke="#15202B" strokeOpacity={0.08} />
            <text x={x(m) + 4} y={H - 10} fontSize={fs} fill="#4A5866">
              {new Intl.DateTimeFormat(lang === "hi" ? "hi-IN" : "en-IN", { timeZone: "Asia/Kolkata", weekday: "short", day: "numeric" }).format(
                new Date(+new Date(m) + 12 * 3600e3),
              )}
            </text>
          </g>
        ))}
        <line x1={x(nowIso)} x2={x(nowIso)} y1={PAD.t} y2={H - PAD.b} stroke="#15202B" strokeWidth={1.5} />
        <text x={x(nowIso) + 4} y={PAD.t + 11} fontSize={fs} fontWeight={700} fill="#15202B">
          {nowLabel}
        </text>
        <path d={path(obs)} fill="none" stroke="#15202B" strokeWidth={2} strokeLinejoin="round" />
        <path d={path(fc)} fill="none" stroke="#1F5FAD" strokeWidth={2.5} strokeLinejoin="round" />
      </svg>
  );
}
