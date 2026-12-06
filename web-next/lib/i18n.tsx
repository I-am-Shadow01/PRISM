'use client';

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { fmt as fmtDate } from './format';
import { LANG_KEY, translate, type Lang } from './t';

type Vars = Record<string, string | number>;
interface I18n {
  lang: Lang;
  t: (key: string, vars?: Vars) => string;
  fmt: (s?: string | null, precision?: string) => string;
  setLang: (lang: Lang) => void;
}

const Ctx = createContext<I18n | null>(null);

/** The one place the interface language lives. Every component asks useI18n(); none holds its own strings. */
export function I18nProvider({ children }: { children: React.ReactNode }) {
  // Thai first, to match the prerendered HTML; prefs.js has already put a saved choice on <html lang>.
  const [lang, setLangState] = useState<Lang>('th');
  useEffect(() => { if (document.documentElement.lang === 'en') setLangState('en'); }, []);

  const setLang = useCallback((next: Lang) => {
    setLangState(next);
    document.documentElement.lang = next;
    try { localStorage.setItem(LANG_KEY, next); } catch { /* private mode */ }
  }, []);

  const value = useMemo<I18n>(() => ({
    lang,
    t: (key, vars) => translate(lang, key, vars),
    fmt: (s, precision) => fmtDate(lang, s, precision),
    setLang,
  }), [lang, setLang]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useI18n(): I18n {
  const v = useContext(Ctx);
  if (!v) throw new Error('useI18n needs <I18nProvider>');
  return v;
}
