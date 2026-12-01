import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AppProviders } from "@/components/app-providers";
import ComputePage from "@/app/dashboard/compute/page";
import CreatePage from "@/app/dashboard/compute/new/page";
import type { ComputeInstance, ComputeOffer, CreditAccount, SshKey } from "@/lib/types";

const push = vi.fn();
vi.mock("next/navigation", () => ({ useRouter: () => ({ push }), usePathname: () => "/dashboard/compute" }));

const offer: ComputeOffer = {
  id: "0a3f2a7e-41a8-4a65-8a43-ff0b6a1f53d1",
  name: "L4 1x",
  provider: "Scaleway",
  region: "fr-par-2",
  gpu_model: "NVIDIA L4",
  gpu_count: 1,
  vram_gb: 24,
  cpu_cores: 8,
  ram_gb: 48,
  storage_gb: 100,
  hourly_price_eur: "1.2000",
  automatic: false,
};
const account = (enabled: boolean, balance = "20.0000"): CreditAccount => ({
  organization_id: "4f1d8b84-7c55-4a4b-9a8b-0d9b3a3b1c11",
  organization: "Acme GmbH",
  compute_enabled: enabled,
  card_topup: false,
  balance_eur: balance,
  entries: [],
});
const running: ComputeInstance = {
  id: "9d1c6a0e-5e7e-4a5b-8f0e-111111111111",
  organization_id: account(true).organization_id,
  name: "inference-01",
  runtime: "vllm",
  model_id: null,
  gpu: "1× NVIDIA L4",
  region: "fr-par-2",
  status: "running",
  status_detail: "Provisioned by an operator",
  hourly_price_eur: "1.2000",
  public_address: "203.0.113.10",
  created_at: "2026-11-03T10:00:00Z",
  started_at: "2026-11-03T10:05:00Z",
  stopped_at: null,
  ssh_user: "root",
  ssh_command: "ssh root@203.0.113.10",
  ssh_key_count: 1,
  managed: false,
  node_id: null,
};
const key: SshKey = {
  id: "7b3f0d2a-2c1e-4b9e-9a51-222222222222",
  organization_id: "4f1d8b84-7c55-4a4b-9a8b-0d9b3a3b1c11",
  name: "laptop",
  fingerprint: "SHA256:abc",
  key_type: "ssh-ed25519",
  created_at: "2026-11-03T09:00:00Z",
};

function mockApi(accountValue: CreditAccount, list: ComputeInstance[] = [], keys: SshKey[] = [key]) {
  const fetch = vi.fn(async (input: RequestInfo | URL, options?: RequestInit) => {
    const url = String(input);
    if (options?.method === "POST")
      return new Response(JSON.stringify({ ...running, status: "requested" }), { status: 201 });
    if (url.endsWith("/customer/compute/offers")) return new Response(JSON.stringify([offer]));
    if (url.endsWith("/customer/compute/instances")) return new Response(JSON.stringify(list));
    if (url.endsWith("/customer/ssh-keys")) return new Response(JSON.stringify(keys));
    return new Response(JSON.stringify([accountValue]));
  });
  vi.stubGlobal("fetch", fetch);
  return fetch;
}

const renderPage = (Page: () => React.ReactNode) =>
  render(
    <AppProviders>
      <Page />
    </AppProviders>,
  );

describe("self-service compute", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("hides instance creation until the organization is reviewed", async () => {
    mockApi(account(false));
    renderPage(ComputePage);
    expect(await screen.findByText(/Self-service compute is reviewed before activation/)).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: /Create instance/ })).not.toBeInTheDocument();
  });

  it("lists instances in a sortable table and terminates only after confirmation", async () => {
    const fetch = mockApi(account(true), [running]);
    renderPage(ComputePage);
    expect(await screen.findByRole("cell", { name: /inference-01/ })).toBeInTheDocument();
    expect(screen.getByText("1× NVIDIA L4")).toBeInTheDocument();
    expect(screen.getByText("16 hours")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Terminate" }));
    expect(fetch.mock.calls.some(([, options]) => options?.method === "POST")).toBe(false);
    await userEvent.click(screen.getByRole("button", { name: "Confirm" }));
    await waitFor(() =>
      expect(
        fetch.mock.calls.some(([url]) => String(url).endsWith(`/instances/${running.id}/terminate`)),
      ).toBe(true),
    );
  });

  it("shows a live estimate and orders the selected configuration", async () => {
    const fetch = mockApi(account(true));
    renderPage(CreatePage);
    expect(await screen.findByText("€876.00")).toBeInTheDocument();
    await userEvent.type(screen.getByLabelText("Instance name"), "inference-01");
    await userEvent.click(screen.getByLabelText(/^Ollama/, { selector: "input" }));
    await userEvent.click(screen.getByRole("button", { name: /Create instance/ }));
    await waitFor(() => expect(push).toHaveBeenCalledWith("/dashboard/compute"));
    const [, options] = fetch.mock.calls.find(([, call]) => call?.method === "POST")!;
    expect(JSON.parse(String(options!.body))).toEqual({
      organization_id: account(true).organization_id,
      offer_id: offer.id,
      name: "inference-01",
      runtime: "ollama",
      model_id: null,
      ssh_key_ids: [key.id],
    });
  });

  it("blocks ordering without enough credit", async () => {
    mockApi(account(true, "1.0000"));
    renderPage(CreatePage);
    expect(await screen.findByText(/At least €5.00 credit is required/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Create instance/ })).toBeDisabled();
  });

  it("requires an SSH key before creating an instance", async () => {
    mockApi(account(true), [], []);
    renderPage(CreatePage);
    expect(await screen.findByText(/Add an SSH key first/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Create instance/ })).toBeDisabled();
  });

  it("shows the connect command for running instances", async () => {
    mockApi(account(true), [running]);
    renderPage(ComputePage);
    expect(await screen.findByText("ssh root@203.0.113.10")).toBeInTheDocument();
  });
});
