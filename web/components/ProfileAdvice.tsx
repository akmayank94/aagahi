"use client";

import { useState } from "react";

import type { Category } from "@/lib/aqi";
import { advice, HEALTH_STATEMENT, PROFILES, type Profile } from "@/lib/advice";

export function ProfileAdvice({ category, when }: { category: Category; when: string }) {
  const [p, setP] = useState<Profile>("Child");
  return (
    <section className="card flex flex-col gap-3 p-4" aria-labelledby="advice-h">
      <h2 id="advice-h" className="text-[13px] font-medium text-muted">
        What to do {when}
      </h2>
      <div className="flex flex-wrap gap-1.5" role="tablist" aria-label="Choose who this is for">
        {PROFILES.map((name) => {
          const on = p === name;
          return (
            <button
              key={name}
              type="button"
              role="tab"
              aria-selected={on}
              onClick={() => setP(name)}
              className={`min-h-[44px] rounded-full px-4 text-[13px] font-medium transition-colors ${
                on ? "bg-ink text-white" : "bg-ground text-ink hover:bg-[#dfe7ec]"
              }`}
            >
              {name}
            </button>
          );
        })}
      </div>
      <p className="text-[15px] leading-relaxed" role="tabpanel">
        {advice(category, p)}
      </p>
      <p className="text-xs text-muted">
        {category}: {HEALTH_STATEMENT[category]} General guidance from CPCB&apos;s AQI categories, not medical advice.
      </p>
    </section>
  );
}
