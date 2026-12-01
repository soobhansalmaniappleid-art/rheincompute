"use client";
import { useLanguage } from "@/lib/i18n";
import { portalText } from "@/lib/portal-translations";

type Values = Record<string, string | number | null | undefined>;

/**
 * Returns a translator for the active portal language. English is the source key;
 * `{name}` placeholders are filled after translation so word order can differ.
 */
export function useT() {
  const { language } = useLanguage();
  return (value: string, values?: Values) =>
    portalText(language, value).replace(/\{(\w+)\}/g, (match, key: string) =>
      values && key in values ? String(values[key] ?? "") : match,
    );
}

/** Renders static portal copy in the active language. */
export function Tr({ children }: { children: string }) {
  return <>{useT()(children)}</>;
}
