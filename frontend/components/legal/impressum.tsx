"use client";
import { LEGAL } from "@/lib/legal";
import { LegalPage } from "./legal-page";

export function Impressum() {
  const address = [LEGAL.street, `${LEGAL.postalCode} ${LEGAL.city}`, LEGAL.country].join(", ");
  return (
    <LegalPage
      kicker="LEGAL / IMPRESSUM"
      title={["Legal notice", "Impressum"]}
      sections={[
        {
          title: ["Information according to § 5 DDG", "Angaben gemäß § 5 DDG"],
          body: [`${LEGAL.owner}${LEGAL.tradeName ? ` – ${LEGAL.tradeName}` : ""}`, address],
        },
        {
          title: ["Contact", "Kontakt"],
          body: [`E-Mail: ${LEGAL.email}`, `Telefon: ${LEGAL.phone}`],
        },
        {
          title: ["Tax", "Steuern"],
          body: [
            LEGAL.vatId
              ? `Umsatzsteuer-Identifikationsnummer gemäß § 27a UStG: ${LEGAL.vatId}`
              : `Steuernummer: ${LEGAL.taxNumber}`,
            ...(LEGAL.smallBusiness
              ? [
                  [
                    "Small business under § 19 UStG: no VAT is charged.",
                    "Kleinunternehmer gemäß § 19 UStG: Es wird keine Umsatzsteuer berechnet.",
                  ] as [string, string],
                ]
              : []),
          ],
        },
        {
          title: ["Responsible for content", "Verantwortlich für den Inhalt"],
          body: [`${LEGAL.owner}, ${address}`],
        },
        {
          title: ["Consumer dispute resolution", "Verbraucherstreitbeilegung"],
          body: [
            [
              "We are neither willing nor obliged to take part in dispute resolution proceedings before a consumer arbitration board.",
              "Wir sind nicht bereit oder verpflichtet, an Streitbeilegungsverfahren vor einer Verbraucherschlichtungsstelle teilzunehmen.",
            ],
          ],
        },
      ]}
    />
  );
}
