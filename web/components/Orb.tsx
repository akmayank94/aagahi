"use client";

import { CAT_STYLE, type Category } from "@/lib/aqi";
import { useLang } from "@/lib/i18n/context";

/** The AQI orb (D-031): category colour, number inside; the category word is always shown nearby. */
export function Orb({ aqi, category, size = 150, caption = "AQI now" }: {
  aqi: number | null;
  category: Category | null;
  size?: number;
  caption?: string;
}) {
  const s = category ? CAT_STYLE[category] : null;
  const big = Math.round(size * 0.32);
  return (
    <div
      className="flex shrink-0 flex-col items-center justify-center rounded-full"
      style={{
        width: size,
        height: size,
        background: s ? `radial-gradient(circle at 35% 30%, ${s.light} 0%, ${s.fill} 70%)` : "#D5DDE3",
        boxShadow: s ? `0 18px 40px ${s.shadow}` : "none",
        color: s ? s.text : "#4A5866",
      }}
      role="img"
      aria-label={aqi !== null && category ? `${caption}: ${aqi}, ${category}` : `${caption}: not available`}
    >
      <div className="font-bold leading-none" style={{ fontSize: big }}>
        {aqi ?? "–"}
      </div>
      {size >= 96 && <div className="mt-1 text-xs font-medium">{caption}</div>}
    </div>
  );
}

export function CategoryChip({ category }: { category: Category }) {
  const { t } = useLang();
  const s = CAT_STYLE[category];
  return (
    <span
      className="inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium"
      style={{ background: s.fill, color: s.text }}
    >
      {t.cat[category]}
    </span>
  );
}
