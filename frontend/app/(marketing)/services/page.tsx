import { InfoPage } from "@/components/info-page";
export const metadata = { title: "Managed AI services" };
export default function Page() {
  return (
    <InfoPage
      kicker="SERVICES / MANAGED OPERATIONS"
      title={["Infrastructure that works as one system.", "Infrastruktur, die als ein System funktioniert."]}
      intro={[
        "We design, deploy, and operate dedicated AI infrastructure from GPU selection to secure API delivery.",
        "Wir planen, implementieren und betreiben dedizierte KI-Infrastruktur von der GPU-Auswahl bis zur sicheren API.",
      ]}
      cards={[
        {
          title: ["GPU infrastructure", "GPU-Infrastruktur"],
          text: [
            "Dedicated nodes matched to your model, context length, concurrency, and region requirements.",
            "Dedizierte Nodes passend zu Modell, Kontextlänge, gleichzeitiger Nutzung und Region.",
          ],
        },
        {
          title: ["Model deployment", "Modellbereitstellung"],
          text: [
            "Open-weight models served with vLLM and delivered through a managed LiteLLM gateway.",
            "Offene Modelle mit vLLM bereitgestellt und über ein verwaltetes LiteLLM-Gateway ausgeliefert.",
          ],
        },
        {
          title: ["Secure API access", "Sicherer API-Zugang"],
          text: [
            "TLS, controlled gateway access, dedicated customer environments, and private management paths.",
            "TLS, kontrollierter Gateway-Zugang, dedizierte Kundenumgebungen und private Verwaltungswege.",
          ],
        },
        {
          title: ["Monitoring and response", "Monitoring und Reaktion"],
          text: [
            "GPU, service, and host telemetry with incident handling as part of ongoing operations.",
            "GPU-, Dienst- und Host-Telemetrie mit Störungsbearbeitung im laufenden Betrieb.",
          ],
        },
        {
          title: ["Cost visibility", "Kostentransparenz"],
          text: [
            "Provider costs and RheinCompute management fees stay separate in every proposal and invoice.",
            "Provider-Kosten und RheinCompute-Betreuungsgebühren bleiben in Angeboten und Rechnungen getrennt.",
          ],
        },
        {
          title: ["Existing GPU and hybrid assessment", "Prüfung bestehender GPU- und Hybrid-Infrastruktur"],
          text: [
            "Bring your current provider or on-premise GPU. We collect hardware, private-access and migration requirements before agreeing a takeover scope.",
            "Nutzen Sie Ihren bestehenden Anbieter oder Ihre lokale GPU. Hardware, privater Zugang und Migrationsanforderungen werden vor einer Betriebsübernahme erfasst.",
          ],
        },
        {
          title: ["Change management", "Änderungsmanagement"],
          text: [
            "Model updates, capacity changes, and operational actions are reviewed and recorded.",
            "Modellupdates, Kapazitätsänderungen und operative Maßnahmen werden geprüft und dokumentiert.",
          ],
        },
      ]}
    />
  );
}
