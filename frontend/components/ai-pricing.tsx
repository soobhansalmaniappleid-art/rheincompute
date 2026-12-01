"use client";
import { useResource } from "@/components/portal-ui";
import { useLanguage, t } from "@/lib/i18n";
import type { AiModel } from "@/lib/types";

const euro = (value: string) => `€${Number(value).toFixed(2)}`;

/** Public token prices of the hosted AI API; only models an operator enabled with a sourced cost appear. */
export function AiPricing() {
  const { language } = useLanguage();
  const { data } = useResource<{ base_url: string; models: AiModel[] }>("/public/ai-models");
  const models = data?.models ?? null;
  return (
    <section className="section wrap" aria-labelledby="ai-pricing-title">
      <h2 id="ai-pricing-title">
        {t(language, "AI API: price per million tokens", "KI-API: Preis pro Million Tokens")}
      </h2>
      <p>
        {t(
          language,
          "One OpenAI-compatible endpoint for models run by EU providers, with a key, budget and usage report per end customer. Prepaid, billed per token, no monthly minimum.",
          "Ein OpenAI-kompatibler Endpunkt für Modelle bei EU-Anbietern, mit Schlüssel, Budget und Nutzungsbericht pro Endkunde. Prepaid, Abrechnung pro Token, kein Mindestumsatz.",
        )}
      </p>
      {models && models.length === 0 && (
        <p>
          {t(
            language,
            "No models are published yet. Ask us which models you need and we confirm price and provider.",
            "Es sind noch keine Modelle veröffentlicht. Fragen Sie uns nach den benötigten Modellen; wir bestätigen Preis und Anbieter.",
          )}
        </p>
      )}
      {models && models.length > 0 && (
        <div className="gpu-table-scroll">
          <table className="gpu-table">
            <thead>
              <tr>
                <th scope="col">{t(language, "Model", "Modell")}</th>
                <th scope="col">{t(language, "Processed in", "Verarbeitet in")}</th>
                <th scope="col">{t(language, "Input / 1M tokens", "Eingabe / 1 Mio. Tokens")}</th>
                <th scope="col">{t(language, "Output / 1M tokens", "Ausgabe / 1 Mio. Tokens")}</th>
              </tr>
            </thead>
            <tbody>
              {models.map((model) => (
                <tr key={model.id}>
                  <th scope="row">
                    <code>{model.alias}</code>
                  </th>
                  <td>
                    {model.provider} · {model.country} · {model.region}
                  </td>
                  <td>{euro(model.price_input_eur_per_m)}</td>
                  <td>{model.kind === "chat" ? euro(model.price_output_eur_per_m) : "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
