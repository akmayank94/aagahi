"use client";

import "maplibre-gl/dist/maplibre-gl.css";

import * as maplibregl from "maplibre-gl";
import { useEffect, useRef } from "react";

import { CAT_STYLE, CATEGORIES, type Category } from "@/lib/aqi";
import { useLang } from "@/lib/i18n/context";

export type MapStation = { id: string; name: string; lat: number; lon: number; aqi: number | null; category: string | null };

const STYLE = "https://tiles.openfreemap.org/styles/positron"; // free, no key (D-023)

export function StationMap({ stations }: { stations: MapStation[] }) {
  const { t } = useLang();
  const tRef = useRef(t);
  tRef.current = t;
  const el = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!el.current) return;
    const map = new maplibregl.Map({
      container: el.current,
      style: STYLE,
      center: [77.18, 28.6],
      zoom: 9.3,
      attributionControl: { compact: true },
      cooperativeGestures: true,
    });
    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");

    const fc = {
      type: "FeatureCollection" as const,
      features: stations.map((s) => ({
        type: "Feature" as const,
        geometry: { type: "Point" as const, coordinates: [s.lon, s.lat] },
        properties: { id: s.id, name: s.name, aqi: s.aqi ?? -1, label: s.aqi === null ? "–" : String(s.aqi), category: s.category ?? "none" },
      })),
    };
    // ["match", input, label1, out1, label2, out2, ..., fallback], built from the category colours
    const match = (key: "fill" | "text", fallback: string) =>
      [
        "match",
        ["get", "category"],
        ...CATEGORIES.flatMap((c) => [c, CAT_STYLE[c][key]]),
        fallback,
      ] as unknown as maplibregl.ExpressionSpecification;
    const color = match("fill", "#9AA6B1");
    const textColor = match("text", "#15202B");

    map.on("load", () => {
      map.addSource("stations", { type: "geojson", data: fc });
      map.addLayer({
        id: "orbs",
        type: "circle",
        source: "stations",
        paint: {
          "circle-radius": ["interpolate", ["linear"], ["zoom"], 8, 9, 12, 18],
          "circle-color": color,
          "circle-stroke-color": "#FFFFFF",
          "circle-stroke-width": 2,
        },
      });
      map.addLayer({
        id: "orb-labels",
        type: "symbol",
        source: "stations",
        layout: {
          "text-field": ["get", "label"],
          "text-font": ["Noto Sans Bold"],
          "text-size": ["interpolate", ["linear"], ["zoom"], 8, 9, 12, 13],
          "text-allow-overlap": true,
        },
        paint: { "text-color": textColor },
      });
      map.on("mouseenter", "orbs", () => (map.getCanvas().style.cursor = "pointer"));
      map.on("mouseleave", "orbs", () => (map.getCanvas().style.cursor = ""));
      map.on("click", "orbs", (e: maplibregl.MapLayerMouseEvent) => {
        const f = e.features?.[0];
        if (!f) return;
        const p = f.properties as { id: string; name: string; label: string; category: string };
        const box = document.createElement("div");
        box.style.font = "14px 'DM Sans', sans-serif";
        const title = document.createElement("div");
        title.style.fontWeight = "700";
        title.textContent = p.name;
        const line = document.createElement("div");
        line.textContent = p.category === "none" ? tRef.current.station.noRecent : `AQI ${p.label} · ${tRef.current.cat[p.category as Category] ?? p.category}`;
        const link = document.createElement("a");
        link.href = `${process.env.NEXT_PUBLIC_BASE_PATH ?? ""}/station/${p.id}/`;
        link.textContent = tRef.current.map.open;
        link.style.display = "inline-block";
        link.style.marginTop = "6px";
        box.append(title, line, link);
        new maplibregl.Popup({ closeButton: true, offset: 12 })
          .setLngLat((f.geometry as GeoJSON.Point).coordinates as [number, number])
          .setDOMContent(box)
          .addTo(map);
      });
    });
    return () => map.remove();
  }, [stations]);

  return <div ref={el} className="h-[70dvh] min-h-[420px] w-full overflow-hidden rounded-[24px]" />;
}
