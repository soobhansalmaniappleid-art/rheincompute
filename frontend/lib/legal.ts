/**
 * Operator details for Impressum (§5 DDG) and Datenschutz (Art. 13 GDPR).
 * Fill every required field with the registered business's real data; until then
 * the legal pages return 404 and their footer links stay hidden.
 */
export type LegalDetails = {
  owner: string | null; // full name of the Gewerbe owner
  tradeName: string | null; // business name, if any
  street: string | null;
  postalCode: string | null;
  city: string | null;
  country: string;
  email: string | null;
  phone: string | null;
  vatId: string | null; // USt-IdNr; leave null if not assigned
  taxNumber: string | null; // Steuernummer when no USt-IdNr exists
  smallBusiness: boolean | null; // Kleinunternehmer under §19 UStG
  supervisoryAuthority: string | null; // data-protection authority of the operator's Bundesland
};

export const LEGAL: LegalDetails = {
  owner: null,
  tradeName: "RheinCompute",
  street: null,
  postalCode: null,
  city: null,
  country: "Deutschland",
  email: "rheincompute@gmail.com",
  phone: null,
  vatId: null,
  taxNumber: null,
  smallBusiness: null,
  supervisoryAuthority: null,
};

export function legalConfigured(details: LegalDetails = LEGAL) {
  return Boolean(
    details.owner &&
      details.street &&
      details.postalCode &&
      details.city &&
      details.email &&
      details.phone &&
      (details.vatId || details.taxNumber) &&
      details.smallBusiness !== null &&
      details.supervisoryAuthority,
  );
}
