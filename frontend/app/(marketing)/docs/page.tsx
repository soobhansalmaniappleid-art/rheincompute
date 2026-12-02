"use client";
import Link from "next/link";
import { useLanguage, t } from "@/lib/i18n";
import { SOURCE_URL, STATIC_SITE } from "@/lib/site";

export default function Page() {
  const { language } = useLanguage();
  return (
    <section className="section wrap">
      <span className="section-kicker">DEVELOPERS / DEDICATED API</span>
      <h1>{t(language, "Connect to your deployed model", "Mit Ihrem bereitgestellten Modell verbinden")}</h1>
      <p>
        {t(
          language,
          "Open your customer portal, confirm a running deployment and create a bounded API key. Copy the actual API base URL from Infrastructure. Keep the secret outside your source code.",
          "Öffnen Sie das Kundenportal, prüfen Sie eine laufende Bereitstellung und erstellen Sie einen begrenzten API-Schlüssel. Kopieren Sie die tatsächliche API-Basis-URL unter Infrastruktur. Bewahren Sie den Schlüssel außerhalb des Quellcodes auf.",
        )}
      </p>
      <pre className="panel" style={{ overflowX: "auto" }}>
        <code>{`# Set these locally from your actual deployment; never commit a key.
# RHEIN_API_BASE_URL includes /v1 and must use HTTPS.
curl --fail-with-body "$RHEIN_API_BASE_URL/chat/completions" \\
  -H "Authorization: Bearer $RHEIN_API_KEY" \\
  -H "Content-Type: application/json" \\
  -d '{"model":"customer-model","messages":[{"role":"user","content":"Hello"}],"max_tokens":128}'`}</code>
      </pre>
      <p>
        {t(
          language,
          "401: check your key. 429: inspect its rate/token limits and budget. Unavailable service: check deployment status and contact support. A model response is never simulated by this portal.",
          "401: Schlüssel prüfen. 429: Anfrage-/Tokenlimits und Budget prüfen. Dienst nicht verfügbar: Bereitstellungsstatus prüfen und Support kontaktieren. Das Portal simuliert keine Modellantwort.",
        )}
      </p>
      {STATIC_SITE ? (
        SOURCE_URL && (
          <a className="button button-primary" href={SOURCE_URL} rel="noreferrer" target="_blank">
            {t(language, "Source code and docs on GitHub", "Quellcode und Doku auf GitHub")} ↗
          </a>
        )
      ) : (
        <>
          <Link className="button button-primary" href="/dashboard/playground">
            {t(language, "Open model playground", "Modell im Portal testen")} ↗
          </Link>
          <Link className="button button-outline" href="/dashboard/support">
            {t(language, "Get support", "Support anfragen")}
          </Link>
        </>
      )}
    </section>
  );
}
