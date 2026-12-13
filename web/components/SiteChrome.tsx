"use client";

import Link from "next/link";

import { fmtDateTime } from "@/lib/i18n/dict";
import { useLang } from "@/lib/i18n/context";
import type { StatusFile } from "@/lib/data";
import { useLive } from "@/lib/useLive";

export function LangToggle() {
  const { lang, t, setLang } = useLang();
  return (
    <button
      type="button"
      onClick={() => setLang(lang === "en" ? "hi" : "en")}
      aria-label={t.switchLabel}
      className="min-h-[40px] min-w-[44px] rounded-full bg-white px-3 text-[14px] font-medium text-ink hover:bg-[#dfe7ec]"
      lang={lang === "en" ? "hi" : "en"}
    >
      {t.switchTo}
    </button>
  );
}

export function Header() {
  const { t } = useLang();
  return (
    <header className="mx-auto flex max-w-5xl items-center justify-between gap-2 px-4 pt-4 sm:px-6">
      <Link href="/" className="whitespace-nowrap text-[19px] font-bold text-ink no-underline hover:text-ink">
        Aagahi <span className="hidden font-medium text-muted sm:inline">· आगाही</span>
      </Link>
      <div className="flex items-center gap-1">
        <nav aria-label="Main" className="flex gap-0.5 whitespace-nowrap text-[13px] font-medium sm:gap-1 sm:text-sm">
          <Link href="/" className="rounded-full px-2 py-2.5 text-ink no-underline hover:bg-white sm:px-3">
            {t.nav.stations}
          </Link>
          <Link href="/map/" className="rounded-full px-2 py-2.5 text-ink no-underline hover:bg-white sm:px-3">
            {t.nav.map}
          </Link>
          <Link href="/about/" className="hidden rounded-full px-2 py-2.5 text-ink no-underline hover:bg-white sm:inline sm:px-3">
            {t.nav.how}
          </Link>
        </nav>
        <LangToggle />
      </div>
    </header>
  );
}

export function SkipLink() {
  const { t } = useLang();
  return (
    <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-3 focus:top-3 focus:z-50">
      {t.skip}
    </a>
  );
}

export function Footer() {
  const { t } = useLang();
  return (
    <footer className="mx-auto max-w-5xl px-4 pb-8 text-xs leading-relaxed text-muted sm:px-6">
      <p>{t.footerData}</p>
      <p className="mt-1">
        {t.footerIndependent} ·{" "}
        <Link href="/about/" className="sm:hidden">
          {t.nav.how}
        </Link>
        <span className="sm:hidden"> · </span>
        <a href="https://github.com/akmayank94/aagahi" rel="noopener">
          {t.sourceCode}
        </a>
      </p>
    </footer>
  );
}

// Shown when data is late or a source failed (M7, D-026). Observations normally arrive ~3 h late (T-13),
// so the banner appears only when the newest observation is more than 5 h old or the run is not "ok".
const LATE_MIN = 300;

export function StatusBanner() {
  const { lang, t } = useLang();
  const st = useLive<StatusFile>("latest/status.json");
  if (st === undefined) return null;
  const box = "bg-[#FFF4D6] px-4 py-2 text-center text-sm text-[#5A4300]";
  if (st === null) return <div role="status" className={box}>{t.bannerFailed}</div>;
  const issuedAgeMin = (Date.now() - new Date(st.issued_at).getTime()) / 60000;
  const late = (st.observations.age_minutes ?? Infinity) > LATE_MIN || issuedAgeMin > 180;
  if (st.state === "ok" && !late) return null;
  return (
    <div role="status" className={box}>
      {t.bannerDelayed(fmtDateTime(st.observations.latest_time_utc, lang), fmtDateTime(st.issued_at, lang))}{" "}
      {st.state !== "ok" ? t.bannerSources : ""}
    </div>
  );
}
