"use client";

import dynamic from "next/dynamic";

import type { MapStation } from "./StationMap";

// MapLibre needs the browser (WebGL), so it is loaded only on the client.
const StationMap = dynamic(() => import("./StationMap").then((m) => m.StationMap), {
  ssr: false,
  loading: () => <div className="h-[70dvh] min-h-[420px] w-full animate-pulse rounded-[24px] bg-white" />,
});

export function MapClient({ stations }: { stations: MapStation[] }) {
  return <StationMap stations={stations} />;
}
