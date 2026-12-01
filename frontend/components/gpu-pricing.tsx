"use client";
import { useResource } from "@/components/portal-ui";
import { useLanguage, t } from "@/lib/i18n";

type Row = {
  gpu: string;
  vram_gb: number;
  region: string;
  provider_cost_eur_hour: string;
  rheincompute_fee_eur_hour: string;
  price_eur_hour: string;
};

const euro = (value: string) => `€${Number(value).toFixed(2)}`;

/** Public breakdown of what a GPU hour costs; rows exist only for offers published with a breakdown. */
export function GpuPricing() {
  const { language } = useLanguage();
  const { data } = useResource<Row[]>("/public/gpu-pricing");
  return (
    <section className="section wrap" aria-labelledby="gpu-pricing-title">
      <h2 id="gpu-pricing-title">
        {t(language, "GPU hourly prices, itemized", "GPU-Stundenpreise, aufgeschlüsselt")}
      </h2>
      <p>
        {t(
          language,
          "The provider's price is passed through at cost; our fee is shown on its own line. Billed per second while the server runs.",
          "Der Preis des Providers wird zum Selbstkostenpreis weitergegeben; unsere Gebühr steht in einer eigenen Zeile. Abrechnung sekundengenau, solange der Server läuft.",
        )}
      </p>
      {data && data.length === 0 && (
        <p>
          {t(
            language,
            "No GPU prices are published yet. Request a proposal and we confirm the exact price, region and availability.",
            "Es sind noch keine GPU-Preise veröffentlicht. Fordern Sie ein Angebot an; wir bestätigen Preis, Region und Verfügbarkeit.",
          )}
        </p>
      )}
      {data && data.length > 0 && (
        <div className="gpu-table-scroll">
          <table className="gpu-table">
            <thead>
              <tr>
                <th scope="col">GPU</th>
                <th scope="col">{t(language, "Region", "Region")}</th>
                <th scope="col">{t(language, "Provider cost / h", "Provider-Kosten / h")}</th>
                <th scope="col">{t(language, "RheinCompute fee / h", "RheinCompute-Gebühr / h")}</th>
                <th scope="col">{t(language, "Price / h", "Preis / h")}</th>
              </tr>
            </thead>
            <tbody>
              {data.map((row) => (
                <tr key={`${row.gpu}-${row.region}-${row.price_eur_hour}`}>
                  <th scope="row">
                    {row.gpu} · {row.vram_gb} GB
                  </th>
                  <td>{row.region}</td>
                  <td>{euro(row.provider_cost_eur_hour)}</td>
                  <td>{euro(row.rheincompute_fee_eur_hour)}</td>
                  <td>
                    <strong>{euro(row.price_eur_hour)}</strong>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
