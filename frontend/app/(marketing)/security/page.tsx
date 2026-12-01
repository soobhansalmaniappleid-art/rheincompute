import { InfoPage } from "@/components/info-page";
export const metadata = { title: "Security and data location" };
export default function Page() {
  return (
    <InfoPage
      kicker="SECURITY / CONTROL"
      title={["Security begins with boundaries.", "Sicherheit beginnt mit klaren Grenzen."]}
      intro={[
        "We design dedicated deployments with private internal services and controlled public API access. Data residency and retention are assessed for each customer contract.",
        "Wir planen dedizierte Bereitstellungen mit privaten internen Diensten und kontrolliertem öffentlichen API-Zugang. Datenstandort und Aufbewahrung werden je Vertrag geprüft.",
      ]}
      cards={[
        {
          title: ["Dedicated environments", "Dedizierte Umgebungen"],
          text: [
            "The initial deployment pattern assigns a separate GPU server to each customer.",
            "Das erste Bereitstellungsmuster weist jedem Kunden einen eigenen GPU-Server zu.",
          ],
        },
        {
          title: ["TLS at the edge", "TLS am Eingang"],
          text: [
            "Caddy terminates HTTPS for the customer API while model and gateway services remain on internal networks.",
            "Caddy terminiert HTTPS für die Kunden-API, während Modell- und Gateway-Dienste in internen Netzwerken bleiben.",
          ],
        },
        {
          title: ["Private operations", "Privater Betrieb"],
          text: [
            "Operational access is scoped to authorized administrators and private connectivity to GPU nodes.",
            "Operativer Zugriff ist auf berechtigte Administratoren und private Verbindungen zu GPU-Nodes begrenzt.",
          ],
        },
        {
          title: ["Region review", "Regionsprüfung"],
          text: [
            "Compute, backups, logs, support access, and subcontractors all matter when EU residency is required.",
            "Rechenleistung, Backups, Logs, Support-Zugriffe und Unterauftragnehmer zählen bei EU-Datenstandortanforderungen.",
          ],
        },
      ]}
      note={[
        "Specific compliance, zero-retention, and availability commitments are defined only after the deployment and contract are reviewed.",
        "Konkrete Zusagen zu Compliance, Aufbewahrung und Verfügbarkeit werden erst nach Prüfung von Bereitstellung und Vertrag festgelegt.",
      ]}
    />
  );
}
