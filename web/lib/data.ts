// Reads the files the hourly pipeline publishes to the Hugging Face dataset `mynkey/aagahi-live` (D-016, D-019).
// Pages are rebuilt at most every 10 minutes (ISR); the pipeline publishes once an hour.
// For local development set AAGAHI_LOCAL_DATA to a folder that contains latest/*.json.

import { promises as fs } from "node:fs";
import path from "node:path";

import type { Category } from "./aqi";

export const DATA_BASE =
  process.env.AAGAHI_DATA_URL ?? "https://huggingface.co/datasets/mynkey/aagahi-live/resolve/main";
export const REVALIDATE_S = 600;

export type DayForecast = {
  date: string;
  aqi: number;
  category: Category;
  driver: "pm25" | "pm10";
  pm25: number | null;
  pm10: number | null;
};

export type Station = {
  id: string;
  name: string;
  agency: string;
  lat: number;
  lon: number;
  now: {
    pm25?: { value: number; time: string; mean_24h: number | null };
    pm10?: { value: number; time: string; mean_24h: number | null };
    aqi_24h?: { aqi: number; category: Category; driver: "pm25" | "pm10" };
  };
  days: DayForecast[];
  cams_correction?: Partial<Record<"pm25" | "pm10", { factor: number; source: "station" | "city" | "none" }>>;
};

export type StationsFile = { issued_at: string; headline_model: string; label: string; stations: Station[] };

export type ForecastFile = {
  station: { id: string; name: string; agency: string; lat: number; lon: number };
  issued_at: string;
  headline_model: string;
  label: string;
  hours: { time?: string[] } & Record<string, (number | null)[] | string[] | undefined>;
  observed: Partial<Record<"pm25" | "pm10", { time: string[]; value: (number | null)[] }>>;
  days: DayForecast[];
};

export type StatusFile = {
  state: "ok" | "degraded" | "failed";
  issued_at: string;
  generated_at: string;
  headline_model: string;
  label: string;
  aqi_note: string;
  observations: {
    latest_time_utc: string | null;
    age_minutes: number | null;
    stations_reporting: number;
    stations_configured: number;
  };
  sources: Record<string, unknown>;
};

async function getJSON<T>(rel: string): Promise<T | null> {
  const local = process.env.AAGAHI_LOCAL_DATA;
  try {
    if (local) {
      return JSON.parse(await fs.readFile(path.join(local, rel), "utf8")) as T;
    }
    const res = await fetch(`${DATA_BASE}/${rel}`, { next: { revalidate: REVALIDATE_S } });
    if (!res.ok) return null;
    return (await res.json()) as T;
  } catch {
    return null;
  }
}

export const getStatus = () => getJSON<StatusFile>("latest/status.json");
export const getStations = () => getJSON<StationsFile>("latest/stations.json");
export const getForecast = (id: string) =>
  /^[a-z0-9-]+$/.test(id) ? getJSON<ForecastFile>(`latest/forecast/${id}.json`) : Promise.resolve(null);

// ---- small display helpers (IST) ----
const IST = "Asia/Kolkata";

export function fmtTime(iso: string | null | undefined): string {
  if (!iso) return "–";
  return new Intl.DateTimeFormat("en-IN", { timeZone: IST, hour: "numeric", minute: "2-digit", hour12: true })
    .format(new Date(iso))
    .replace(" ", " ");
}

export function fmtDay(isoDate: string): string {
  return new Intl.DateTimeFormat("en-IN", { timeZone: IST, weekday: "short", day: "numeric", month: "short" }).format(
    new Date(`${isoDate}T12:00:00+05:30`),
  );
}

export function fmtDateTime(iso: string | null | undefined): string {
  if (!iso) return "–";
  return new Intl.DateTimeFormat("en-IN", {
    timeZone: IST,
    day: "numeric",
    month: "short",
    hour: "numeric",
    minute: "2-digit",
    hour12: true,
  }).format(new Date(iso));
}

export function istDate(iso: string): string {
  return new Intl.DateTimeFormat("en-CA", { timeZone: IST }).format(new Date(iso)); // YYYY-MM-DD
}

export function istHour(iso: string): number {
  return Number(new Intl.DateTimeFormat("en-GB", { timeZone: IST, hour: "2-digit", hour12: false }).format(new Date(iso)));
}

/** Station name without the agency suffix: "Anand Vihar, Delhi - DPCC" -> "Anand Vihar, Delhi". */
export function shortName(name: string): string {
  return name.replace(/\s*-\s*[A-Z]+\s*$/, "").trim();
}
