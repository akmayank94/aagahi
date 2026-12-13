import { type Category, categoryOfPm25, rank } from "./aqi";
import { type ForecastFile, istDate, istHour } from "./data";

export type Point = { t: string; v: number | null };

/** The headline PM2.5 forecast series (D-032: cams_ratio), hourly, from the station file. */
export function headlineSeries(f: ForecastFile, pollutant: "pm25" | "pm10" = "pm25"): Point[] {
  const times = (f.hours.time ?? []) as string[];
  const vals = (f.hours[`${f.headline_model}_${pollutant}`] ?? []) as (number | null)[];
  return times.map((t, i) => ({ t, v: vals[i] ?? null }));
}

export function observedSeries(f: ForecastFile, pollutant: "pm25" | "pm10" = "pm25"): Point[] {
  const o = f.observed[pollutant];
  return o ? o.time.map((t, i) => ({ t, v: o.value[i] ?? null })) : [];
}

/** "Probably worse." / "Probably better." / "About the same." comparing tomorrow's category with now. */
export function trendSentence(now: Category | undefined, next: Category | undefined): string {
  if (!now || !next) return "";
  const d = rank(next) - rank(now);
  if (d > 0) return "Probably worse.";
  if (d < 0) return "Probably better.";
  return "About the same.";
}

/**
 * Cleanest 2-hour window between 6 am and 9 pm IST in the next 36 hours of the forecast.
 * Returns e.g. { label: "3 pm – 5 pm", day: "today", pm25: 142 }.
 */
export function bestWindow(series: Point[], nowIso: string): { label: string; day: string; pm25: number } | null {
  const now = new Date(nowIso).getTime();
  const pts = series.filter((p) => {
    const ms = new Date(p.t).getTime() - now;
    const h = istHour(p.t);
    return p.v !== null && ms >= 0 && ms <= 36 * 3600e3 && h >= 6 && h <= 20;
  });
  let best: { i: number; mean: number } | null = null;
  for (let i = 0; i + 1 < pts.length; i++) {
    const a = pts[i];
    const b = pts[i + 1];
    if (new Date(b.t).getTime() - new Date(a.t).getTime() !== 3600e3) continue;
    const mean = ((a.v as number) + (b.v as number)) / 2;
    if (!best || mean < best.mean) best = { i, mean };
  }
  if (!best) return null;
  const start = pts[best.i].t;
  const fmt = (iso: string) =>
    new Intl.DateTimeFormat("en-IN", { timeZone: "Asia/Kolkata", hour: "numeric", hour12: true })
      .format(new Date(iso))
      .replace(" ", " ");
  const end = new Date(new Date(start).getTime() + 2 * 3600e3).toISOString();
  const day = istDate(start) === istDate(nowIso) ? "today" : "tomorrow";
  return { label: `${fmt(start)} – ${fmt(end)}`, day, pm25: Math.round(best.mean) };
}

/** 24 bars for the next 72 hours (one per 3 h), height and colour from forecast PM2.5. */
export function bars72(series: Point[], nowIso: string): { h: number; cat: Category; t: string; v: number }[] {
  const now = new Date(nowIso).getTime();
  const fut = series.filter((p) => p.v !== null && new Date(p.t).getTime() > now);
  const out: { h: number; cat: Category; t: string; v: number }[] = [];
  for (let i = 0; i < fut.length && out.length < 24; i += 3) {
    const chunk = fut.slice(i, i + 3).map((p) => p.v as number);
    const v = chunk.reduce((s, x) => s + x, 0) / chunk.length;
    out.push({ h: v, cat: categoryOfPm25(v), t: fut[i].t, v: Math.round(v) });
  }
  return out;
}
