"use client";

import Link from "next/link";
import { useLanguage, t } from "@/lib/i18n";

type Bilingual = [string, string];
type InfoPageProps = {
  kicker: string;
  title: Bilingual;
  intro: Bilingual;
  cards: { title: Bilingual; text: Bilingual }[];
  note?: Bilingual;
  cta?: Bilingual;
};

export function InfoPage({ kicker, title, intro, cards, note, cta }: InfoPageProps) {
  const { language } = useLanguage();
  return (
    <>
      <section className="page-hero">
        <div className="wrap">
          <span className="section-kicker">{kicker}</span>
          <h1>{t(language, ...title)}</h1>
          <p>{t(language, ...intro)}</p>
        </div>
      </section>
      <section className="section wrap">
        <div className="content-grid">
          {cards.map((card, index) => (
            <article className="content-card" key={index}>
              <span>
                {String(index + 1).padStart(2, "0")} / {String(cards.length).padStart(2, "0")}
              </span>
              <h2>{t(language, ...card.title)}</h2>
              <p>{t(language, ...card.text)}</p>
            </article>
          ))}
        </div>
        {note && <div className="content-note">{t(language, ...note)}</div>}
        <div style={{ marginTop: 38 }}>
          <Link href="/request-quote" className="button button-primary">
            {cta ? t(language, ...cta) : t(language, "Request your infrastructure", "Infrastruktur anfragen")}{" "}
            ↗
          </Link>
        </div>
      </section>
    </>
  );
}
