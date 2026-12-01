"use client";
import { useResource } from "@/components/portal-ui";
import { useLanguage, t } from "@/lib/i18n";

type Bilingual = [string, string];
type GpuClass = { key: string; name: string; architecture: string; memory: string; fit: Bilingual };
type Evidence = { verified: { key: string; verified_since: string }[] };

// Classes the deployment stack is built for. Capacity is sourced per project, never held as inventory.
const CLASSES: GpuClass[] = [
  {
    key: "l4",
    name: "NVIDIA L4",
    architecture: "Ada Lovelace",
    memory: "24 GB",
    fit: [
      "Models up to about 8B parameters at 16-bit, or larger quantized models, at moderate concurrency.",
      "Modelle bis etwa 8 Mrd. Parameter in 16 Bit oder größere quantisierte Modelle bei moderater Parallelität.",
    ],
  },
  {
    key: "l40s",
    name: "NVIDIA L40S",
    architecture: "Ada Lovelace",
    memory: "48 GB",
    fit: [
      "Up to about 13B parameters at 16-bit with room for KV cache; around 30B when quantized to 8-bit.",
      "Bis etwa 13 Mrd. Parameter in 16 Bit mit Reserve für den KV-Cache; etwa 30 Mrd. bei 8-Bit-Quantisierung.",
    ],
  },
  {
    key: "a100",
    name: "NVIDIA A100",
    architecture: "Ampere",
    memory: "40 / 80 GB",
    fit: [
      "About 30B parameters at 16-bit on the 80 GB variant; 70B-class models across multiple GPUs.",
      "Etwa 30 Mrd. Parameter in 16 Bit mit 80 GB; Modelle der 70-Mrd.-Klasse über mehrere GPUs.",
    ],
  },
  {
    key: "h100",
    name: "NVIDIA H100",
    architecture: "Hopper",
    memory: "80 GB",
    fit: [
      "Higher throughput than A100 at the same memory size; 70B-class models across two or more GPUs.",
      "Höherer Durchsatz als A100 bei gleichem Speicher; Modelle der 70-Mrd.-Klasse über zwei oder mehr GPUs.",
    ],
  },
  {
    key: "h200",
    name: "NVIDIA H200",
    architecture: "Hopper",
    memory: "141 GB",
    fit: [
      "70B-class models at 8-bit on a single GPU, with room for long contexts.",
      "Modelle der 70-Mrd.-Klasse in 8 Bit auf einer GPU, mit Reserve für lange Kontexte.",
    ],
  },
];

export function GpuClasses() {
  const { language } = useLanguage();
  // Without evidence (loading or unavailable) every class stays "sourced per project".
  const { data } = useResource<Evidence>("/public/gpu-classes");
  const verified = new Map(data?.verified.map((row) => [row.key, row.verified_since]) ?? []);
  return (
    <section className="section wrap gpu-classes" aria-labelledby="gpu-classes-title">
      <div className="section-heading">
        <div>
          <span className="section-kicker">
            {t(
              language,
              "Supported GPU classes · sourced per project",
              "Unterstützte GPU-Klassen · pro Projekt beschafft",
            )}
          </span>
          <h2 id="gpu-classes-title">
            {t(
              language,
              "NVIDIA data-center GPUs our stack is built for.",
              "NVIDIA-Rechenzentrums-GPUs für unseren Stack.",
            )}
          </h2>
        </div>
        <p>
          {t(
            language,
            "We do not hold GPU inventory. Capacity for each project is sourced from a provider and confirmed with price, region and availability in your proposal.",
            "Wir halten keinen GPU-Bestand. Die Kapazität wird pro Projekt bei einem Provider beschafft und im Angebot mit Preis, Region und Verfügbarkeit bestätigt.",
          )}
        </p>
      </div>
      <div className="gpu-table-scroll">
        <table className="gpu-table">
          <thead>
            <tr>
              <th scope="col">GPU</th>
              <th scope="col">{t(language, "Architecture", "Architektur")}</th>
              <th scope="col">{t(language, "Memory", "Speicher")}</th>
              <th scope="col">{t(language, "Indicative fit", "Richtwert")}</th>
              <th scope="col">{t(language, "Status", "Status")}</th>
            </tr>
          </thead>
          <tbody>
            {CLASSES.map((item) => {
              const since = verified.get(item.key);
              return (
                <tr key={item.key}>
                  <th scope="row">{item.name}</th>
                  <td>{item.architecture}</td>
                  <td>{item.memory}</td>
                  <td>{t(language, ...item.fit)}</td>
                  <td>
                    <span className={since ? "gpu-badge gpu-badge-tested" : "gpu-badge"}>
                      {since
                        ? t(
                            language,
                            `Tested on our stack · since ${since}`,
                            `Auf unserem Stack getestet · seit ${since}`,
                          )
                        : t(language, "Sourced per project", "Pro Projekt beschafft")}
                    </span>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <div className="content-note">
        {t(
          language,
          "Fit is indicative; final sizing depends on model, precision, context length, concurrency and latency targets and is stated in your proposal. “Tested” appears automatically only after a deployment on that GPU class has passed our live inference and HTTPS checks. Blackwell (B200) and other GPUs are assessed on request and listed here only once our stack has been validated on them.",
          "Die Richtwerte sind unverbindlich; die endgültige Dimensionierung hängt von Modell, Präzision, Kontextlänge, Parallelität und Latenzzielen ab und steht in Ihrem Angebot. „Getestet“ erscheint automatisch erst, nachdem eine Bereitstellung auf dieser GPU-Klasse unsere Live-Inferenz- und HTTPS-Prüfungen bestanden hat. Blackwell (B200) und andere GPUs prüfen wir auf Anfrage und führen sie hier erst nach Validierung unseres Stacks auf.",
        )}
      </div>
    </section>
  );
}
