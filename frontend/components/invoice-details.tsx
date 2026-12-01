"use client";
import { useLanguage, t } from "@/lib/i18n";
import type { Invoice } from "@/lib/types";

export function InvoiceDetails({ invoice }: { invoice: Invoice }) {
  const { language } = useLanguage();
  const lines = [
    [t(language, "GPU provider cost", "GPU-Anbieterkosten"), invoice.provider_breakdown_eur.gpu],
    [t(language, "Provider storage", "Speicher beim Anbieter"), invoice.provider_breakdown_eur.storage],
    [t(language, "Provider network", "Netzwerk beim Anbieter"), invoice.provider_breakdown_eur.network],
    [
      t(language, "Other / unclassified provider costs", "Sonstige / nicht zugeordnete Anbieterkosten"),
      invoice.provider_breakdown_eur.other,
    ],
    [t(language, "Additional storage charge", "Zusätzliche Speichergebühr"), invoice.storage_eur],
    [t(language, "Additional network charge", "Zusätzliche Netzwerkgebühr"), invoice.network_eur],
    [t(language, "Management fee", "Verwaltungsgebühr"), invoice.managed_service_eur],
    [t(language, "Setup fee", "Einrichtungsgebühr"), invoice.setup_eur],
    [t(language, "Additional charges", "Zusätzliche Gebühren"), invoice.additional_eur],
  ];
  return (
    <div className="invoice-details">
      <dl>
        {lines.map(([label, amount]) => (
          <div key={label}>
            <dt>{label}</dt>
            <dd>€{amount}</dd>
          </div>
        ))}
        <div className="invoice-total">
          <dt>{t(language, "Customer total (EUR)", "Kundengesamtbetrag (EUR)")}</dt>
          <dd>€{invoice.total_eur}</dd>
        </div>
      </dl>
      {invoice.additional_description && <p>{invoice.additional_description}</p>}
      <small>
        {t(
          language,
          "Provider costs are passed through once. Additional charges are separate. This record does not confirm payment.",
          "Anbieterkosten werden einmal weiterberechnet. Zusätzliche Gebühren sind separat. Dieser Beleg bestätigt keine Zahlung.",
        )}
      </small>
      {invoice.provider_lines.length > 0 && (
        <details>
          <summary>{t(language, "Recorded provider lines", "Erfasste Anbieterpositionen")}</summary>
          <ul>
            {invoice.provider_lines.map((line, index) => (
              <li key={line.charge_id || index}>
                {line.description} — €{line.amount_eur}
              </li>
            ))}
          </ul>
        </details>
      )}
    </div>
  );
}
