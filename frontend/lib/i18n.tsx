"use client";

import { createContext, useContext, useEffect, useState } from "react";

export type Language = "en" | "de";
const LanguageContext = createContext<{ language: Language; setLanguage: (language: Language) => void }>({
  language: "en",
  setLanguage: () => {},
});

export function LanguageProvider({ children }: { children: React.ReactNode }) {
  const [language, setLanguageState] = useState<Language>("en");
  useEffect(() => {
    const saved = window.localStorage.getItem("rhein_language");
    if (saved === "de") {
      setLanguageState("de");
      document.documentElement.lang = "de";
    }
  }, []);
  function setLanguage(next: Language) {
    setLanguageState(next);
    window.localStorage.setItem("rhein_language", next);
    document.documentElement.lang = next;
  }
  return <LanguageContext.Provider value={{ language, setLanguage }}>{children}</LanguageContext.Provider>;
}

export function useLanguage() {
  return useContext(LanguageContext);
}
export function t(language: Language, en: string, de: string) {
  return language === "de" ? de : en;
}
