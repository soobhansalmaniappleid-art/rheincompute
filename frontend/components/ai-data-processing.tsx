"use client";
import { Printer } from "lucide-react";
import { useResource } from "@/components/portal-ui";
import { Tr, useT } from "@/components/tr";
import { LEGAL, legalConfigured } from "@/lib/legal";
import { useLanguage } from "@/lib/i18n";
import type { AiDataProcessing } from "@/lib/types";

// EU member states and the EEA, where the GDPR applies without a transfer mechanism.
const EEA = new Set(
  "AT BE BG HR CY CZ DK EE FI FR DE GR HU IE IT LV LT LU MT NL PL PT RO SK SI ES SE IS LI NO".split(" "),
);

/**
 * The facts an agency needs for its customer's records of processing (Art. 30 GDPR).
 * Every line comes from configuration; nothing here is a legal opinion.
 */
export function DataProcessing({ projectId }: { projectId: string }) {
  const tr = useT();
  const { language } = useLanguage();
  const { data, error } = useResource<AiDataProcessing>(`/customer/ai/projects/${projectId}/data-processing`);
  if (error)
    return (
      <p className="form-message form-error" role="alert">
        {error}
      </p>
    );
  if (!data)
    return (
      <p role="status">
        <Tr>Loading…</Tr>
      </p>
    );
  const outside = [
    ...(EEA.has(data.control_plane.country) ? [] : [data.control_plane.location]),
    ...data.providers.filter((item) => !EEA.has(item.country)).map((item) => item.name),
  ];
  return (
    <article className="panel processing-document">
      <div className="form-links no-print">
        <button type="button" className="button button-outline" onClick={() => window.print()}>
          <Printer size={15} aria-hidden /> <Tr>Print or save as PDF</Tr>
        </button>
      </div>
      <h2>
        <Tr>Data-processing overview</Tr>
      </h2>
      <p>
        <Tr>Project</Tr>: <strong>{data.project}</strong> · <Tr>Generated</Tr>:{" "}
        {new Date(data.generated_at).toLocaleString(language)}
      </p>
      {!legalConfigured() && (
        <p className="form-message form-error" role="alert">
          <Tr>
            Our operator details are not published yet. Do not hand this overview to your customer until they
            are.
          </Tr>
        </p>
      )}
      {outside.length > 0 && (
        <p className="form-message form-error" role="alert">
          <Tr>Requests currently pass through places outside the EU/EEA:</Tr> {outside.join(", ")}.{" "}
          <Tr>Do not send personal data until this is resolved or covered by a transfer mechanism.</Tr>
        </p>
      )}
      <h3>
        <Tr>Processor</Tr>
      </h3>
      <p>
        {legalConfigured()
          ? [
              LEGAL.tradeName,
              LEGAL.owner,
              LEGAL.street,
              `${LEGAL.postalCode} ${LEGAL.city}`,
              LEGAL.country,
              LEGAL.email,
            ]
              .filter(Boolean)
              .join(", ")
          : tr("Not published yet")}
      </p>
      <h3>
        <Tr>Path of a request</Tr>
      </h3>
      <ol>
        <li>
          <Tr>Your application sends the request to the RheinCompute API.</Tr>
        </li>
        <li>
          <Tr>RheinCompute checks the key, budget and credit:</Tr> {data.control_plane.location}
        </li>
        <li>
          <Tr>The request is forwarded to the model provider, which generates the answer.</Tr>
        </li>
      </ol>
      <h3>
        <Tr>Sub-processors (model providers)</Tr>
      </h3>
      {data.providers.length === 0 ? (
        <p>
          <Tr>No model provider is active.</Tr>
        </p>
      ) : (
        <table className="processing-table">
          <thead>
            <tr>
              <th>{tr("Provider")}</th>
              <th>{tr("Location")}</th>
              <th>{tr("Data processing agreement")}</th>
              <th>{tr("Used in the last 90 days")}</th>
            </tr>
          </thead>
          <tbody>
            {data.providers.map((item) => (
              <tr key={item.name}>
                <td>{item.name}</td>
                <td>
                  {item.country} · {item.region}
                </td>
                <td>
                  {item.dpa_url ? (
                    <a href={item.dpa_url} rel="noreferrer" target="_blank">
                      {item.dpa_url}
                    </a>
                  ) : (
                    tr("Not linked")
                  )}
                </td>
                <td>{tr(item.used_last_90_days ? "Yes" : "No")}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <h3>
        <Tr>What RheinCompute stores</Tr>
      </h3>
      <ul>
        {data.stored.map((item) => (
          <li key={item}>{tr(item)}</li>
        ))}
      </ul>
      <p>
        <Tr>Kept for</Tr> {data.retention_days} <Tr>days, then deleted.</Tr>
      </p>
      <h3>
        <Tr>What RheinCompute does not store</Tr>
      </h3>
      <ul>
        {data.not_stored.map((item) => (
          <li key={item}>{tr(item)}</li>
        ))}
      </ul>
      <p className="form-message">
        <Tr>
          The model provider processes the content under its own terms; its retention is stated in the linked
          agreement. This overview lists facts from our configuration and is not legal advice.
        </Tr>
      </p>
    </article>
  );
}
