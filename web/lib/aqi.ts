// Indian NAQI categories and the Breath design colours (DECISIONS D-031).
// The category is always shown as a word next to its colour (never colour alone).

export const CATEGORIES = ["Good", "Satisfactory", "Moderate", "Poor", "Very Poor", "Severe"] as const;
export type Category = (typeof CATEGORIES)[number];

export const CAT_STYLE: Record<Category, { fill: string; light: string; text: string; shadow: string }> = {
  Good: { fill: "#2E9D5B", light: "#8BDDAA", text: "#FFFFFF", shadow: "rgba(46,157,91,0.35)" },
  Satisfactory: { fill: "#7CB342", light: "#C8E6A0", text: "#15202B", shadow: "rgba(124,179,66,0.35)" },
  Moderate: { fill: "#E6B800", light: "#FFE680", text: "#2B2200", shadow: "rgba(230,184,0,0.35)" },
  Poor: { fill: "#D9640F", light: "#FFB27A", text: "#FFFFFF", shadow: "rgba(217,100,15,0.35)" },
  "Very Poor": { fill: "#C62F37", light: "#FF9A9F", text: "#FFFFFF", shadow: "rgba(198,47,55,0.35)" },
  Severe: { fill: "#7E1F4E", light: "#D86FA3", text: "#FFFFFF", shadow: "rgba(126,31,78,0.40)" },
};

const AQI_UPPER = [50, 100, 200, 300, 400, Infinity];

export function categoryOfAqi(aqi: number): Category {
  return CATEGORIES[AQI_UPPER.findIndex((u) => aqi <= u)];
}

// PM2.5 band edges (µg/m³, CPCB 24-hour breakpoints). Used to colour HOURLY values on charts: an hourly
// value is not an official AQI, so charts say "PM2.5" and use these bands only as a colour guide.
export const PM25_BANDS = [30, 60, 90, 120, 250] as const;

export function categoryOfPm25(v: number): Category {
  const i = PM25_BANDS.findIndex((u) => v <= u);
  return CATEGORIES[i === -1 ? 5 : i];
}

export function rank(c: Category): number {
  return CATEGORIES.indexOf(c);
}
