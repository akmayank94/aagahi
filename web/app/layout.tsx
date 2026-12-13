import "./globals.css";

import type { Metadata, Viewport } from "next";
import Link from "next/link";

import { StatusBanner } from "@/components/StatusBanner";

export const metadata: Metadata = {
  title: { default: "Aagahi · Delhi-NCR air quality forecast", template: "%s · Aagahi" },
  description:
    "72-hour air-quality forecasts for every official monitoring station in Delhi-NCR, in plain English, with honest accuracy.",
};

export const viewport: Viewport = { themeColor: "#EDF2F5", width: "device-width", initialScale: 1 };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-dvh font-sans antialiased">
        <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-3 focus:top-3 focus:z-50">
          Skip to content
        </a>
        <StatusBanner />
        <header className="mx-auto flex max-w-5xl items-center justify-between gap-2 px-4 pt-4 sm:px-6">
          <Link href="/" className="whitespace-nowrap text-[19px] font-bold text-ink no-underline hover:text-ink">
            Aagahi <span className="hidden font-medium text-muted sm:inline">· आगाही</span>
          </Link>
          <nav aria-label="Main" className="flex gap-0.5 whitespace-nowrap text-[13px] font-medium sm:gap-1 sm:text-sm">
            <Link href="/" className="rounded-full px-2.5 py-2.5 text-ink no-underline hover:bg-white sm:px-3">
              Stations
            </Link>
            <Link href="/map" className="rounded-full px-2.5 py-2.5 text-ink no-underline hover:bg-white sm:px-3">
              Map
            </Link>
            <Link href="/about" className="rounded-full px-2.5 py-2.5 text-ink no-underline hover:bg-white sm:px-3">
              How it works
            </Link>
          </nav>
        </header>
        <main id="main" className="mx-auto max-w-5xl px-4 pb-10 pt-4 sm:px-6">
          {children}
        </main>
        <footer className="mx-auto max-w-5xl px-4 pb-8 text-xs leading-relaxed text-muted sm:px-6">
          <p>
            Station data: CPCB / DPCC / IMD / IITM / UPPCB / HSPCB via OpenAQ. Air-quality model: Copernicus Atmosphere
            Monitoring Service (CAMS) via Open-Meteo (CC BY 4.0). Map: OpenFreeMap, © OpenStreetMap contributors.
          </p>
          <p className="mt-1">
            Aagahi is an independent, non-commercial project, not an official government forecast. AQI shown is the
            PM-based Indian AQI. ·{" "}
            <a href="https://github.com/akmayank94/aagahi" rel="noopener">
              Source code
            </a>
          </p>
        </footer>
      </body>
    </html>
  );
}
