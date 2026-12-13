"use client";

// Language choice (D-035): English by default; `?lang=hi` in the link or the visitor's last choice
// (remembered in this browser) switches to Hindi. Only this site uses it.
import { createContext, useCallback, useContext, useEffect, useState } from "react";

import { DICTS, type Dict, type Lang } from "./dict";

const KEY = "aagahi.lang";
type Ctx = { lang: Lang; t: Dict; setLang: (l: Lang) => void };
const LangContext = createContext<Ctx>({ lang: "en", t: DICTS.en, setLang: () => {} });

export function LangProvider({ children }: { children: React.ReactNode }) {
  const [lang, setLangState] = useState<Lang>("en");

  useEffect(() => {
    const fromUrl = new URLSearchParams(window.location.search).get("lang");
    let saved: string | null = null;
    try {
      saved = window.localStorage.getItem(KEY);
    } catch {}
    const l = fromUrl === "hi" || fromUrl === "en" ? fromUrl : saved === "hi" ? "hi" : "en";
    setLangState(l);
  }, []);

  useEffect(() => {
    document.documentElement.lang = DICTS[lang].htmlLang;
  }, [lang]);

  const setLang = useCallback((l: Lang) => {
    setLangState(l);
    try {
      window.localStorage.setItem(KEY, l);
    } catch {}
    const url = new URL(window.location.href);
    if (l === "hi") url.searchParams.set("lang", "hi");
    else url.searchParams.delete("lang");
    window.history.replaceState(null, "", url.toString());
  }, []);

  return <LangContext.Provider value={{ lang, t: DICTS[lang], setLang }}>{children}</LangContext.Provider>;
}

export function useLang(): Ctx {
  return useContext(LangContext);
}
