import { GpuClasses } from "@/components/gpu-classes";
import { InfoPage } from "@/components/info-page";
import { STATIC_SITE } from "@/lib/site";
export const metadata = { title: "GPU infrastructure" };
export default function Page() {
  return (
    <>
      <InfoPage
        kicker="INFRASTRUCTURE / DEDICATED GPU"
        title={["Compute chosen for your workload.", "Rechenleistung passend zu Ihrer Anwendung."]}
        intro={[
          "Each customer deployment starts with its own GPU server. We size capacity against the model, expected demand, and data location.",
          "Jede Kundenbereitstellung beginnt mit einem eigenen GPU-Server. Wir dimensionieren ihn nach Modell, Nachfrage und Datenstandort.",
        ]}
        cards={[
          {
            title: ["Dedicated GPU node", "Dedizierter GPU-Node"],
            text: [
              "One customer per GPU server in the initial architecture. Shared API keys do not substitute for infrastructure isolation.",
              "Ein Kunde pro GPU-Server in der ersten Architektur. Getrennte API-Schlüssel ersetzen keine Infrastrukturtrennung.",
            ],
          },
          {
            title: ["Inference runtime", "Inference-Laufzeit"],
            text: [
              "vLLM loads the selected model, manages batching and KV cache, and exposes an OpenAI-compatible endpoint behind the gateway.",
              "vLLM lädt das Modell, verwaltet Batching und KV-Cache und bietet einen OpenAI-kompatiblen Endpunkt hinter dem Gateway.",
            ],
          },
          {
            title: ["Persistent storage", "Persistenter Speicher"],
            text: [
              "Model weights, caches, gateway data, and operational records use persistent storage with planned backup paths.",
              "Modellgewichte, Caches, Gateway-Daten und Betriebsdaten nutzen persistenten Speicher mit geplanten Backups.",
            ],
          },
          {
            title: ["Private control plane", "Private Steuerungsebene"],
            text: [
              "The management application is separate from customer GPU nodes. Operational connectivity is designed for private networking.",
              "Die Verwaltungsanwendung ist von Kunden-GPU-Nodes getrennt. Operative Verbindungen sind für private Netzwerke ausgelegt.",
            ],
          },
          {
            title: ["Deployment boundary", "Bereitstellungsgrenze"],
            text: [
              "Inference and gateway ports stay internal. Only the public TLS endpoint is exposed to customer applications.",
              "Inference- und Gateway-Ports bleiben intern. Nur der öffentliche TLS-Endpunkt ist für Kundenanwendungen erreichbar.",
            ],
          },
          {
            title: ["Capacity planning", "Kapazitätsplanung"],
            text: [
              "GPU choice considers weights, KV cache, runtime overhead, concurrency, and target latency.",
              "Die GPU-Auswahl berücksichtigt Modellgewichte, KV-Cache, Laufzeitaufwand, Parallelität und gewünschte Latenz.",
            ],
          },
        ]}
        note={[
          "A single GPU node is not high availability. Redundancy and failover are scoped separately when the required service level calls for them.",
          "Ein einzelner GPU-Node bietet keine Hochverfügbarkeit. Redundanz und Failover werden bei entsprechendem Service-Level separat geplant.",
        ]}
      />
      {!STATIC_SITE && <GpuClasses />}
    </>
  );
}
