import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, it, expect, vi } from "vitest";
import { AppProviders } from "@/components/app-providers";
import { NodeDetail } from "@/components/nodes/detail";
import { NodeLifecycle } from "@/components/nodes/lifecycle";

const node = {
  id: "node-a",
  name: "Owned GPU",
  provider_id: null,
  provider_name: null,
  ownership_type: "customer_owned",
  region: "DE-office",
  status: "provisioning",
  lifecycle_status: "pending",
  stored_lifecycle_status: "pending",
  gpu_model: "Declared GPU",
  gpu_count: 1,
  vram_gb: 24,
  cpu_cores: 8,
  ram_gb: 32,
  storage_gb: 1000,
  api_base_url: null,
  hourly_cost_eur: null,
  provider_monthly_eur: null,
  last_agent_seen_at: null,
  last_health_check_at: null,
  telemetry: null,
  hardware_inventory: {},
  deployments: [],
  incidents: [],
  agent: { active_credentials: 0, last_heartbeat_at: null },
  cost: { period: "2026-11", confirmed_provider_cost_eur: null, allocation: "Node-level records only" },
};

describe("operational node detail", () => {
  it("opens actual hardware/history sections and keeps absent metrics distinct from zero", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(
        async (path: string) =>
          new Response(
            JSON.stringify(
              path.includes("/metrics")
                ? { hours: 24, limit: 500, truncated: false, source: "node_agent", samples: [] }
                : node,
            ),
          ),
      ),
    );
    const user = userEvent.setup();
    render(
      <AppProviders>
        <NodeDetail nodeId="node-a" />
      </AppProviders>,
    );
    expect(await screen.findByRole("heading", { name: "Owned GPU" })).toBeInTheDocument();
    await user.click(screen.getByRole("tab", { name: "Hardware" }));
    expect(screen.getByText(/No hardware inventory reported/)).toBeInTheDocument();
    await user.click(screen.getByRole("tab", { name: "Metrics" }));
    expect(await screen.findByText(/Missing data is not zero usage/)).toBeInTheDocument();
    await user.click(screen.getByRole("tab", { name: "Configuration" }));
    expect(screen.queryByRole("button", { name: "Review state change" })).not.toBeInTheDocument();
  });

  it("confirms administrative lifecycle changes and shows backend retirement failures", async () => {
    const fetch = vi.fn(
      async () =>
        new Response(JSON.stringify({ detail: "Revoke the active agent before retirement" }), {
          status: 409,
        }),
    );
    vi.stubGlobal("fetch", fetch);
    const user = userEvent.setup();
    render(
      <AppProviders>
        <NodeLifecycle nodeId="node-a" current="pending" onChanged={vi.fn()} />
      </AppProviders>,
    );
    await user.selectOptions(screen.getByLabelText("New lifecycle state"), "retired");
    await user.type(screen.getByLabelText("Reason"), "Reviewed inventory retirement");
    await user.click(screen.getByRole("button", { name: "Review state change" }));
    expect(fetch).not.toHaveBeenCalled();
    await user.click(within(await screen.findByRole("alertdialog")).getByRole("button", { name: "Confirm" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Revoke the active agent");
  });
});
