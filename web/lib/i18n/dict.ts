// All words shown on the site, in English and everyday Hindi (D-035). Nothing visible is hard-coded in pages.
// Hindi is spoken, everyday Hindi ("हवा खराब है"), not formal Hindi. Proper nouns (station names, CPCB, PM2.5)
// stay as they are.

import type { Category } from "../aqi";
import type { Group } from "../advice";

export type Lang = "en" | "hi";
export const LANGS: Lang[] = ["en", "hi"];

const en = {
  htmlLang: "en",
  brandTag: "Delhi-NCR air-quality forecast",
  skip: "Skip to content",
  nav: { stations: "Stations", map: "Map", how: "How it works" },
  switchTo: "हिंदी",
  switchLabel: "हिंदी में देखें",
  cat: { Good: "Good", Satisfactory: "Satisfactory", Moderate: "Moderate", Poor: "Poor", "Very Poor": "Very poor", Severe: "Severe" } as Record<Category, string>,
  health: {
    Good: "Minimal impact.",
    Satisfactory: "May cause minor breathing discomfort to sensitive people.",
    Moderate: "May cause breathing discomfort to people with lung disease such as asthma, and to children and older adults.",
    Poor: "May cause breathing discomfort to most people on long exposure.",
    "Very Poor": "May cause breathing illness on long exposure.",
    Severe: "May affect healthy people and seriously affect people with existing disease.",
  } as Record<Category, string>,
  groups: { everyone: "Everyone", kids: "Kids", elders: "Elders", breathing: "Breathing issues", runners: "Runners", outdoor: "Outdoor work" } as Record<Group, string>,
  loading: "Loading the latest forecast…",
  unavailable: "Live data is not available right now. Please try again in a few minutes.",
  bannerFailed: "Live data could not be loaded right now. Please try again in a few minutes.",
  bannerDelayed: (obs: string, issued: string) => `Data delayed: latest station reading ${obs}, forecast issued ${issued}.`,
  bannerSources: "Some sources failed this hour.",
  footerData:
    "Station data: CPCB / DPCC / IMD / IITM / UPPCB / HSPCB via OpenAQ. Air-quality model: Copernicus Atmosphere Monitoring Service (CAMS) via Open-Meteo (CC BY 4.0). Map: OpenFreeMap, © OpenStreetMap contributors.",
  footerIndependent: "Aagahi is an independent, non-commercial project, not an official government forecast. AQI shown is the PM-based Indian AQI.",
  sourceCode: "Source code",
  home: {
    cityNow: "Delhi-NCR right now",
    most: (c: string) => `Most stations: ${c}.`,
    tomorrowMostly: (c: string) => ` Tomorrow: mostly ${c}.`,
    noData: "no data",
    medianLine: (median: string, worst: string, latest: string) =>
      `Median station AQI ${median} (24-hour average, PM-based)${worst} · latest reading ${latest}`,
    worst: (name: string, aqi: number) => ` · worst: ${name} ${aqi}`,
    nowByStation: "Now, by station",
    tomorrowForecast: (day: string) => `Tomorrow (${day}), forecast`,
    baselineNote: "Forecasts are a baseline for now: the CAMS model adjusted to each station's recent readings.",
    baselineLink: "How it works",
    seeMap: "See the map",
  },
  search: {
    label: "Search your area or a station",
    placeholder: "Type your area, e.g. Uttam Nagar",
    nearMe: "Station near me",
    locating: "Finding you…",
    locFailed: "Couldn't get your location. Type your area instead.",
    areaResult: (area: string, station: string, km: string) => `${area}: nearest monitor ${station}, ${km} km away`,
    farNote: "More than 5 km away, so the air where you are may differ.",
    sortWorst: "Worst first",
    sortName: "A–Z",
    sortNear: "Nearest first",
    stationsCount: (n: number) => `${n} stations`,
    noMatch: "No area or station matches. Try another spelling.",
    tomorrow: "Tomorrow",
  },
  station: {
    agencyStation: (a: string) => `${a} station`,
    rightNow: "Right now the air is",
    noRecent: "No recent data",
    nowLine: (time: string, driver: string) => `24-hour average · latest reading ${time}${driver}`,
    mostly: (p: string) => ` · mostly ${p}`,
    today: "Today",
    tomorrowDay: (d: string) => `Tomorrow · ${d}`,
    baselineChip: "Baseline forecast",
    trend: { worse: "Probably worse.", better: "Probably better.", same: "About the same." },
    expected: (c: string) => `Expected ${c}.`,
    forecastAqi: (aqi: number) => `Forecast AQI about ${aqi} (daily average, PM-based)`,
    now: "Now",
    cleanest: (day: string) => `Cleanest time to be outside ${day}`,
    dayWord: { today: "today", tomorrow: "tomorrow" },
    nextDays: "Next days",
    aqiAbout: (aqi: number) => `AQI ~${aqi}`,
    whatToDo: (when: string) => `What to do ${when}`,
    whoFor: "Choose who this is for",
    guidance: "General guidance based on CPCB's AQI categories, not medical advice.",
    chart: "PM2.5 hour by hour",
    whereFrom: "Where this forecast comes from",
    whereBody: (factor: string) =>
      `This is a baseline: the European CAMS air-quality model, adjusted to this station's readings over the last 7 days${factor}. Aagahi's own model, with the reasons behind each forecast (wind, crop fires, humidity), is in training.`,
    factor: (f: string) => ` (×${f} for PM2.5 here)`,
    issued: (t: string) => `Forecast issued ${t}. Station readings reach us about 3 hours late.`,
    notFound: "We couldn't find this station. It may have been renamed or removed.",
    back: "Back to stations",
  },
  chart: { measured: "Measured", forecast: "Forecast", now: "Now", label: "PM2.5 in µg/m³: last 48 hours measured, next 72 hours forecast" },
  map: {
    title: "Air quality now, by station",
    note: "24-hour average, PM-based Indian AQI · tap a circle for its forecast",
    noJs: "The map needs JavaScript.",
    asList: "See all stations as a list",
    open: "Open forecast",
  },
  about: {
    englishOnly: "",
  },
  time: { ist: "IST" },
};

export type Dict = typeof en;

const hi: Dict = {
  htmlLang: "hi",
  brandTag: "दिल्ली-एनसीआर हवा का अनुमान",
  skip: "सीधे जानकारी पर जाएँ",
  nav: { stations: "स्टेशन", map: "नक्शा", how: "यह कैसे काम करता है" },
  switchTo: "English",
  switchLabel: "Switch to English",
  cat: { Good: "अच्छी", Satisfactory: "संतोषजनक", Moderate: "मध्यम", Poor: "खराब", "Very Poor": "बहुत खराब", Severe: "गंभीर" },
  health: {
    Good: "असर बहुत कम।",
    Satisfactory: "संवेदनशील लोगों को साँस में हल्की तकलीफ़ हो सकती है।",
    Moderate: "अस्थमा जैसी फेफड़ों की बीमारी वालों, बच्चों और बुज़ुर्गों को साँस में तकलीफ़ हो सकती है।",
    Poor: "ज़्यादा देर बाहर रहने पर ज़्यादातर लोगों को साँस में तकलीफ़ हो सकती है।",
    "Very Poor": "ज़्यादा देर बाहर रहने पर साँस की बीमारी हो सकती है।",
    Severe: "स्वस्थ लोगों पर भी असर, बीमार लोगों पर गंभीर असर।",
  },
  groups: { everyone: "सबके लिए", kids: "बच्चे", elders: "बुज़ुर्ग", breathing: "साँस की तकलीफ़", runners: "दौड़ / कसरत", outdoor: "बाहर काम" },
  loading: "ताज़ा अनुमान आ रहा है…",
  unavailable: "अभी लाइव डेटा नहीं मिल रहा। कुछ मिनट बाद फिर कोशिश करें।",
  bannerFailed: "अभी लाइव डेटा नहीं मिल रहा। कुछ मिनट बाद फिर कोशिश करें।",
  bannerDelayed: (obs, issued) => `डेटा देर से: स्टेशन का आख़िरी माप ${obs}, अनुमान ${issued} पर बना।`,
  bannerSources: "इस घंटे कुछ स्रोत नहीं चले।",
  footerData:
    "स्टेशन डेटा: CPCB / DPCC / IMD / IITM / UPPCB / HSPCB, OpenAQ के ज़रिए। हवा का मॉडल: Copernicus Atmosphere Monitoring Service (CAMS), Open-Meteo के ज़रिए (CC BY 4.0)। नक्शा: OpenFreeMap, © OpenStreetMap योगदानकर्ता।",
  footerIndependent: "आगाही एक स्वतंत्र, बिना कमाई वाला प्रोजेक्ट है, सरकारी अनुमान नहीं। यहाँ दिखाया AQI, PM पर आधारित भारतीय AQI है।",
  sourceCode: "सोर्स कोड",
  home: {
    cityNow: "दिल्ली-एनसीआर, अभी",
    most: (c) => `ज़्यादातर स्टेशन: ${c}।`,
    tomorrowMostly: (c) => ` कल: ज़्यादातर ${c}।`,
    noData: "डेटा नहीं",
    medianLine: (median, worst, latest) => `स्टेशनों का बीच का AQI ${median} (24 घंटे का औसत, PM पर आधारित)${worst} · आख़िरी माप ${latest}`,
    worst: (name, aqi) => ` · सबसे खराब: ${name} ${aqi}`,
    nowByStation: "अभी, स्टेशन के हिसाब से",
    tomorrowForecast: (day) => `कल (${day}), अनुमान`,
    baselineNote: "अभी अनुमान एक बेसलाइन है: CAMS मॉडल, हर स्टेशन के हाल के माप से सुधारा गया।",
    baselineLink: "यह कैसे काम करता है",
    seeMap: "नक्शा देखें",
  },
  search: {
    label: "अपना इलाका या स्टेशन खोजें",
    placeholder: "अपना इलाका लिखें, जैसे उत्तम नगर",
    nearMe: "मेरे पास का स्टेशन",
    locating: "आपकी जगह ढूँढ रहे हैं…",
    locFailed: "आपकी जगह नहीं मिली। अपना इलाका लिखकर खोजें।",
    areaResult: (area, station, km) => `${area}: सबसे पास का मॉनिटर ${station}, ${km} किमी दूर`,
    farNote: "5 किमी से ज़्यादा दूर है, इसलिए आपके यहाँ की हवा थोड़ी अलग हो सकती है।",
    sortWorst: "सबसे खराब पहले",
    sortName: "नाम से",
    sortNear: "सबसे पास पहले",
    stationsCount: (n) => `${n} स्टेशन`,
    noMatch: "कोई इलाका या स्टेशन नहीं मिला। दूसरी स्पेलिंग से खोजें।",
    tomorrow: "कल",
  },
  station: {
    agencyStation: (a) => `${a} स्टेशन`,
    rightNow: "अभी हवा है",
    noRecent: "हाल का डेटा नहीं",
    nowLine: (time, driver) => `24 घंटे का औसत · आख़िरी माप ${time}${driver}`,
    mostly: (p) => ` · ज़्यादातर ${p}`,
    today: "आज",
    tomorrowDay: (d) => `कल · ${d}`,
    baselineChip: "बेसलाइन अनुमान",
    trend: { worse: "शायद और खराब।", better: "शायद बेहतर।", same: "लगभग ऐसी ही।" },
    expected: (c) => `अनुमान: ${c}।`,
    forecastAqi: (aqi) => `अनुमानित AQI लगभग ${aqi} (दिन का औसत, PM पर आधारित)`,
    now: "अभी",
    cleanest: (day) => `${day} बाहर जाने का सबसे साफ़ समय`,
    dayWord: { today: "आज", tomorrow: "कल" },
    nextDays: "अगले दिन",
    aqiAbout: (aqi) => `AQI ~${aqi}`,
    whatToDo: (when) => `${when} क्या करें`,
    whoFor: "किसके लिए देखना है",
    guidance: "CPCB की AQI श्रेणियों पर आधारित आम सलाह, डॉक्टरी सलाह नहीं।",
    chart: "PM2.5 घंटे-घंटे",
    whereFrom: "यह अनुमान कहाँ से आता है",
    whereBody: (factor) =>
      `यह एक बेसलाइन है: यूरोप का CAMS हवा मॉडल, इस स्टेशन के पिछले 7 दिन के माप से सुधारा गया${factor}। आगाही का अपना मॉडल, हर अनुमान की वजह (हवा, पराली का धुआँ, नमी) के साथ, अभी तैयार हो रहा है।`,
    factor: (f) => ` (यहाँ PM2.5 के लिए ×${f})`,
    issued: (t) => `अनुमान ${t} पर बना। स्टेशन का माप हम तक लगभग 3 घंटे देर से पहुँचता है।`,
    notFound: "यह स्टेशन नहीं मिला। हो सकता है इसका नाम बदला हो या हटाया गया हो।",
    back: "स्टेशनों पर वापस",
  },
  chart: { measured: "मापा गया", forecast: "अनुमान", now: "अभी", label: "PM2.5 (µg/m³): पिछले 48 घंटे मापे गए, अगले 72 घंटे का अनुमान" },
  map: {
    title: "अभी की हवा, स्टेशन के हिसाब से",
    note: "24 घंटे का औसत, PM पर आधारित भारतीय AQI · अनुमान देखने के लिए गोले पर टैप करें",
    noJs: "नक्शे के लिए JavaScript चाहिए।",
    asList: "सभी स्टेशन सूची में देखें",
    open: "अनुमान देखें",
  },
  about: {
    englishOnly: "यह पेज अभी अंग्रेज़ी में है। पूरी जानकारी हिंदी में नए डॉक्यूमेंटेशन पेज के साथ आएगी।",
  },
  time: { ist: "" },
};

export const DICTS: Record<Lang, Dict> = { en, hi };

// ---- time formatting in IST, per language ----
const IST = "Asia/Kolkata";

function istHourMin(iso: string): { h: number; m: number } {
  const parts = new Intl.DateTimeFormat("en-GB", { timeZone: IST, hour: "2-digit", minute: "2-digit", hour12: false }).formatToParts(new Date(iso));
  return { h: Number(parts.find((p) => p.type === "hour")?.value), m: Number(parts.find((p) => p.type === "minute")?.value) };
}

/** Everyday Hindi part of day: सुबह, दोपहर, शाम, रात. */
function hiPeriod(h: number): string {
  if (h >= 4 && h < 12) return "सुबह";
  if (h >= 12 && h < 16) return "दोपहर";
  if (h >= 16 && h < 20) return "शाम";
  return "रात";
}

export function fmtTime(iso: string | null | undefined, lang: Lang, withMinutes = true): string {
  if (!iso) return "–";
  const { h, m } = istHourMin(iso);
  const h12 = h % 12 === 0 ? 12 : h % 12;
  const mm = withMinutes ? `:${String(m).padStart(2, "0")}` : "";
  if (lang === "hi") return `${hiPeriod(h)} ${h12}${mm} बजे`;
  return `${h12}${mm} ${h < 12 ? "am" : "pm"}`;
}

export function fmtDay(isoDate: string, lang: Lang): string {
  return new Intl.DateTimeFormat(lang === "hi" ? "hi-IN" : "en-IN", { timeZone: IST, weekday: "short", day: "numeric", month: "short" }).format(
    new Date(`${isoDate}T12:00:00+05:30`),
  );
}

export function fmtDateTime(iso: string | null | undefined, lang: Lang): string {
  if (!iso) return "–";
  const day = new Intl.DateTimeFormat(lang === "hi" ? "hi-IN" : "en-IN", { timeZone: IST, day: "numeric", month: "short" }).format(new Date(iso));
  return `${day}, ${fmtTime(iso, lang)}${lang === "en" ? " IST" : ""}`;
}

/** A 2-hour window like "2 pm – 4 pm" or "दोपहर 2–4 बजे". */
export function fmtWindow(startIso: string, lang: Lang): string {
  const end = new Date(new Date(startIso).getTime() + 2 * 3600e3).toISOString();
  if (lang === "hi") {
    const a = istHourMin(startIso).h;
    const b = istHourMin(end).h;
    const h12 = (h: number) => (h % 12 === 0 ? 12 : h % 12);
    return `${hiPeriod(a)} ${h12(a)}–${h12(b)} बजे`;
  }
  return `${fmtTime(startIso, "en", false)} – ${fmtTime(end, "en", false)}`;
}
