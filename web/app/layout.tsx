import "./globals.css";

import type { Metadata, Viewport } from "next";
import "@fontsource/mukta/devanagari-400.css";
import "@fontsource/mukta/devanagari-600.css";
import "@fontsource/mukta/devanagari-700.css";

import { Footer, Header, SkipLink, StatusBanner } from "@/components/SiteChrome";
import { LangProvider } from "@/lib/i18n/context";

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
        <LangProvider>
          <SkipLink />
          <StatusBanner />
          <Header />
          <main id="main" className="mx-auto max-w-5xl px-4 pb-10 pt-4 sm:px-6">
            {children}
          </main>
          <Footer />
        </LangProvider>
      </body>
    </html>
  );
}
