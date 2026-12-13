"use client";

import { useState } from "react";

import type { Category } from "@/lib/aqi";
import { adviceFor, GROUPS, type Group } from "@/lib/advice";
import { useLang } from "@/lib/i18n/context";

/** What to do, for the group the visitor picks, in their language (D-035). */
export function GroupAdvice({ category, when, best }: { category: Category; when: string; best: string | null }) {
  const { lang, t } = useLang();
  const [g, setG] = useState<Group>("everyone");
  const a = adviceFor(lang, category, g, best);
  return (
    <section className="card flex flex-col gap-3 p-4" aria-labelledby="advice-h">
      <h2 id="advice-h" className="text-[13px] font-medium text-muted">
        {t.station.whatToDo(when)}
      </h2>
      <div className="flex flex-wrap gap-1.5" role="group" aria-label={t.station.whoFor}>
        {GROUPS.map((name) => {
          const on = g === name;
          return (
            <button
              key={name}
              type="button"
              aria-pressed={on}
              onClick={() => setG(name)}
              className={`min-h-[44px] rounded-full px-4 text-[13px] font-medium transition-colors ${
                on ? "bg-ink text-white" : "bg-ground text-ink hover:bg-[#dfe7ec]"
              }`}
            >
              {t.groups[name]}
            </button>
          );
        })}
      </div>
      <p className="text-[18px] font-bold leading-snug">{a.head}</p>
      <ul className="flex flex-col gap-1.5 text-[15px] leading-relaxed">
        {a.tips.map((tip) => (
          <li key={tip} className="flex gap-2">
            <span aria-hidden="true" className="mt-[9px] h-1.5 w-1.5 shrink-0 rounded-full bg-action" />
            {tip}
          </li>
        ))}
      </ul>
      <p className="text-xs text-muted">
        {t.cat[category]}: {t.health[category]} {t.station.guidance}
      </p>
    </section>
  );
}
