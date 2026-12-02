"use client";

import Link from "next/link";
import { useLanguage, t } from "@/lib/i18n";
import { STATIC_SITE } from "@/lib/site";

export function SiteHeader() {
  const { language, setLanguage } = useLanguage();
  const links = [
    ["/demo", t(language, "Demo", "Demo")],
    ["/services", t(language, "Services", "Leistungen")],
    ["/gpu-infrastructure", t(language, "Infrastructure", "Infrastruktur")],
    ["/solutions", t(language, "Solutions", "Lösungen")],
    ["/docs", t(language, "Docs", "Dokumentation")],
    ["/models", t(language, "Models", "Modelle")],
    ["/security", t(language, "Security", "Sicherheit")],
    ["/pricing", t(language, "Pricing", "Preise")],
  ];
  return (
    <>
      <div className="announcement">
        <span className="announcement-tag">EU</span>{" "}
        {t(
          language,
          STATIC_SITE
            ? "Open source: an AI platform for agencies, with a project per client"
            : "New: one AI API with a project per client, run from Frankfurt",
          STATIC_SITE
            ? "Open Source: Eine KI-Plattform für Agenturen, mit einem Projekt pro Kunde"
            : "Neu: Eine KI-API mit einem Projekt pro Kunde, betrieben aus Frankfurt",
        )}{" "}
        <span aria-hidden>↗</span>
      </div>
      <header className="site-header wrap">
        <Link href="/" className="wordmark" aria-label="RheinCompute home">
          <span className="brand-mark">
            R<span>▣</span>
          </span>{" "}
          RHEIN<span>COMPUTE</span>
        </Link>
        <nav className="desktop-nav" aria-label="Main navigation">
          {links.map(([href, label]) => (
            <Link href={href} key={href}>
              {label}
            </Link>
          ))}
        </nav>
        <div className="header-actions">
          <button
            className="language-switch"
            onClick={() => setLanguage(language === "en" ? "de" : "en")}
            aria-label="Change language"
          >
            {language.toUpperCase()} <span>⌄</span>
          </button>
          {!STATIC_SITE && (
            <Link className="text-link" href="/login">
              {t(language, "Sign in", "Anmelden")}
            </Link>
          )}
          <Link className="button button-primary header-cta" href="/request-quote">
            {t(language, "Get infrastructure", "Anfrage starten")} <span>↗</span>
          </Link>
        </div>
      </header>
      <nav className="mobile-nav wrap" aria-label="Mobile navigation">
        {links.map(([href, label]) => (
          <Link href={href} key={href}>
            {label}
          </Link>
        ))}
      </nav>
    </>
  );
}
