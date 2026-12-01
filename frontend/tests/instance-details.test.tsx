import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AppProviders } from "@/components/app-providers";
import DetailPage from "@/app/dashboard/compute/[id]/page";
import type { ComputeDetail } from "@/lib/types";

vi.mock("next/navigation", () => ({
  useParams: () => ({ id: "inst-1" }),
  useRouter: () => ({ push: vi.fn() }),
  usePathname: () => "/dashboard/compute/inst-1",
}));

const detail: ComputeDetail = {
  id: "inst-1",
  organization_id: "org-1",
  name: "inference-01",
  runtime: "managed",
  model_id: "Qwen/Qwen3-8B",
  gpu: "1× NVIDIA L4",
  region: "fr-par-2",
  status: "running",
  status_detail: "",
  hourly_price_eur: "1.2000",
  public_address: "203.0.113.10",
  created_at: "2026-11-03T10:00:00Z",
  started_at: "2026-11-03T10:05:00Z",
  stopped_at: null,
  ssh_user: "root",
  ssh_command: "ssh root@203.0.113.10",
  ssh_key_count: 1,
  managed: true,
  node_id: null,
  specs: {
    gpu: "1× NVIDIA L4",
    vram_gb: 24,
    cpu_cores: 8,
    ram_gb: 48,
    storage_gb: 100,
    provider: "Scaleway",
  },
  charges: {
    total_eur: "3.0000",
    entries: [
      {
        id: "c1",
        amount_eur: "3.0000",
        description: "inference-01: 1800 s GPU time",
        created_at: "2026-11-03T11:00:00Z",
      },
    ],
  },
  events: [
    {
      id: "e1",
      kind: "running",
      message: "Server provisioned; billing started",
      created_at: "2026-11-03T10:05:00Z",
    },
  ],
  snapshots: [],
};

function mount(body: ComputeDetail = detail) {
  const fetch = vi.fn(async (_url: RequestInfo | URL, options?: RequestInit) =>
    options?.method === "POST"
      ? new Response(JSON.stringify({ id: "s1" }), { status: 201 })
      : new Response(JSON.stringify(body)),
  );
  vi.stubGlobal("fetch", fetch);
  render(
    <AppProviders>
      <DetailPage />
    </AppProviders>,
  );
  return fetch;
}

describe("instance details", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("shows managed scope without promising uptime and real spend", async () => {
    mount();
    expect(await screen.findByText("Managed by RheinCompute")).toBeInTheDocument();
    expect(screen.getByText(/not highly available/)).toBeInTheDocument();
    expect(screen.getByText("€3.00")).toBeInTheDocument();
  });

  it("states that statistics are unavailable until monitoring is linked", async () => {
    mount();
    await userEvent.click(await screen.findByRole("tab", { name: "Stats" }));
    expect(screen.getByText(/Hardware statistics are not connected yet/)).toBeInTheDocument();
  });

  it("lists the connection details and the booked charges", async () => {
    mount();
    await userEvent.click(await screen.findByRole("tab", { name: "Network" }));
    expect(screen.getByText("ssh root@203.0.113.10")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("tab", { name: "Billing" }));
    expect(screen.getByText("inference-01: 1800 s GPU time")).toBeInTheDocument();
  });

  it("requests a snapshot with confirmation", async () => {
    const fetch = mount();
    await userEvent.click(await screen.findByRole("tab", { name: "Snapshots" }));
    await userEvent.type(screen.getByLabelText("Snapshot name"), "before-upgrade");
    await userEvent.click(screen.getByRole("button", { name: /Request snapshot/ }));
    await waitFor(() => expect(fetch.mock.calls.some(([, o]) => o?.method === "POST")).toBe(true));
    const [url, options] = fetch.mock.calls.find(([, o]) => o?.method === "POST")!;
    expect(String(url)).toBe("/api/v1/customer/compute/instances/inst-1/snapshots");
    expect(JSON.parse(String(options!.body))).toEqual({ name: "before-upgrade", confirm: true });
  });
});
