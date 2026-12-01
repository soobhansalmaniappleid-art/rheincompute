import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { AppProviders } from "@/components/app-providers";
import { LanguageProvider } from "@/lib/i18n";
import KeyPage from "@/app/dashboard/api-keys/page";
import UsagePage from "@/app/dashboard/usage/page";
import type { GatewayKey, Usage } from "@/lib/types";

function mount(page: React.ReactNode) {
  return render(
    <LanguageProvider>
      <AppProviders>{page}</AppProviders>
    </LanguageProvider>,
  );
}

const original: GatewayKey = {
  id: "key-original",
  deployment_id: "deployment",
  label: "Production",
  rpm_limit: 60,
  tpm_limit: 10000,
  max_budget_usd: "25",
  created_at: "2026-11-01T10:00:00Z",
  revoked_at: null,
  last_used_at: null,
  replaces_key_id: null,
  rotation_pending: false,
};

function gatewayFetch(fail = false) {
  let rows = [original];
  const fetch = vi.fn(async (url: string, options?: RequestInit) => {
    let data: unknown;
    let status = 200;
    if (url === "/api/v1/api-keys/key-original/rotate") {
      if (fail) {
        status = 502;
        data = { detail: "Private gateway unavailable" };
      } else {
        const replacement = { ...original, id: "key-new", replaces_key_id: original.id };
        rows = [{ ...original, revoked_at: "2026-11-01T11:00:00Z" }, replacement];
        data = { ...replacement, secret: "sk-visible-only-once", api_base_url: "https://gpu.example.org/v1" };
      }
    } else if (url === "/api/v1/api-keys") data = rows;
    else if (url === "/api/v1/deployments")
      data = [{ id: "deployment", node_id: "node", served_name: "customer-model", status: "running" }];
    else if (url === "/api/v1/infrastructure") data = [{ id: "node", status: "running" }];
    else throw new Error("Unexpected API route: " + url);
    return new Response(JSON.stringify(data), { status, headers: { "content-type": "application/json" } });
  });
  vi.stubGlobal("fetch", fetch);
  return fetch;
}

describe("customer API access", () => {
  it("requires confirmation and dismisses the one-time replacement secret", async () => {
    const fetch = gatewayFetch();
    const user = userEvent.setup();
    mount(<KeyPage />);
    await user.click(await screen.findByRole("button", { name: /^Rotate/ }));
    let dialog = await screen.findByRole("alertdialog");
    expect(dialog).toHaveTextContent("new 30-day key budget");
    await user.click(within(dialog).getByRole("button", { name: "Cancel" }));
    expect(fetch.mock.calls.some(([url]) => url.endsWith("/rotate"))).toBe(false);
    await user.click(screen.getByRole("button", { name: /^Rotate/ }));
    dialog = await screen.findByRole("alertdialog");
    await user.click(within(dialog).getByRole("button", { name: "Confirm" }));
    expect(await screen.findByText("sk-visible-only-once")).toBeVisible();
    const rotation = fetch.mock.calls.find(([url]) => url.endsWith("/rotate"));
    expect(rotation?.[1]?.method).toBe("POST");
    expect(JSON.parse(rotation?.[1]?.body as string)).toEqual({ confirm: true });
    await user.click(screen.getByRole("button", { name: "I saved the key" }));
    expect(screen.queryByText("sk-visible-only-once")).not.toBeInTheDocument();
    await waitFor(() => expect(screen.getByText("Revoked")).toBeVisible());
  });

  it("keeps gateway failures visible without displaying a replacement", async () => {
    gatewayFetch(true);
    const user = userEvent.setup();
    mount(<KeyPage />);
    await user.click(await screen.findByRole("button", { name: /^Rotate/ }));
    await user.click(within(await screen.findByRole("alertdialog")).getByRole("button", { name: "Confirm" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Private gateway unavailable");
    expect(screen.queryByText("sk-visible-only-once")).not.toBeInTheDocument();
    expect(screen.getByText("Active")).toBeVisible();
  });
});

const unavailable: Usage = {
  available: false,
  requests: null,
  prompt_tokens: null,
  completion_tokens: null,
  estimated_gateway_spend_usd: null,
  average_latency_ms: null,
  error_count: null,
  latency_sample_count: 0,
  status_sample_count: 0,
  gpu_hours: null,
  gpu_hours_since: "2026-11-01T00:00:00+00:00",
  last_synced_at: null,
  synced_nodes: 0,
  total_nodes: 0,
  stale: false,
  recent: [],
};

// The usage page also loads per-key totals; that request gets an empty list.
const keysOr = (url: RequestInfo | URL, body: unknown) => (String(url).includes("/usage/keys") ? [] : body);

describe("usage availability", () => {
  it("does not replace missing telemetry with zero requests", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: RequestInfo | URL) => new Response(JSON.stringify(keysOr(url, unavailable)))),
    );
    mount(<UsagePage />);
    await screen.findByText("Usage telemetry is not connected yet.");
    expect(screen.getByText("API requests").parentElement).toHaveTextContent("Not available yet");
  });

  it("shows zero after a successful empty synchronization", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(
        async (url: RequestInfo | URL) =>
          new Response(
            JSON.stringify(
              keysOr(url, {
                ...unavailable,
                available: true,
                requests: 0,
                prompt_tokens: 0,
                completion_tokens: 0,
                estimated_gateway_spend_usd: "0",
                synced_nodes: 1,
                total_nodes: 1,
                last_synced_at: "2026-11-01T11:00:00Z",
              }),
            ),
          ),
      ),
    );
    mount(<UsagePage />);
    await waitFor(() => expect(screen.getByText("API requests").parentElement).toHaveTextContent("0"));
    expect(screen.getByText("GPU hours this month (serving)").parentElement).toHaveTextContent(
      "Not available yet",
    );
    expect(screen.queryByText("Usage telemetry is not connected yet.")).not.toBeInTheDocument();
  });
});
