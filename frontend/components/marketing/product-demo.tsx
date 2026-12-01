"use client";
import { useState } from "react";
import { useLanguage, t } from "@/lib/i18n";

/*
 * A clickable replica of the customer portal with invented sample data. Everything is
 * labelled as a demo: no real customers, usage or prices are shown here.
 */

type Project = {
  name: string;
  requests: number;
  input: number;
  output: number;
  cost: number;
  budget: number | null;
};

const PROJECTS: Project[] = [
  { name: "Autohaus Beispiel GmbH", requests: 12480, input: 4210000, output: 980000, cost: 4.12, budget: 50 },
  {
    name: "Kanzlei Muster & Partner",
    requests: 3215,
    input: 1530000,
    output: 210000,
    cost: 1.06,
    budget: 20,
  },
  { name: "Shop Demo AG", requests: 28900, input: 9800000, output: 2450000, cost: 9.87, budget: null },
];
const MODELS = [
  { name: "beispiel-chat", share: 0.82 },
  { name: "beispiel-embedding", share: 0.18 },
];
const TABS = ["projects", "usage", "key", "processing"] as const;
type Tab = (typeof TABS)[number];

const number = (value: number, language: string) =>
  value.toLocaleString(language === "de" ? "de-DE" : "en-GB");
const euro = (value: number, language: string) =>
  value.toLocaleString(language === "de" ? "de-DE" : "en-GB", { style: "currency", currency: "EUR" });

export function ProductDemo() {
  const { language } = useLanguage();
  const [tab, setTab] = useState<Tab>("projects");
  const [selected, setSelected] = useState(0);
  const [demoKey, setDemoKey] = useState("");
  const project = PROJECTS[selected];
  const labels: Record<Tab, string> = {
    projects: t(language, "Projects", "Projekte"),
    usage: t(language, "Usage", "Nutzung"),
    key: t(language, "API key", "API-Schlüssel"),
    processing: t(language, "Data processing", "Datenverarbeitung"),
  };

  function createKey() {
    const bytes = new Uint8Array(12);
    crypto.getRandomValues(bytes);
    setDemoKey("rc-demo-" + Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join(""));
  }

  return (
    <div className="demo-window" aria-label={t(language, "Product demo", "Produktdemo")}>
      <div className="demo-bar">
        <span className="demo-dots" aria-hidden>
          <i />
          <i />
          <i />
        </span>
        <span className="demo-url">rheincompute.de/dashboard/ai</span>
        <span className="demo-badge">{t(language, "DEMO · SAMPLE DATA", "DEMO · BEISPIELDATEN")}</span>
      </div>
      <div role="tablist" className="demo-tabs" aria-label={t(language, "Demo sections", "Demo-Bereiche")}>
        {TABS.map((value) => (
          <button
            key={value}
            role="tab"
            type="button"
            aria-selected={tab === value}
            onClick={() => setTab(value)}
          >
            {labels[value]}
          </button>
        ))}
      </div>
      <div className="demo-body" role="tabpanel">
        {tab === "projects" && (
          <>
            <p className="demo-hint">
              {t(
                language,
                "One project per end client. Click a project.",
                "Ein Projekt pro Endkunde. Klicken Sie auf ein Projekt.",
              )}
            </p>
            <table className="demo-table">
              <thead>
                <tr>
                  <th>{t(language, "Project", "Projekt")}</th>
                  <th>{t(language, "Requests", "Anfragen")}</th>
                  <th>{t(language, "This month", "Dieser Monat")}</th>
                  <th>{t(language, "Budget", "Budget")}</th>
                </tr>
              </thead>
              <tbody>
                {PROJECTS.map((item, index) => (
                  <tr
                    key={item.name}
                    className={index === selected ? "is-selected" : undefined}
                    onClick={() => {
                      setSelected(index);
                      setTab("usage");
                    }}
                  >
                    <td>
                      <button type="button" className="demo-link">
                        {item.name}
                      </button>
                    </td>
                    <td>{number(item.requests, language)}</td>
                    <td>{euro(item.cost, language)}</td>
                    <td>
                      {item.budget === null ? (
                        "—"
                      ) : (
                        <span
                          className="demo-meter"
                          title={`${Math.round((item.cost / item.budget) * 100)} %`}
                        >
                          <span style={{ width: `${Math.min(100, (item.cost / item.budget) * 100)}%` }} />
                          {euro(item.budget, language)}
                        </span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </>
        )}
        {tab === "usage" && (
          <>
            <p className="demo-hint">
              <strong>{project.name}</strong> ·{" "}
              {t(language, "this month, by model", "dieser Monat, nach Modell")}
            </p>
            <div className="demo-metrics">
              <div>
                <span>{t(language, "Requests", "Anfragen")}</span>
                <b>{number(project.requests, language)}</b>
              </div>
              <div>
                <span>{t(language, "Input tokens", "Eingabe-Tokens")}</span>
                <b>{number(project.input, language)}</b>
              </div>
              <div>
                <span>{t(language, "Output tokens", "Ausgabe-Tokens")}</span>
                <b>{number(project.output, language)}</b>
              </div>
              <div>
                <span>{t(language, "Cost", "Kosten")}</span>
                <b>{euro(project.cost, language)}</b>
              </div>
            </div>
            <table className="demo-table">
              <thead>
                <tr>
                  <th>{t(language, "Model", "Modell")}</th>
                  <th>{t(language, "Requests", "Anfragen")}</th>
                  <th>{t(language, "Cost", "Kosten")}</th>
                </tr>
              </thead>
              <tbody>
                {MODELS.map((model) => (
                  <tr key={model.name}>
                    <td>
                      <code>{model.name}</code>
                    </td>
                    <td>{number(Math.round(project.requests * model.share), language)}</td>
                    <td>{euro(project.cost * model.share, language)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="demo-foot">
              <span className="demo-pill">CSV</span>{" "}
              {t(
                language,
                "Export per month for your client invoice.",
                "Export pro Monat für Ihre Kundenrechnung.",
              )}
            </p>
          </>
        )}
        {tab === "key" && (
          <>
            <p className="demo-hint">
              {t(
                language,
                "Each project gets its own keys. The key is shown once; we keep only a fingerprint.",
                "Jedes Projekt erhält eigene Schlüssel. Der Schlüssel wird einmal angezeigt; wir speichern nur einen Fingerabdruck.",
              )}
            </p>
            <button type="button" className="button button-primary" onClick={createKey}>
              {t(language, "Create demo key", "Demo-Schlüssel erstellen")}
            </button>
            {demoKey && (
              <>
                <code className="demo-secret">{demoKey}</code>
                <pre className="demo-code">{`from openai import OpenAI

client = OpenAI(
    base_url="https://rheincompute.de/ai/v1",
    api_key="${demoKey}",
)
answer = client.chat.completions.create(
    model="beispiel-chat",
    messages=[{"role": "user", "content": "Hallo!"}],
)`}</pre>
                <p className="demo-foot">
                  {t(
                    language,
                    "This demo key does not work against the API.",
                    "Dieser Demo-Schlüssel funktioniert nicht an der API.",
                  )}
                </p>
              </>
            )}
          </>
        )}
        {tab === "processing" && (
          <>
            <p className="demo-hint">
              <strong>{project.name}</strong> ·{" "}
              {t(language, "printable overview for your client", "druckbare Übersicht für Ihren Kunden")}
            </p>
            <ol className="demo-path">
              <li>
                <b>{t(language, "Your application", "Ihre Anwendung")}</b>
                <span>
                  {t(
                    language,
                    "sends the request with the project key",
                    "sendet die Anfrage mit dem Projektschlüssel",
                  )}
                </span>
              </li>
              <li>
                <b>RheinCompute · Frankfurt, DE</b>
                <span>
                  {t(language, "checks key, budget and credit", "prüft Schlüssel, Budget und Guthaben")}
                </span>
              </li>
              <li>
                <b>{t(language, "Model provider · EU", "Modellanbieter · EU")}</b>
                <span>
                  {t(language, "named per model, with its DPA", "pro Modell benannt, mit seinem AVV")}
                </span>
              </li>
            </ol>
            <div className="demo-columns">
              <div>
                <h4>{t(language, "Stored", "Gespeichert")}</h4>
                <ul>
                  <li>{t(language, "time, key, model", "Zeitpunkt, Schlüssel, Modell")}</li>
                  <li>{t(language, "token counts and price", "Token-Anzahl und Preis")}</li>
                </ul>
              </div>
              <div>
                <h4>{t(language, "Not stored", "Nicht gespeichert")}</h4>
                <ul>
                  <li>{t(language, "prompts and messages", "Eingaben und Nachrichten")}</li>
                  <li>{t(language, "model outputs", "Antworten des Modells")}</li>
                </ul>
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
