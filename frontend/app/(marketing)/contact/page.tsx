import { InfoPage } from "@/components/info-page";
export const metadata = { title: "Contact" };
export default function Page() {
  return (
    <InfoPage
      kicker="CONTACT / START A CONVERSATION"
      title={["Let's understand your workload.", "Lassen Sie uns Ihre Anwendung verstehen."]}
      intro={[
        "Tell us about the model you want to run, your users, and your infrastructure requirements. Your request goes directly into our operations queue.",
        "Beschreiben Sie Ihr Modell, Ihre Nutzer und Infrastruktur-Anforderungen. Ihre Anfrage geht direkt in unsere operative Bearbeitung.",
      ]}
      cards={[
        {
          title: ["Requirements review", "Anforderungsprüfung"],
          text: [
            "We examine the use case, model, region, security, and capacity requirements.",
            "Wir prüfen Anwendungsfall, Modell, Region, Sicherheit und Kapazität.",
          ],
        },
        {
          title: ["Architecture proposal", "Architekturvorschlag"],
          text: [
            "We identify a suitable dedicated GPU setup and the operating scope.",
            "Wir bestimmen eine passende dedizierte GPU-Umgebung und den Betriebsumfang.",
          ],
        },
        {
          title: ["Clear next steps", "Klare nächste Schritte"],
          text: [
            "You receive a proposal with separated provider and managed-service costs.",
            "Sie erhalten ein Angebot mit getrennten Provider- und Servicekosten.",
          ],
        },
      ]}
      cta={["Send an infrastructure request", "Infrastrukturanfrage senden"]}
    />
  );
}
