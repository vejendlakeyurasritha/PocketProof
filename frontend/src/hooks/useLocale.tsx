import React, { createContext, useContext, useEffect, useState } from 'react';
import { en, type LocaleDict } from '../locales/en';
import { hi } from '../locales/hi';
import { te } from '../locales/te';
import type { UILanguage } from '../types';

const DICTS: Record<UILanguage, LocaleDict> = { en, te, hi };

interface LocaleContextValue {
  lang: UILanguage;
  setLang: (lang: UILanguage) => void;
  t: LocaleDict;
}

const LocaleContext = createContext<LocaleContextValue>({
  lang: 'en',
  setLang: () => {},
  t: en,
});

export const LocaleProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [lang, setLangState] = useState<UILanguage>(() => {
    const saved = localStorage.getItem('pocketproof_lang');
    if (saved === 'te' || saved === 'hi' || saved === 'en') return saved;
    return 'en';
  });

  const setLang = (next: UILanguage) => {
    setLangState(next);
    localStorage.setItem('pocketproof_lang', next);
  };

  useEffect(() => {
    document.documentElement.lang = lang;
  }, [lang]);

  return (
    <LocaleContext.Provider value={{ lang, setLang, t: DICTS[lang] }}>
      {children}
    </LocaleContext.Provider>
  );
};

export const useLocale = () => useContext(LocaleContext);
