// Reads the files the hourly pipeline publishes to the Hugging Face dataset `mynkey/aagahi-live` (D-016, D-019).
// D-033: the site is static, so the BROWSER fetches these small JSON files straight from Hugging Face on each
// visit. No server, no Vercel functions. For local development set NEXT_PUBLIC_AAGAHI_DATA_URL to a local folder
// served over HTTP that contains latest/*.json.

import type { Category } from "./aqi";

export const DATA_BASE =
  process.env.NEXT_PUBLIC_AAGAHI_DATA_URL ?? "https://huggingface.co/datasets/mynkey/aagahi-live/resolve/main";
/** The browser refreshes the data this often while a page stays open (the pipeline publishes hourly). */
export const REFRESH_MS = 10 * 60 * 1000;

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

export async function getJSON<T>(rel: string): Promise<T | null> {
  try {
    const res = await fetch(`${DATA_BASE}/${rel}`, { cache: "no-cache" });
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

const IST = "Asia/Kolkata";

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
