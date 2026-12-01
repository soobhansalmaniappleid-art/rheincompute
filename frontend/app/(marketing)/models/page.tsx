import { InfoPage } from "@/components/info-page";
export const metadata = { title: "Model deployment" };
export default function Page() {
  return (
    <InfoPage
      kicker="MODELS / OPEN WEIGHTS"
      title={["Your model. Your dedicated runtime.", "Ihr Modell. Ihre dedizierte Laufzeit."]}
      intro={[
        "We deploy a model selected for your use case and verify its hardware fit before provisioning. Availability depends on licensing, model access, and the required GPU capacity.",
        "Wir wählen ein Modell für Ihren Anwendungsfall und prüfen vor der Bereitstellung die passende Hardware. Verfügbarkeit hängt von Lizenz, Modellzugang und GPU-Kapazität ab.",
      ]}
      cards={[
        {
          title: ["Qwen family", "Qwen-Familie"],
          text: [
            "A candidate for multilingual and general-purpose workloads, subject to model-specific validation.",
            "Ein Kandidat für mehrsprachige und allgemeine Anwendungen, vorbehaltlich modellspezifischer Prüfung.",
          ],
        },
        {
          title: ["Llama family", "Llama-Familie"],
          text: [
            "A candidate open-weight family for enterprise deployments, with license review before use.",
            "Eine mögliche offene Modellfamilie für Unternehmen, mit Lizenzprüfung vor Einsatz.",
          ],
        },
        {
          title: ["DeepSeek family", "DeepSeek-Familie"],
          text: [
            "A candidate for reasoning-oriented workloads where hardware and model terms fit.",
            "Ein Kandidat für Reasoning-Anwendungen, wenn Hardware und Modellbedingungen passen.",
          ],
        },
      ]}
      note={[
        "These are candidate model families, not a promise that every variant fits every GPU or license scenario.",
        "Dies sind mögliche Modellfamilien, keine Zusage, dass jede Variante zu jeder GPU oder Lizenzsituation passt.",
      ]}
    />
  );
}
