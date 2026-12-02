"use client";
import { useLanguage, t } from "@/lib/i18n";
import { CONTACT_EMAIL, SOURCE_URL } from "@/lib/site";

/** Contact block for the static showcase site, where no backend receives form submissions. */
export function StaticContact({ subject = "Anfrage" }: { subject?: string }) {
  const { language } = useLanguage();
  return (
    <section className="panel" style={{ marginTop: 24 }}>
      <h2>{t(language, "Write to us", "Schreiben Sie uns")}</h2>
      <p>
        {t(
          language,
          "Describe your use case, the documents or data involved and roughly how many users you expect. We answer within two working days.",
          "Beschreiben Sie Ihren Anwendungsfall, die beteiligten Dokumente oder Daten und ungefähr, wie viele Nutzer Sie erwarten. Wir antworten innerhalb von zwei Werktagen.",
        )}
      </p>
      <p className="hero-buttons">
        <a
          className="button button-primary"
          href={`mailto:${CONTACT_EMAIL}?subject=${encodeURIComponent(subject)}`}
        >
          {CONTACT_EMAIL} ↗
        </a>
        {SOURCE_URL && (
          <a className="button button-outline" href={SOURCE_URL} rel="noreferrer" target="_blank">
            {t(language, "Source code on GitHub", "Quellcode auf GitHub")}
          </a>
        )}
      </p>
    </section>
  );
}
