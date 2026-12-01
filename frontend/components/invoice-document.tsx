"use client";
import { useLanguage, t } from "@/lib/i18n";
import { LEGAL, legalConfigured } from "@/lib/legal";
import type { Invoice } from "@/lib/types";

const money = (value: string | number) =>
  new Intl.NumberFormat("de-DE", { style: "currency", currency: "EUR" }).format(Number(value));

/** Printable invoice with the fields §14 UStG requires; the seller comes from lib/legal.ts. */
export function InvoiceDocument({ invoice }: { invoice: Invoice }) {
  const { language } = useLanguage();
  if (!invoice.invoice_number || !invoice.recipient || !invoice.issued_at)
    return (
      <p className="form-message">
        {t(language, "This invoice has not been issued.", "Diese Rechnung wurde nicht ausgestellt.")}
      </p>
    );
  if (!legalConfigured())
    return (
      <p className="form-message">
        {t(
          language,
          "The invoice document becomes available once the seller's legal details are configured.",
          "Das Rechnungsdokument ist verfügbar, sobald die rechtlichen Angaben des Verkäufers hinterlegt sind.",
        )}
      </p>
    );
  const [year, month] = invoice.period.split("-").map(Number);
  const serviceEnd = new Date(Date.UTC(year, month, 0));
  const lines: [string, string, string][] = [
    [t(language, "Managed operations", "Betreuung und Betrieb"), invoice.managed_service_eur, ""],
    [
      t(language, "GPU provider costs (passed through)", "GPU-Providerkosten (Weiterberechnung)"),
      invoice.provider_cost_eur,
      "",
    ],
    [t(language, "Storage", "Speicher"), invoice.storage_eur, ""],
    [t(language, "Network", "Netzwerk"), invoice.network_eur, ""],
    [t(language, "One-time setup", "Einmalige Einrichtung"), invoice.setup_eur, ""],
    [
      t(language, "Additional charge", "Zusätzliche Leistung"),
      invoice.additional_eur,
      invoice.additional_description,
    ],
  ];
  const recipient = invoice.recipient;
  return (
    <article className="invoice-document">
      <header>
        <div>
          <strong>{LEGAL.tradeName || LEGAL.owner}</strong>
          <div>{LEGAL.owner}</div>
          <div>{LEGAL.street}</div>
          <div>
            {LEGAL.postalCode} {LEGAL.city}
          </div>
          <div>{LEGAL.email}</div>
        </div>
        <dl>
          <div>
            <dt>{t(language, "Invoice number", "Rechnungsnummer")}</dt>
            <dd>{invoice.invoice_number}</dd>
          </div>
          <div>
            <dt>{t(language, "Invoice date", "Rechnungsdatum")}</dt>
            <dd>{new Date(invoice.issued_at).toLocaleDateString("de-DE")}</dd>
          </div>
          <div>
            <dt>{t(language, "Service period", "Leistungszeitraum")}</dt>
            <dd>
              01.{String(month).padStart(2, "0")}.{year} –{" "}
              {serviceEnd.toLocaleDateString("de-DE", { timeZone: "UTC" })}
            </dd>
          </div>
          <div>
            <dt>{LEGAL.vatId ? "USt-IdNr." : t(language, "Tax number", "Steuernummer")}</dt>
            <dd>{LEGAL.vatId || LEGAL.taxNumber}</dd>
          </div>
        </dl>
      </header>
      <address>
        <strong>{recipient.name}</strong>
        <div>{recipient.street}</div>
        <div>
          {recipient.postal_code} {recipient.city}
        </div>
        {recipient.country && <div>{recipient.country}</div>}
        {recipient.vat_id && <div>USt-IdNr.: {recipient.vat_id}</div>}
      </address>
      <h1>{t(language, "Invoice", "Rechnung")}</h1>
      <table>
        <thead>
          <tr>
            <th>{t(language, "Description", "Beschreibung")}</th>
            <th className="rt-end">{t(language, "Net", "Netto")}</th>
          </tr>
        </thead>
        <tbody>
          {lines
            .filter(([, amount]) => Number(amount) !== 0)
            .map(([label, amount, detail]) => (
              <tr key={label}>
                <td>
                  {label}
                  {detail && <small>{detail}</small>}
                </td>
                <td className="rt-end">{money(amount)}</td>
              </tr>
            ))}
        </tbody>
        <tfoot>
          <tr>
            <td>{t(language, "Net total", "Nettobetrag")}</td>
            <td className="rt-end">{money(invoice.net_eur)}</td>
          </tr>
          <tr>
            <td>
              {t(language, "VAT", "Umsatzsteuer")} {Number(invoice.vat_rate)} %
            </td>
            <td className="rt-end">{money(invoice.vat_eur)}</td>
          </tr>
          <tr className="invoice-gross">
            <td>{t(language, "Total", "Gesamtbetrag")}</td>
            <td className="rt-end">{money(invoice.gross_eur)}</td>
          </tr>
        </tfoot>
      </table>
      {Number(invoice.vat_rate) === 0 && (
        <p>
          {t(
            language,
            "No VAT is charged under § 19 UStG (small business).",
            "Gemäß § 19 UStG wird keine Umsatzsteuer berechnet.",
          )}
        </p>
      )}
    </article>
  );
}
