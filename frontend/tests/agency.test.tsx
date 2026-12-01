import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AppProviders } from "@/components/app-providers";
import { InvoiceDocument } from "@/components/invoice-document";
import { KeyUsage } from "@/components/key-usage";
import { LEGAL } from "@/lib/legal";
import type { Invoice } from "@/lib/types";

vi.mock("@/lib/legal", async (original) => {
  const actual = await original<typeof import("@/lib/legal")>();
  const LEGAL = { ...actual.LEGAL };
  return { ...actual, LEGAL, legalConfigured: (details = LEGAL) => actual.legalConfigured(details) };
});

const invoice: Invoice = {
  id: "inv-1",
  organization_id: "org-1",
  contract_id: null,
  period: "2026-10",
  provider_cost_eur: "650.00",
  managed_service_eur: "100.00",
  storage_eur: "0.00",
  network_eur: "0.00",
  setup_eur: "0.00",
  additional_eur: "0.00",
  additional_description: "",
  total_eur: "750.00",
  status: "issued",
  provider_lines: [],
  provider_breakdown_eur: { gpu: "650.00", storage: "0.00", network: "0.00", other: "0.00" },
  invoice_number: "RC-2026-0007",
  issued_at: "2026-11-03T10:00:00Z",
  vat_rate: "19.00",
  net_eur: "750.00",
  vat_eur: "142.50",
  gross_eur: "892.50",
  recipient: {
    name: "Agentur GmbH",
    street: "Hafenstraße 4",
    postal_code: "20457",
    city: "Hamburg",
    country: "DE",
    vat_id: "DE123456789",
  },
};

const renderWithProviders = (node: React.ReactNode) => render(<AppProviders>{node}</AppProviders>);

describe("agency resale", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("withholds the invoice document until the seller's details exist", () => {
    renderWithProviders(<InvoiceDocument invoice={invoice} />);
    expect(screen.getByText(/once the seller's legal details are configured/)).toBeInTheDocument();
  });

  it("prints number, period, recipient and VAT once configured", () => {
    Object.assign(LEGAL, {
      owner: "Erika Musterfrau",
      street: "Musterstraße 1",
      postalCode: "10115",
      city: "Berlin",
      email: "info@example.org",
      phone: "+49 30 000000",
      taxNumber: "12/345/67890",
      smallBusiness: false,
      supervisoryAuthority: "BlnBDI",
    });
    renderWithProviders(<InvoiceDocument invoice={invoice} />);
    expect(screen.getByText("RC-2026-0007")).toBeInTheDocument();
    expect(screen.getByText("01.10.2026 – 31.10.2026")).toBeInTheDocument();
    expect(screen.getByText("Agentur GmbH")).toBeInTheDocument();
    expect(screen.getByText(/892,50/)).toBeInTheDocument();
    expect(screen.queryByText(/§ 19 UStG/)).not.toBeInTheDocument();
  });

  it("lists usage per key with a CSV download for the month", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(
        async () =>
          new Response(
            JSON.stringify([
              {
                organization_id: "org-1",
                key_id: "key-1",
                label: "Kunde Müller GmbH",
                requests: 3,
                prompt_tokens: 300,
                completion_tokens: 150,
                estimated_gateway_spend_usd: "0.0300",
                errors: 1,
                avg_latency_ms: 420,
                rpm_limit: 60,
                tpm_limit: 1000,
                max_budget_usd: "10.00",
                revoked: false,
              },
              {
                organization_id: "org-1",
                key_id: "key-2",
                label: "Kunde Schmidt AG",
                requests: 0,
                prompt_tokens: 0,
                completion_tokens: 0,
                estimated_gateway_spend_usd: "0.0000",
                errors: 0,
                avg_latency_ms: null,
                rpm_limit: 30,
                tpm_limit: 500,
                max_budget_usd: "5.00",
                revoked: true,
              },
            ]),
          ),
      ),
    );
    renderWithProviders(<KeyUsage />);
    expect(await screen.findByText("Kunde Müller GmbH")).toBeInTheDocument();
    expect(screen.getByText("Kunde Schmidt AG")).toBeInTheDocument();
    expect(screen.getByText("60 RPM · 1000 TPM · $10")).toBeInTheDocument();
    expect(screen.getByText("Revoked")).toBeInTheDocument();
    expect(screen.getByText("420")).toBeInTheDocument();
    const month = new Date().toISOString().slice(0, 7);
    expect(screen.getByRole("link", { name: /CSV/ })).toHaveAttribute(
      "href",
      `/api/v1/customer/usage/keys.csv?period=${month}`,
    );
  });
});
