// Plain-English guidance per profile and AQI category.
// Based on CPCB's published health statements for each NAQI category; general guidance, not medical advice.

import type { Category } from "./aqi";

export const PROFILES = ["Child", "Elderly", "Asthma", "Runner"] as const;
export type Profile = (typeof PROFILES)[number];

export const HEALTH_STATEMENT: Record<Category, string> = {
  Good: "Minimal impact.",
  Satisfactory: "May cause minor breathing discomfort to sensitive people.",
  Moderate: "May cause breathing discomfort to people with lung disease such as asthma, and to children and older adults.",
  Poor: "May cause breathing discomfort to most people on prolonged exposure.",
  "Very Poor": "May cause respiratory illness on prolonged exposure.",
  Severe: "May affect healthy people and seriously impact people with existing diseases.",
};

const A: Record<Category, Record<Profile, string>> = {
  Good: {
    Child: "A great day for outdoor play.",
    Elderly: "A good day for a walk outside.",
    Asthma: "Air is clean. Normal activity is fine.",
    Runner: "Good conditions for a run at any time.",
  },
  Satisfactory: {
    Child: "Fine for outdoor play.",
    Elderly: "Fine for a walk. Take it easy if you feel any discomfort.",
    Asthma: "Mostly fine. Keep your usual medicine with you.",
    Runner: "Fine for running. Sensitive runners may prefer the cleaner hours.",
  },
  Moderate: {
    Child: "Outdoor play is okay. Keep long, hard play shorter.",
    Elderly: "Prefer a shorter walk, ideally in the cleaner hours shown above.",
    Asthma: "Keep your reliever inhaler with you and limit long outdoor effort.",
    Runner: "Run in the cleanest hours and keep hard efforts short.",
  },
  Poor: {
    Child: "Keep outdoor play short. Indoor games are a better choice.",
    Elderly: "Avoid long walks outside, especially early morning and late evening.",
    Asthma: "Limit time outdoors and keep your reliever inhaler close.",
    Runner: "Consider an indoor workout, or a short easy run in the cleanest hours.",
  },
  "Very Poor": {
    Child: "Not a good day for outdoor play. Plan indoor games.",
    Elderly: "Avoid outdoor walks. Stay indoors as much as you can.",
    Asthma: "Stay indoors as much as possible. Keep your reliever inhaler close.",
    Runner: "Skip the outdoor run. Choose an indoor workout.",
  },
  Severe: {
    Child: "Keep children indoors. Avoid outdoor play completely.",
    Elderly: "Stay indoors and keep outdoor trips to what is essential.",
    Asthma: "Stay indoors. If symptoms get worse, contact your doctor.",
    Runner: "No outdoor exercise today. Indoor only.",
  },
};

export function advice(cat: Category, p: Profile): string {
  return A[cat][p];
}
