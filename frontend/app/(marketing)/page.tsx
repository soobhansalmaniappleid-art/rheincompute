"use client";

import Link from "next/link";
import { ComputeIllustration } from "@/components/compute-illustration";
import { HowItWorks } from "@/components/marketing/how-it-works";
import { ProductDemo } from "@/components/marketing/product-demo";
import { useLanguage, t } from "@/lib/i18n";
import { STATIC_SITE } from "@/lib/site";

export default function Home() {
  const { language } = useLanguage();
  const services = [
    [
      "01",
      "GPU Infrastructure",
      "GPU-Infrastruktur",
      "Dedicated compute, selected for your model and usage.",
      "Dedizierte Rechenleistung, passend zu Modell und Nutzung.",
      "▦",
    ],
    [
      "02",
      "Model Deployment",
      "Modellbereitstellung",
      "Open models deployed behind a managed API gateway.",
      "Offene Modelle hinter einem verwalteten API-Gateway.",
      "✳",
    ],
    [
      "03",
      "Monitoring",
      "Überwachung",
      "Clear visibility into capacity, health, and incidents.",
      "Klare Einblicke in Kapazität, Zustand und Vorfälle.",
      "◫",
    ],
    [
      "04",
      "Private by design",
      "Privat konzipiert",
      "Single-customer GPU nodes and private management access.",
      "GPU-Nodes pro Kunde und privater Verwaltungszugang.",
      "◇",
    ],
  ];
  return (
    <>
      <section className="hero">
        <div className="wrap hero-inner">
          <div className="hero-copy">
            <div className="eyebrow">
              <span className="eyebrow-square">R</span> {t(language, "AI FOR AGENCIES", "KI FÜR AGENTUREN")}{" "}
              <span className="eyebrow-line" /> FRANKFURT
            </div>
            <h1>
              {t(language, "AI for every client.", "KI für jeden Kunden.")}
              <br />
              <em>
                {t(language, "Billed and documented separately.", "Getrennt abgerechnet und dokumentiert.")}
              </em>
            </h1>
            <p className="hero-description">
              {t(
                language,
                STATIC_SITE
                  ? "An open-source platform: one OpenAI-compatible API with a project per client, own keys, budget, monthly usage report and a data-processing overview you can hand over. We set it up on your server or run it for you."
                  : "One OpenAI-compatible API with a project per client: own keys, budget, monthly usage report and a data-processing overview you can hand over. Run from Frankfurt; dedicated GPUs when a client needs them.",
                STATIC_SITE
                  ? "Eine Open-Source-Plattform: eine OpenAI-kompatible API mit einem Projekt pro Kunde, eigenen Schlüsseln, Budget, monatlichem Nutzungsbericht und einer Übersicht zur Datenverarbeitung zum Weitergeben. Wir richten sie auf Ihrem Server ein oder betreiben sie für Sie."
                  : "Eine OpenAI-kompatible API mit einem Projekt pro Kunde: eigene Schlüssel, Budget, monatlicher Nutzungsbericht und eine Übersicht zur Datenverarbeitung zum Weitergeben. Betrieben aus Frankfurt; dedizierte GPUs, wenn ein Kunde sie braucht.",
              )}
            </p>
            <div className="hero-buttons">
              <Link href="/demo" className="button button-primary">
                {t(language, "See the demo", "Demo ansehen")} <span>↗</span>
              </Link>
              <Link href="#how-it-works" className="button button-outline">
                {t(language, "How it works", "So funktioniert es")}
              </Link>
            </div>
            <div className="hero-facts">
              <span>
                <b>01</b>
                {t(language, "Project per client", "Projekt pro Kunde")}
              </span>
              <span>
                <b>02</b>
                {t(language, "Usage per client", "Nutzung pro Kunde")}
              </span>
              <span>
                <b>03</b>
                {STATIC_SITE
                  ? t(language, "Open source (AGPL)", "Open Source (AGPL)")
                  : t(language, "Server in Frankfurt", "Server in Frankfurt")}
              </span>
            </div>
          </div>
          <ComputeIllustration />
        </div>
        <div className="wrap hero-bottom">
          <span>API / PROJECTS / USAGE / DATA PROCESSING</span>
          <span>SCROLL TO EXPLORE ↓</span>
        </div>
      </section>
      <HowItWorks />
      <section className="demo-section">
        <div className="wrap">
          <div className="section-heading">
            <div>
              <span className="section-kicker">DEMO / 02</span>
              <h2>{t(language, "See it before you sign up.", "Ansehen, bevor Sie sich registrieren.")}</h2>
            </div>
            <p>
              {t(
                language,
                "A clickable copy of the portal with invented sample data.",
                "Eine klickbare Kopie des Portals mit erfundenen Beispieldaten.",
              )}
            </p>
          </div>
          <ProductDemo />
        </div>
      </section>
      <section className="section wrap">
        <div className="section-heading">
          <div>
            <span className="section-kicker">WHAT WE MANAGE / 03</span>
            <h2>
              {t(
                language,
                "Everything between your model and production.",
                "Alles zwischen Modell und Produktion.",
              )}
            </h2>
          </div>
          <p>
            {t(
              language,
              "One accountable team for the infrastructure your AI product depends on.",
              "Ein verantwortliches Team für die Infrastruktur, auf der Ihr KI-Produkt läuft.",
            )}
          </p>
        </div>
        <div className="service-grid">
          {services.map(([n, en, de, descEn, descDe, icon]) => (
            <Link href="/services" className="service-card" key={n}>
              <div className="card-top">
                <span>{n} / 04</span>
                <span className="card-arrow">↗</span>
              </div>
              <div className="card-symbol">{icon}</div>
              <h3>{t(language, en, de)}</h3>
              <p>{t(language, descEn, descDe)}</p>
            </Link>
          ))}
        </div>
      </section>
      <section className="dark-section">
        <div className="wrap dark-grid">
          <div>
            <span className="section-kicker">DEDICATED GPU / 04</span>
            <h2>
              {t(
                language,
                "A clear path from requirement to running API.",
                "Ein klarer Weg von der Anforderung zur laufenden API.",
              )}
            </h2>
            <Link href="/gpu-infrastructure" className="button button-light">
              {t(language, "How it works", "So funktioniert es")} ↗
            </Link>
          </div>
          <div className="steps">
            {[
              ["01", "Scope", "We review model, concurrency, context, region, and security needs."],
              ["02", "Provision", "We choose dedicated GPU capacity and prepare the host."],
              ["03", "Deploy", "We configure inference, gateway, TLS, and monitoring."],
              ["04", "Operate", "We track health and handle changes and incidents."],
            ].map(([n, title, description]) => (
              <div className="step" key={n}>
                <span>{n}</span>
                <div>
                  <h3>{title}</h3>
                  <p>{description}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>
      <section className="section wrap cta-section">
        <span className="section-kicker">LET'S TALK / 05</span>
        <h2>
          {t(
            language,
            "Tell us what your AI needs to run.",
            "Erzählen Sie uns, was Ihre KI zum Betrieb braucht.",
          )}
        </h2>
        <p>
          {t(
            language,
            "We will review your requirements and prepare a tailored infrastructure proposal.",
            "Wir prüfen Ihre Anforderungen und erstellen ein passendes Infrastrukturangebot.",
          )}
        </p>
        <Link href="/request-quote" className="button button-primary">
          {t(language, "Request a proposal", "Angebot anfordern")} ↗
        </Link>
      </section>
    </>
  );
}
