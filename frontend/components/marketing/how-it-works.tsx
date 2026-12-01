"use client";
import { useLanguage, t } from "@/lib/i18n";

// Each step describes a feature that exists in the portal today.
const STEPS: [string, string, string, string][] = [
  [
    "Create an account",
    "Konto anlegen",
    "Register your agency. We review the organization once before the API is activated.",
    "Registrieren Sie Ihre Agentur. Vor der Freischaltung prüfen wir die Organisation einmalig.",
  ],
  [
    "Top up credit",
    "Guthaben aufladen",
    "Prepaid, billed per token. No monthly minimum and no minimum term.",
    "Prepaid, Abrechnung pro Token. Kein Mindestumsatz und keine Mindestlaufzeit.",
  ],
  [
    "One project per client",
    "Ein Projekt pro Kunde",
    "Each of your clients gets its own project with a monthly budget and a rate limit.",
    "Jeder Ihrer Kunden erhält ein eigenes Projekt mit Monatsbudget und Ratenlimit.",
  ],
  [
    "Key and base URL",
    "Schlüssel und Basis-URL",
    "OpenAI-compatible: existing code keeps working after changing the key and the base URL.",
    "OpenAI-kompatibel: Bestehender Code läuft weiter, nur Schlüssel und Basis-URL ändern sich.",
  ],
  [
    "Usage per client",
    "Nutzung pro Kunde",
    "Requests, tokens and cost per month, per model and per key, with a CSV export for your invoices.",
    "Anfragen, Tokens und Kosten pro Monat, nach Modell und Schlüssel, mit CSV-Export für Ihre Rechnungen.",
  ],
  [
    "Data-processing overview",
    "Übersicht zur Datenverarbeitung",
    "A printable page per project: where requests go, which providers process them and what is stored.",
    "Eine druckbare Seite pro Projekt: Wohin Anfragen gehen, welche Anbieter sie verarbeiten und was gespeichert wird.",
  ],
];

/** Six steps from sign-up to a client-ready AI feature. */
export function HowItWorks() {
  const { language } = useLanguage();
  return (
    <section className="section wrap" id="how-it-works" aria-labelledby="how-it-works-title">
      <div className="section-heading">
        <div>
          <span className="section-kicker">{t(language, "HOW IT WORKS", "SO FUNKTIONIERT ES")} / 01</span>
          <h2 id="how-it-works-title">
            {t(
              language,
              "From sign-up to your client's AI feature in six steps.",
              "In sechs Schritten zur KI-Funktion für Ihren Kunden.",
            )}
          </h2>
        </div>
        <p>
          {t(
            language,
            "Built for agencies that run AI features for several clients and need to bill and document each one separately.",
            "Für Agenturen, die KI-Funktionen für mehrere Kunden betreiben und jeden Kunden getrennt abrechnen und dokumentieren müssen.",
          )}
        </p>
      </div>
      <ol className="how-grid">
        {STEPS.map(([en, de, textEn, textDe], index) => (
          <li className="how-card" key={en}>
            <span className="how-number">{String(index + 1).padStart(2, "0")}</span>
            <h3>{t(language, en, de)}</h3>
            <p>{t(language, textEn, textDe)}</p>
          </li>
        ))}
      </ol>
    </section>
  );
}
