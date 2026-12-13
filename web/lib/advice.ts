// What to do, per user group and AQI category, in English and everyday Hindi (D-035).
// Each group has its own tone: parents (kids), respectful (elders), careful (breathing issues),
// casual (runners), practical (outdoor work). Based on CPCB's health statements for each NAQI category;
// general guidance, not medical advice. "{best}" is replaced by the cleanest 2-hour window, if known.

import type { Category } from "./aqi";
import type { Lang } from "./i18n/dict";

export const GROUPS = ["everyone", "kids", "elders", "breathing", "runners", "outdoor"] as const;
export type Group = (typeof GROUPS)[number];

type Entry = { head: string; tips: [string, string] };
type Table = Record<Category, Record<Group, Entry>>;

const EN: Table = {
  Good: {
    everyone: { head: "Clean air. A good day to be outside.", tips: ["Open the windows and air out the house", "Any time is fine for outdoor plans"] },
    kids: { head: "A great day for outdoor play.", tips: ["Park, cycling, sports: all fine", "No mask needed"] },
    elders: { head: "A good day for your walk, at any time.", tips: ["Morning or evening walks are both fine", "Air out the rooms"] },
    breathing: { head: "Clean air today. Normal activity is fine.", tips: ["Keep your usual medicine with you", "A good day to air out the house"] },
    runners: { head: "Great running weather for your lungs.", tips: ["Any time works for a long run", "Hard sessions are fine today"] },
    outdoor: { head: "Clean air for work outside today.", tips: ["No mask needed", "Take your normal breaks"] },
  },
  Satisfactory: {
    everyone: { head: "Air is fine for most people.", tips: ["Outdoor plans are fine", "Sensitive people may prefer {best}"] },
    kids: { head: "Fine for outdoor play.", tips: ["Normal play and sports are okay", "If a child starts coughing, take a break indoors"] },
    elders: { head: "Fine for your walk.", tips: ["Take it easy if you feel any discomfort", "{best} is the cleanest time"] },
    breathing: { head: "Mostly fine. Keep your medicine handy.", tips: ["Keep your reliever inhaler with you", "For longer time outside, choose {best}"] },
    runners: { head: "Fine for running.", tips: ["Sensitive runners: go at {best}", "Normal training is okay"] },
    outdoor: { head: "Fine for outdoor work.", tips: ["Take your normal breaks", "Drink water and rest if you feel discomfort"] },
  },
  Moderate: {
    everyone: { head: "Okay for most people. Sensitive people should take it easy.", tips: ["Best time outside: {best}", "Keep windows shut in the early morning"] },
    kids: { head: "Outdoor play is okay. Keep long, hard play short.", tips: ["Outdoor play: {best}", "School walk: short, away from main roads"] },
    elders: { head: "Please take your walk at {best}, not early morning.", tips: ["Keep the walk to 20–30 minutes", "Windows shut till 10 am"] },
    breathing: { head: "Take care today. Keep your inhaler with you.", tips: ["Inhaler in your bag all day", "Wear an N95 if you go out before 10 am"] },
    runners: { head: "Run at {best}. Keep hard efforts short.", tips: ["Easy to moderate pace", "Stay off busy roads"] },
    outdoor: { head: "Wear a mask for long hours outside.", tips: ["N95 near heavy traffic", "Take breaks indoors when you can"] },
  },
  Poor: {
    everyone: { head: "Air is bad. Keep time outside short.", tips: ["If you must go, go at {best}", "Keep doors and windows shut; air out at {best}"] },
    kids: { head: "Keep outdoor play short. Indoor games are better.", tips: ["Outside only at {best}", "A mask for the way to school"] },
    elders: { head: "Please avoid long walks outside today.", tips: ["At most a short walk at {best}", "Stay in early morning and late evening"] },
    breathing: { head: "Limit time outdoors. Keep your inhaler close.", tips: ["Wear an N95 every time you step out", "See a doctor if breathing gets harder"] },
    runners: { head: "Not a run day. Choose an indoor workout.", tips: ["If you run: short and easy, at {best}", "No intervals or long runs today"] },
    outdoor: { head: "Wear an N95 for the whole shift.", tips: ["Take your breaks indoors", "Wash face and hands after work"] },
  },
  "Very Poor": {
    everyone: { head: "Air is very bad. Stay indoors as much as you can.", tips: ["Go out only for essential work", "Wear an N95 outside"] },
    kids: { head: "Not a day for outdoor play. Plan indoor games.", tips: ["A child-size N95 if they must go out", "Keep windows shut"] },
    elders: { head: "Please stay indoors today.", tips: ["Skip the walk; stretch indoors instead", "Keep your medicines ready"] },
    breathing: { head: "Stay indoors. Keep your reliever inhaler close.", tips: ["Wear an N95 if you must step out", "Call your doctor if symptoms get worse"] },
    runners: { head: "Skip outdoor running today.", tips: ["Indoor workout only", "Keep the effort light, even indoors"] },
    outdoor: { head: "Wear an N95 all shift and limit hard work.", tips: ["Rest indoors whenever you can", "Tell your supervisor about any breathing trouble"] },
  },
  Severe: {
    everyone: { head: "Air is hazardous. Stay indoors.", tips: ["Go out only if essential, with an N95", "Keep doors and windows shut"] },
    kids: { head: "Keep children indoors today.", tips: ["No outdoor play", "Watch for coughing or breathlessness"] },
    elders: { head: "Stay indoors. Go out only if essential.", tips: ["Wear an N95 if you must go out", "Keep medicines and your doctor's number handy"] },
    breathing: { head: "Stay indoors. Contact your doctor if symptoms get worse.", tips: ["Take your medicine as prescribed", "Wear an N95 for any trip outside"] },
    runners: { head: "No outdoor exercise today.", tips: ["Indoors only, light effort", "Avoid hard sessions, even indoors"] },
    outdoor: { head: "Severe air. Wear an N95 and cut outdoor work.", tips: ["Rest indoors as much as possible", "Get help at once for chest pain or breathlessness"] },
  },
};

const HI: Table = {
  Good: {
    everyone: { head: "हवा साफ़ है। बाहर जाने के लिए अच्छा दिन।", tips: ["खिड़कियाँ खोलें, घर में ताज़ी हवा आने दें", "बाहर का कोई भी काम किसी भी समय कर सकते हैं"] },
    kids: { head: "बाहर खेलने के लिए बढ़िया दिन।", tips: ["पार्क, साइकिल, खेल: सब ठीक", "मास्क की ज़रूरत नहीं"] },
    elders: { head: "सैर के लिए अच्छा दिन, किसी भी समय।", tips: ["सुबह या शाम, दोनों ठीक", "कमरों में हवा आने दें"] },
    breathing: { head: "आज हवा साफ़ है। रोज़ की तरह काम करें।", tips: ["अपनी दवा हमेशा की तरह साथ रखें", "घर में हवा आने देने का अच्छा दिन"] },
    runners: { head: "दौड़ के लिए बढ़िया दिन।", tips: ["लंबी दौड़ किसी भी समय", "तेज़ ट्रेनिंग भी ठीक है"] },
    outdoor: { head: "बाहर काम के लिए हवा साफ़ है।", tips: ["मास्क की ज़रूरत नहीं", "सामान्य ब्रेक लें"] },
  },
  Satisfactory: {
    everyone: { head: "ज़्यादातर लोगों के लिए हवा ठीक है।", tips: ["बाहर के काम ठीक हैं", "संवेदनशील लोग {best} चुनें"] },
    kids: { head: "बाहर खेलना ठीक है।", tips: ["सामान्य खेल-कूद ठीक", "खाँसी हो तो थोड़ी देर अंदर आराम करें"] },
    elders: { head: "सैर ठीक है।", tips: ["कोई तकलीफ़ लगे तो आराम से चलें", "{best} सबसे साफ़ समय है"] },
    breathing: { head: "ज़्यादातर ठीक है। दवा पास रखें।", tips: ["इनहेलर साथ रखें", "लंबे समय बाहर रहना हो तो {best}"] },
    runners: { head: "दौड़ना ठीक है।", tips: ["संवेदनशील हो तो {best} दौड़ो", "सामान्य ट्रेनिंग ठीक"] },
    outdoor: { head: "बाहर काम ठीक है।", tips: ["सामान्य ब्रेक लें", "तकलीफ़ लगे तो पानी पिएँ और आराम करें"] },
  },
  Moderate: {
    everyone: { head: "ज़्यादातर लोगों के लिए ठीक। संवेदनशील लोग ध्यान रखें।", tips: ["बाहर जाने का सही समय: {best}", "सुबह-सुबह खिड़कियाँ बंद रखें"] },
    kids: { head: "बाहर खेल सकते हैं, पर लंबा, भागदौड़ वाला खेल कम करें।", tips: ["बाहर खेल: {best}", "स्कूल का रास्ता: छोटा, मुख्य सड़क से दूर"] },
    elders: { head: "सैर {best} कीजिए, सुबह-सुबह नहीं।", tips: ["सैर 20–30 मिनट रखें", "10 बजे तक खिड़कियाँ बंद"] },
    breathing: { head: "आज ध्यान रखें। इनहेलर साथ रखें।", tips: ["इनहेलर पूरे दिन बैग में", "10 बजे से पहले बाहर जाएँ तो N95"] },
    runners: { head: "{best} दौड़ो। तेज़ दौड़ कम रखो।", tips: ["आराम से या मध्यम रफ़्तार", "भीड़ वाली सड़कों से बचो"] },
    outdoor: { head: "लंबे समय बाहर रहें तो मास्क पहनें।", tips: ["ट्रैफ़िक वाली जगह N95", "हो सके तो ब्रेक अंदर लें"] },
  },
  Poor: {
    everyone: { head: "हवा खराब है। बाहर कम निकलें।", tips: ["जाना ही हो तो {best}", "दरवाज़े-खिड़कियाँ बंद रखें, {best} हवा आने दें"] },
    kids: { head: "बाहर खेल कम रखें। घर के अंदर के खेल बेहतर।", tips: ["बाहर सिर्फ़ {best}", "स्कूल जाते समय मास्क"] },
    elders: { head: "आज लंबी सैर से बचिए।", tips: ["ज़्यादा से ज़्यादा {best} छोटी सैर", "सुबह-सुबह और देर शाम घर में रहें"] },
    breathing: { head: "बाहर कम निकलें। इनहेलर पास रखें।", tips: ["बाहर जाएँ तो हर बार N95", "साँस लेने में ज़्यादा तकलीफ़ हो तो डॉक्टर को दिखाएँ"] },
    runners: { head: "आज दौड़ने का दिन नहीं। घर पर वर्कआउट करो।", tips: ["दौड़ना ही हो तो {best}, छोटी और हल्की", "आज तेज़ या लंबी दौड़ नहीं"] },
    outdoor: { head: "पूरी शिफ़्ट N95 पहनें।", tips: ["ब्रेक अंदर लें", "काम के बाद चेहरा और हाथ धोएँ"] },
  },
  "Very Poor": {
    everyone: { head: "हवा बहुत खराब है। जितना हो सके घर में रहें।", tips: ["सिर्फ़ ज़रूरी काम से बाहर जाएँ", "बाहर N95 मास्क"] },
    kids: { head: "आज बाहर खेलने का दिन नहीं। घर में खेल रखें।", tips: ["बाहर जाना ज़रूरी हो तो बच्चों वाला N95", "खिड़कियाँ बंद रखें"] },
    elders: { head: "आज घर में ही रहिए।", tips: ["सैर छोड़ें, घर में हल्की कसरत करें", "दवाइयाँ तैयार रखें"] },
    breathing: { head: "घर में रहें। इनहेलर पास रखें।", tips: ["बाहर जाना पड़े तो N95", "तकलीफ़ बढ़े तो डॉक्टर को फ़ोन करें"] },
    runners: { head: "आज बाहर दौड़ना छोड़ दो।", tips: ["सिर्फ़ घर पर वर्कआउट", "घर में भी हल्की कसरत"] },
    outdoor: { head: "पूरी शिफ़्ट N95 पहनें और भारी काम कम करें।", tips: ["जब हो सके अंदर आराम करें", "साँस में तकलीफ़ हो तो सुपरवाइज़र को बताएँ"] },
  },
  Severe: {
    everyone: { head: "हवा ख़तरनाक है। घर में रहें।", tips: ["बहुत ज़रूरी हो तभी, N95 पहनकर बाहर जाएँ", "दरवाज़े-खिड़कियाँ बंद रखें"] },
    kids: { head: "आज बच्चों को घर में ही रखें।", tips: ["बाहर खेलना बिल्कुल नहीं", "खाँसी या साँस फूलने पर ध्यान दें"] },
    elders: { head: "घर में रहिए। बहुत ज़रूरी हो तभी बाहर जाइए।", tips: ["बाहर जाएँ तो N95", "दवाइयाँ और डॉक्टर का नंबर पास रखें"] },
    breathing: { head: "घर में रहें। तकलीफ़ बढ़े तो डॉक्टर से बात करें।", tips: ["दवा डॉक्टर के बताए अनुसार लें", "बाहर किसी भी काम के लिए N95"] },
    runners: { head: "आज बाहर कोई कसरत नहीं।", tips: ["सिर्फ़ घर पर, हल्की कसरत", "घर में भी भारी ट्रेनिंग नहीं"] },
    outdoor: { head: "हवा गंभीर है। N95 पहनें और बाहर का काम कम करें।", tips: ["जितना हो सके अंदर आराम करें", "सीने में दर्द या साँस फूले तो तुरंत मदद लें"] },
  },
};

const TABLES: Record<Lang, Table> = { en: EN, hi: HI };
const NO_WINDOW: Record<Lang, string> = { en: "the afternoon", hi: "दोपहर में" };

/** Advice for one group and category, with {best} filled in (or a safe fallback when no window is known). */
export function adviceFor(lang: Lang, cat: Category, group: Group, best: string | null): Entry {
  const e = TABLES[lang][cat][group];
  const fill = (s: string) => s.replaceAll("{best}", best ?? NO_WINDOW[lang]);
  return { head: fill(e.head), tips: [fill(e.tips[0]), fill(e.tips[1])] };
}

/** Every entry, for tests: each language must cover every category and group. */
export const ADVICE_TABLES = TABLES;
