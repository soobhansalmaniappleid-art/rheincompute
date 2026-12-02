import { InfoPage } from "@/components/info-page";
import { AiPricing } from "@/components/ai-pricing";
import { GpuPricing } from "@/components/gpu-pricing";
import { ServiceCatalog } from "@/components/service-catalog";
import { StaticContact } from "@/components/static-contact";
import { STATIC_SITE } from "@/lib/site";
export const metadata = { title: "Pricing" };
export default function Page() {
  return (
    <>
      <InfoPage
        kicker="PRICING / TAILORED PROPOSALS"
        title={["Clear costs, scoped to reality.", "Klare Kosten, passend zum Bedarf."]}
        intro={[
          "Infrastructure needs vary by model, GPU, region, availability, and support. We prepare a tailored proposal with transparent cost components.",
          "Der Infrastrukturbedarf variiert je nach Modell, GPU, Region, Verfügbarkeit und Support. Wir erstellen ein individuelles Angebot mit transparenten Kostenbestandteilen.",
        ]}
        cards={[
          {
            title: ["Provider capacity", "Provider-Kapazität"],
            text: [
              "The GPU server, storage, and network costs charged by the infrastructure provider are shown separately.",
              "GPU-Server, Speicher und Netzwerk des Infrastrukturproviders werden getrennt ausgewiesen.",
            ],
          },
          {
            title: ["Setup and deployment", "Einrichtung und Bereitstellung"],
            text: [
              "One-time architecture, installation, gateway, model deployment, and handover work are scoped up front.",
              "Einmalige Planung, Installation, Gateway, Modellbereitstellung und Übergabe werden vorab definiert.",
            ],
          },
          {
            title: ["Managed operations", "Betreuter Betrieb"],
            text: [
              "Ongoing monitoring, maintenance, incident response, and agreed support are priced as a separate service.",
              "Laufendes Monitoring, Wartung, Störungsbearbeitung und vereinbarter Support werden separat berechnet.",
            ],
          },
        ]}
        note={[
          "No fixed GPU price or uptime guarantee is displayed before hardware availability and contract terms are confirmed.",
          "Feste GPU-Preise oder Verfügbarkeitsgarantien werden erst nach Bestätigung von Hardware und Vertragsbedingungen genannt.",
        ]}
        cta={["Get a tailored proposal", "Individuelles Angebot anfordern"]}
      />
      {STATIC_SITE ? (
        <div className="wrap">
          <StaticContact subject="Preisanfrage" />
        </div>
      ) : (
        <>
          <AiPricing />
          <GpuPricing />
          <ServiceCatalog />
        </>
      )}
    </>
  );
}
