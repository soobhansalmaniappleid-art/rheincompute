"use client";
import { LEGAL } from "@/lib/legal";
import { LegalPage } from "./legal-page";

// Describes the system as deployed; update it whenever hosting, logging or processors change.
export function Datenschutz() {
  const controller = `${LEGAL.owner}${LEGAL.tradeName ? ` – ${LEGAL.tradeName}` : ""}, ${LEGAL.street}, ${LEGAL.postalCode} ${LEGAL.city}, ${LEGAL.country}, ${LEGAL.email}, ${LEGAL.phone}`;
  return (
    <LegalPage
      kicker="LEGAL / DATENSCHUTZ"
      title={["Privacy policy", "Datenschutzerklärung"]}
      sections={[
        {
          title: ["1. Controller", "1. Verantwortlicher"],
          body: [controller],
        },
        {
          title: ["2. Hosting and location of processing", "2. Hosting und Ort der Verarbeitung"],
          body: [
            [
              "This website, the customer portal and its database run on Google Cloud (Google Cloud EMEA Limited, Ireland, with Google LLC as sub-processor). The server and its database are located in Frankfurt, Germany (region europe-west3). Google LLC in the USA may have access as a sub-processor; such transfers rely on the EU-US Data Privacy Framework and the EU Standard Contractual Clauses (Art. 45, 46 GDPR).",
              "Diese Website, das Kundenportal und die Datenbank laufen bei Google Cloud (Google Cloud EMEA Limited, Irland, mit Google LLC als Unterauftragsverarbeiter). Server und Datenbank stehen in Frankfurt am Main (Region europe-west3). Google LLC in den USA kann als Unterauftragsverarbeiter Zugriff haben; solche Übermittlungen stützen sich auf das EU-US Data Privacy Framework und die EU-Standardvertragsklauseln (Art. 45, 46 DSGVO).",
            ],
          ],
        },
        {
          title: ["3. Server logs", "3. Server-Protokolle"],
          body: [
            [
              "When you call a page, the application records the IP address, time, requested path and status code in its technical logs to keep the service secure and operable (Art. 6(1)(f) GDPR). The logs rotate automatically after a few megabytes and are not used for profiling.",
              "Beim Aufruf einer Seite protokolliert die Anwendung IP-Adresse, Zeitpunkt, aufgerufenen Pfad und Statuscode in technischen Logs, um den Dienst sicher und funktionsfähig zu halten (Art. 6 Abs. 1 lit. f DSGVO). Die Logs werden nach wenigen Megabyte automatisch überschrieben und nicht für Profile verwendet.",
            ],
          ],
        },
        {
          title: ["4. Customer account", "4. Kundenkonto"],
          body: [
            [
              "For an account we process your name, business email, company name, country and a password hash (never the password itself). A session cookie (rhein_session, HttpOnly, up to 14 days) keeps you signed in; it is technically necessary (§ 25(2) TDDDG). Legal basis: performance of a contract or pre-contractual steps (Art. 6(1)(b) GDPR).",
              "Für ein Konto verarbeiten wir Name, geschäftliche E-Mail, Firmenname, Land und einen Passwort-Hash (nie das Passwort selbst). Ein Sitzungs-Cookie (rhein_session, HttpOnly, bis zu 14 Tage) hält Sie angemeldet; es ist technisch erforderlich (§ 25 Abs. 2 TDDDG). Rechtsgrundlage: Vertrag oder vorvertragliche Maßnahmen (Art. 6 Abs. 1 lit. b DSGVO).",
            ],
            [
              "Your language choice is stored only in your browser (localStorage, rhein_language).",
              "Ihre Sprachwahl wird nur in Ihrem Browser gespeichert (localStorage, rhein_language).",
            ],
          ],
        },
        {
          title: ["5. Quote and support requests", "5. Angebots- und Supportanfragen"],
          body: [
            [
              "Data you enter in the quote or support form is used to answer and fulfil your request (Art. 6(1)(b) GDPR) and kept for as long as the business relationship and statutory retention periods require.",
              "Angaben im Angebots- oder Supportformular verwenden wir zur Bearbeitung und Erfüllung Ihrer Anfrage (Art. 6 Abs. 1 lit. b DSGVO) und speichern sie, solange die Geschäftsbeziehung und gesetzliche Aufbewahrungsfristen es erfordern.",
            ],
          ],
        },
        {
          title: ["6. Payments", "6. Zahlungen"],
          body: [
            [
              "Card top-ups are processed by Stripe Payments Europe, Ltd. (Ireland). Card details go directly to Stripe; we receive only the payment result, amount and your email address. Stripe may process data in the USA. Bank transfers are recorded with their payment reference.",
              "Kartenaufladungen wickelt Stripe Payments Europe, Ltd. (Irland) ab. Kartendaten gehen direkt an Stripe; wir erhalten nur Zahlungsergebnis, Betrag und Ihre E-Mail-Adresse. Stripe kann Daten in den USA verarbeiten. Überweisungen erfassen wir mit ihrer Zahlungsreferenz.",
            ],
          ],
        },
        {
          title: ["6a. System emails", "6a. Systemnachrichten"],
          body: [
            [
              "Confirmation codes, password resets and account notices are sent through Google's email service (Gmail); Google processes your email address and the message for delivery.",
              "Bestätigungscodes, Passwort-Zurücksetzungen und Kontohinweise versenden wir über den E-Mail-Dienst von Google (Gmail); Google verarbeitet Ihre E-Mail-Adresse und die Nachricht zur Zustellung.",
            ],
          ],
        },
        {
          title: ["6b. AI API", "6b. KI-API"],
          body: [
            [
              "Requests to our AI API pass through the server named in section 1 and are forwarded to the model provider shown for each model (provider, country and region are listed in the portal). We do not store prompts, messages, model outputs or embedding inputs. We store the time, key, project, model, token counts, status, duration and price of each request for billing, and delete these records after 400 days.",
              "Anfragen an unsere KI-API laufen über den in Abschnitt 1 genannten Server und werden an den Modellanbieter weitergeleitet, der zu jedem Modell angegeben ist (Anbieter, Land und Region stehen im Portal). Eingaben, Nachrichten, Modellantworten und Embedding-Eingaben speichern wir nicht. Zur Abrechnung speichern wir Zeitpunkt, Schlüssel, Projekt, Modell, Token-Anzahl, Status, Dauer und Preis jeder Anfrage und löschen diese Einträge nach 400 Tagen.",
            ],
          ],
        },
        {
          title: ["7. No tracking", "7. Kein Tracking"],
          body: [
            [
              "We use no analytics, advertising or tracking tools. Fonts and all page resources are served from our own server; no third-party content is loaded when you visit the website.",
              "Wir setzen keine Analyse-, Werbe- oder Tracking-Werkzeuge ein. Schriften und alle Seitenressourcen kommen von unserem eigenen Server; beim Besuch werden keine Inhalte Dritter geladen.",
            ],
          ],
        },
        {
          title: ["8. Backups", "8. Datensicherung"],
          body: [
            [
              "The database is backed up daily in encrypted form and kept for 14 days; daily disk snapshots of the server are kept for 7 days in the same Google Cloud region.",
              "Die Datenbank wird täglich verschlüsselt gesichert und 14 Tage aufbewahrt; tägliche Snapshots der Serverfestplatte werden 7 Tage in derselben Google-Cloud-Region aufbewahrt.",
            ],
          ],
        },
        {
          title: ["9. Customer workloads", "9. Kunden-Workloads"],
          body: [
            [
              "Data that customers send to their own models on GPU infrastructure is processed on their behalf under a separate data processing agreement (Art. 28 GDPR).",
              "Daten, die Kunden an ihre eigenen Modelle auf GPU-Infrastruktur senden, verarbeiten wir in ihrem Auftrag auf Grundlage eines gesonderten Auftragsverarbeitungsvertrags (Art. 28 DSGVO).",
            ],
          ],
        },
        {
          title: ["10. Your rights", "10. Ihre Rechte"],
          body: [
            [
              "You have the right to access, rectification, erasure, restriction of processing, data portability and objection (Art. 15–21 GDPR). Contact us at the address above.",
              "Sie haben das Recht auf Auskunft, Berichtigung, Löschung, Einschränkung der Verarbeitung, Datenübertragbarkeit und Widerspruch (Art. 15–21 DSGVO). Wenden Sie sich dazu an die oben genannte Adresse.",
            ],
            [
              `You may lodge a complaint with a supervisory authority, for example: ${LEGAL.supervisoryAuthority}.`,
              `Sie können sich bei einer Aufsichtsbehörde beschweren, zum Beispiel: ${LEGAL.supervisoryAuthority}.`,
            ],
          ],
        },
      ]}
    />
  );
}
