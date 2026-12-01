import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { AppProviders } from "@/components/app-providers";
import AdminBilling from "@/app/admin/billing/page";
import CustomerBilling from "@/app/dashboard/billing/page";
import type { Invoice } from "@/lib/types";

const invoice: Invoice = {
  invoice_number: null,
  issued_at: null,
  vat_rate: null,
  net_eur: "0.00",
  vat_eur: "0.00",
  gross_eur: "0.00",
  recipient: null,
  id: "invoice-a",
  organization_id: "customer-a",
  contract_id: "contract-a",
  period: "2026-11",
  provider_cost_eur: "690.00",
  managed_service_eur: "100.00",
  storage_eur: "0.00",
  network_eur: "0.00",
  setup_eur: "20.00",
  additional_eur: "0.00",
  additional_description: "",
  total_eur: "810.00",
  status: "draft",
  provider_breakdown_eur: { gpu: "650.00", storage: "30.00", network: "10.00", other: "0.00" },
  provider_lines: [
    {
      charge_id: "charge-a",
      category: "gpu",
      amount_eur: "650.00",
      external_reference: "supplier-nov",
      description: "November dedicated GPU",
    },
  ],
};

function mockApi(failIssue = false) {
  let current = { ...invoice };
  const fetch = vi.fn(async (input: string, options?: RequestInit) => {
    const path = input.split("?")[0];
    if (options?.method === "PATCH") {
      if (failIssue)
        return new Response(JSON.stringify({ detail: "Billing period is locked" }), { status: 409 });
      current = path.endsWith("/draft")
        ? { ...current, ...JSON.parse(options.body as string) }
        : { ...current, status: "issued" };
      return new Response(JSON.stringify(current));
    }
    const response = path.endsWith("/billing")
      ? [current]
      : path.endsWith("/customers")
        ? [{ id: "customer-a", name: "Alpha GmbH", country: "DE", status: "active", suspension_reason: null }]
        : [];
    return new Response(JSON.stringify(response));
  });
  vi.stubGlobal("fetch", fetch);
  return fetch;
}

describe("connected billing workflows", () => {
  it("waits for explicit confirmation before issuing and supports cancellation", async () => {
    const fetch = mockApi(),
      user = userEvent.setup();
    render(
      <AppProviders>
        <AdminBilling />
      </AppProviders>,
    );
    const status = await screen.findByRole("combobox", { name: "Invoice status for 2026-11" });
    await user.selectOptions(status, "issued");
    expect(fetch.mock.calls.filter(([, options]) => options?.method === "PATCH")).toHaveLength(0);
    await user.click(within(await screen.findByRole("alertdialog")).getByRole("button", { name: "Cancel" }));
    expect(fetch.mock.calls.filter(([, options]) => options?.method === "PATCH")).toHaveLength(0);
    await user.selectOptions(status, "issued");
    await user.click(within(await screen.findByRole("alertdialog")).getByRole("button", { name: "Confirm" }));
    await waitFor(() => expect(status).toHaveValue("issued"));
    const mutation = fetch.mock.calls.find(([, options]) => options?.method === "PATCH");
    expect(mutation?.[0]).toBe("/api/v1/admin/billing/invoice-a");
    expect(JSON.parse(mutation?.[1]?.body as string)).toEqual({ status: "issued", confirm: true });
  });

  it("keeps a failed issue in draft and shows the backend error", async () => {
    mockApi(true);
    const user = userEvent.setup();
    render(
      <AppProviders>
        <AdminBilling />
      </AppProviders>,
    );
    const status = await screen.findByRole("combobox", { name: "Invoice status for 2026-11" });
    await user.selectOptions(status, "issued");
    await user.click(within(await screen.findByRole("alertdialog")).getByRole("button", { name: "Confirm" }));
    expect(await screen.findByText("Billing period is locked")).toBeInTheDocument();
    expect(status).toHaveValue("draft");
  });

  it("shows customer cost categories and total without claiming a payment", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => new Response(JSON.stringify([{ ...invoice, status: "issued" }]))),
    );
    render(
      <AppProviders>
        <CustomerBilling />
      </AppProviders>,
    );
    expect(await screen.findByText("€810.00")).toBeInTheDocument();
    expect(screen.getByText("GPU provider cost")).toBeInTheDocument();
    expect(screen.getByText("Provider storage")).toBeInTheDocument();
    expect(screen.getByText("Provider network")).toBeInTheDocument();
    expect(screen.getByText(/does not confirm payment/)).toBeInTheDocument();
  });

  it("saves draft charges through the draft API after confirmation", async () => {
    const fetch = mockApi(),
      user = userEvent.setup();
    render(
      <AppProviders>
        <AdminBilling />
      </AppProviders>,
    );
    await user.click(await screen.findByRole("button", { name: "Edit draft" }));
    // Only the editor has an existing amount; the creation form is separate.
    const editor = screen.getByRole("heading", { name: "Edit draft 2026-11" }).closest("form")!;
    const amount = within(editor).getByLabelText("Setup charge (EUR)");
    await user.clear(amount);
    await user.type(amount, "25.50");
    await user.click(within(editor).getByRole("button", { name: /Review changes/ }));
    await user.click(within(await screen.findByRole("alertdialog")).getByRole("button", { name: "Confirm" }));
    await waitFor(() =>
      expect(
        fetch.mock.calls.some(([path, options]) => path.endsWith("/draft") && options?.method === "PATCH"),
      ).toBe(true),
    );
    const mutation = fetch.mock.calls.find(
      ([path, options]) => path.endsWith("/draft") && options?.method === "PATCH",
    );
    expect(JSON.parse(mutation?.[1]?.body as string)).toMatchObject({ setup_eur: 25.5, confirm: true });
  });
});
