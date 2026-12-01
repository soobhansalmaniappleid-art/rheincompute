"use client";
import { useLanguage, t } from "@/lib/i18n";

export type Bilingual = [string, string];
export type LegalSection = { title: Bilingual; body: (Bilingual | string)[] };

/** German is the legally binding version; English is provided for convenience. */
export function LegalPage({
  kicker,
  title,
  sections,
}: {
  kicker: string;
  title: Bilingual;
  sections: LegalSection[];
}) {
  const { language } = useLanguage();
  return (
    <>
      <section className="page-hero">
        <div className="wrap">
          <span className="section-kicker">{kicker}</span>
          <h1>{t(language, ...title)}</h1>
          {language === "en" && <p>The German version of this page is legally binding.</p>}
        </div>
      </section>
      <section className="section wrap legal">
        {sections.map((section) => (
          <article key={section.title[0]}>
            <h2>{t(language, ...section.title)}</h2>
            {section.body.map((line, index) => (
              <p key={index}>{typeof line === "string" ? line : t(language, ...line)}</p>
            ))}
          </article>
        ))}
      </section>
    </>
  );
}
