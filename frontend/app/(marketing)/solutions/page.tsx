import { InfoPage } from "@/components/info-page";
export const metadata = { title: "AI workloads and existing infrastructure" };
export default function Page() {
  return (
    <InfoPage
      kicker="SOLUTIONS / ENGINEERING REVIEW"
      title={["Your workload. Your deployment boundary.", "Ihr Workload. Ihre Infrastrukturgrenze."]}
      intro={[
        "Request dedicated inference or an assessment of existing cloud, on-premise and hybrid infrastructure. We confirm feasibility, access, scope and costs before provisioning.",
        "Fragen Sie dedizierte Inferenz oder eine Prüfung bestehender Cloud-, lokaler und hybrider Infrastruktur an. Machbarkeit, Zugang, Umfang und Kosten werden vor der Bereitstellung bestätigt.",
      ]}
      cards={[
        {
          title: ["Managed inference", "Betreute Inferenz"],
          text: [
            "The implemented deployment workflow uses vLLM and LiteLLM, bounded API keys and private management access. Hardware and model compatibility must pass live checks.",
            "Der implementierte Bereitstellungsablauf nutzt vLLM und LiteLLM, begrenzte API-Schlüssel und privaten Verwaltungszugang. Hardware- und Modellkompatibilität benötigen Live-Prüfungen.",
          ],
        },
        {
          title: ["Bring your existing GPU", "Bestehende GPU weiterverwenden"],
          text: [
            "Submit your current provider, hardware and access constraints for an operational takeover assessment. Existing infrastructure is not modified merely by submitting the request.",
            "Reichen Sie Anbieter, Hardware und Zugangsvorgaben zur Prüfung einer Betriebsübernahme ein. Das Absenden verändert keine bestehende Infrastruktur.",
          ],
        },
        {
          title: ["On-premise and hybrid", "Lokal und hybrid"],
          text: [
            "Request private connectivity, data-location and responsibility planning. Site readiness, VPN access and a migration/rollback plan need review before a deployment is approved.",
            "Fragen Sie private Verbindungen, Datenstandorte und Verantwortlichkeiten an. Standort, VPN-Zugang sowie Migrations- und Rückfallplan werden vor Freigabe geprüft.",
          ],
        },
        {
          title: ["Training and fine-tuning assessment", "Prüfung von Training und Fine-Tuning"],
          text: [
            "We can collect dataset, compute and storage requirements for engineering review. Training execution and fine-tuning jobs are not automated in the current deployment engine.",
            "Datensatz-, Rechen- und Speicheranforderungen können zur technischen Prüfung eingereicht werden. Training und Fine-Tuning sind im aktuellen Bereitstellungsdienst nicht automatisiert.",
          ],
        },
        {
          title: ["Image and batch workloads", "Bild- und Batch-Workloads"],
          text: [
            "Submit image generation, custom runtime and batch requirements for a scoped proposal. These requests do not create a serverless container or promise a supported runtime.",
            "Reichen Sie Anforderungen für Bilderzeugung, eigene Laufzeiten und Batch-Verarbeitung ein. Eine Anfrage erstellt keinen Serverless-Container und garantiert keine Laufzeitunterstützung.",
          ],
        },
        {
          title: ["Operations and support coverage", "Betrieb und Supportumfang"],
          text: [
            "Define monitoring, patch windows, backups and incident escalation in the service scope. Around-the-clock human response is supplied only when explicitly agreed and staffed.",
            "Monitoring, Wartungsfenster, Backups und Eskalation werden im Serviceumfang festgelegt. Menschliche Reaktion rund um die Uhr setzt eine ausdrückliche Vereinbarung und Besetzung voraus.",
          ],
        },
      ]}
    />
  );
}
