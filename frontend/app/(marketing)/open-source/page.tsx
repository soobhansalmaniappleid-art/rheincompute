"use client";
import Link from "next/link";
import { useLanguage, t } from "@/lib/i18n";
import { SOURCE_URL, SPONSOR_URL } from "@/lib/site";

// Prices for setup and support are agreed per request; none are published until they are real.
const OPTIONS: [string, string, string, string, string, string][] = [
  [
    "Self-host",
    "Selbst betreiben",
    "Free under AGPL-3.0. Run the portal, gateway and billing on your own server. Changes you offer to others as a service must be published.",
    "Kostenlos unter AGPL-3.0. Portal, Gateway und Abrechnung auf Ihrem eigenen Server. Änderungen, die Sie anderen als Dienst anbieten, müssen veröffentlicht werden.",
    "Free",
    "Kostenlos",
  ],
  [
    "Hosted by us",
    "Von uns betrieben",
    "The same software on rheincompute.de, run from Frankfurt: updates, backups and monitoring included. Prepaid, billed by usage.",
    "Dieselbe Software auf rheincompute.de, betrieben aus Frankfurt: Updates, Backups und Überwachung inklusive. Prepaid, nach Nutzung abgerechnet.",
    "Usage-based",
    "Nach Nutzung",
  ],
  [
    "Setup on your server",
    "Einrichtung auf Ihrem Server",
    "We install and configure it on your server or cloud account at a fixed price agreed in advance, including TLS, backups and a handover.",
    "Wir installieren und konfigurieren es auf Ihrem Server oder Cloud-Konto zum vorab vereinbarten Festpreis, inklusive TLS, Backups und Übergabe.",
    "Fixed price on request",
    "Festpreis auf Anfrage",
  ],
  [
    "Support plan",
    "Support-Vertrag",
    "Updates, help with problems and a guaranteed response time for teams that run it themselves.",
    "Updates, Hilfe bei Problemen und eine zugesagte Reaktionszeit für Teams, die selbst betreiben.",
    "Monthly, on request",
    "Monatlich, auf Anfrage",
  ],
];

export default function OpenSourcePage() {
  const { language } = useLanguage();
  return (
    <>
      <section className="section wrap">
        <div className="section-heading">
          <div>
            <span className="section-kicker">OPEN SOURCE · AGPL-3.0</span>
            <h2>
              {t(
                language,
                "Run it yourself, or let us run it.",
                "Selbst betreiben oder von uns betreiben lassen.",
              )}
            </h2>
          </div>
          <p>
            {t(
              language,
              "The RheinCompute platform is open source: customer portal, OpenAI-compatible gateway with a project per client, usage reports, prepaid billing and the GPU control plane.",
              "Die RheinCompute-Plattform ist Open Source: Kundenportal, OpenAI-kompatibles Gateway mit einem Projekt pro Kunde, Nutzungsberichte, Prepaid-Abrechnung und die GPU-Steuerung.",
            )}
          </p>
        </div>
        <ol className="how-grid">
          {OPTIONS.map(([en, de, textEn, textDe, priceEn, priceDe]) => (
            <li className="how-card" key={en}>
              <h3>{t(language, en, de)}</h3>
              <p>{t(language, textEn, textDe)}</p>
              <p>
                <strong>{t(language, priceEn, priceDe)}</strong>
              </p>
            </li>
          ))}
        </ol>
        <div className="hero-buttons" style={{ marginTop: 32 }}>
          {SOURCE_URL && (
            <a href={SOURCE_URL} className="button button-primary" rel="noreferrer" target="_blank">
              {t(language, "Source code", "Quellcode")} ↗
            </a>
          )}
          <Link href="/request-quote" className="button button-outline">
            {t(language, "Ask about setup or support", "Einrichtung oder Support anfragen")}
          </Link>
          {SPONSOR_URL && (
            <a href={SPONSOR_URL} className="button button-outline" rel="noreferrer" target="_blank">
              {t(language, "Sponsor the project", "Projekt unterstützen")}
            </a>
          )}
        </div>
      </section>
    </>
  );
}
