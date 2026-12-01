import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { LEGAL, legalConfigured, type LegalDetails } from "@/lib/legal";

const complete: LegalDetails = {
  owner: "Erika Musterfrau",
  tradeName: "RheinCompute",
  street: "Musterstraße 1",
  postalCode: "12345",
  city: "Berlin",
  country: "Deutschland",
  email: "info@example.org",
  phone: "+49 30 000000",
  vatId: null,
  taxNumber: "12/345/67890",
  smallBusiness: true,
  supervisoryAuthority: "Berliner Beauftragte für Datenschutz und Informationsfreiheit",
};

vi.mock("@/lib/legal", async (original) => {
  const actual = await original<typeof import("@/lib/legal")>();
  return { ...actual, LEGAL: { ...actual.LEGAL } };
});

describe("legal pages", () => {
  it("stay unpublished until every required detail exists", () => {
    expect(legalConfigured()).toBe(false);
    expect(legalConfigured({ ...complete, phone: null })).toBe(false);
    expect(legalConfigured({ ...complete, taxNumber: null })).toBe(false);
    expect(legalConfigured(complete)).toBe(true);
  });

  it("render the configured operator in the Impressum", async () => {
    Object.assign(LEGAL, complete);
    const { Impressum } = await import("@/components/legal/impressum");
    const { LanguageProvider } = await import("@/lib/i18n");
    render(
      <LanguageProvider>
        <Impressum />
      </LanguageProvider>,
    );
    expect(screen.getByText("Erika Musterfrau – RheinCompute")).toBeInTheDocument();
    expect(screen.getByText("Steuernummer: 12/345/67890")).toBeInTheDocument();
    expect(screen.getByText(/Small business under § 19 UStG/)).toBeInTheDocument();
  });
});
