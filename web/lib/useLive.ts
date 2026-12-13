"use client";

// Loads a live JSON file in the browser and refreshes it every 10 minutes and when the tab comes back
// into view (D-033). `data` is undefined while loading and null if loading failed.
import { useEffect, useState } from "react";

import { getJSON, REFRESH_MS } from "./data";

export function useLive<T>(rel: string | null): T | null | undefined {
  const [data, setData] = useState<T | null | undefined>(undefined);
  useEffect(() => {
    if (!rel) return;
    let alive = true;
    const load = () => getJSON<T>(rel).then((d) => alive && setData((old) => (d === null && old ? old : d)));
    load();
    const timer = setInterval(load, REFRESH_MS);
    const onVisible = () => document.visibilityState === "visible" && load();
    document.addEventListener("visibilitychange", onVisible);
    return () => {
      alive = false;
      clearInterval(timer);
      document.removeEventListener("visibilitychange", onVisible);
    };
  }, [rel]);
  return data;
}
