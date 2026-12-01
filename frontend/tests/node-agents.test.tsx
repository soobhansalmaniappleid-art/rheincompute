import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, it, expect, vi } from "vitest";
import { AppProviders } from "@/components/app-providers";
import { CommandCenter } from "@/components/command-center";
import { NodeAgentControls } from "@/components/admin/node-agent-controls";

describe("read-only node telemetry", () => {
  it("shows missing telemetry and filters the multi-provider inventory", async () => {
    const base = {
      organization_id: "org",
      gpu_count: 1,
      gpu_model: "Registered GPU",
      vram_gb: 24,
      cpu_cores: 8,
      ram_gb: 32,
      storage_gb: 1000,
      status: "provisioning",
      provider_monthly_eur: null,
      hourly_cost_eur: null,
      deployments: [],
      telemetry: null,
      api_base_url: null,
    };
    vi.stubGlobal(
      "fetch",
      vi.fn(
        async () =>
          new Response(
            JSON.stringify({
              nodes: [
                { ...base, id: "node-a", name: "GPU Alpha", provider_name: "Provider A", region: "DE" },
                { ...base, id: "node-b", name: "GPU Beta", provider_name: "Provider B", region: "FI" },
              ],
              limit: 500,
            }),
          ),
      ),
    );
    const user = userEvent.setup();
    render(
      <AppProviders>
        <CommandCenter />
      </AppProviders>,
    );
    expect(await screen.findByText(/GPU Alpha/)).toBeInTheDocument();
    expect(screen.getAllByText(/No agent telemetry received/)).toHaveLength(2);
    await user.type(screen.getByLabelText("Filter provider, node, region or GPU"), "Provider B");
    expect(screen.queryByText(/GPU Alpha/)).not.toBeInTheDocument();
    expect(screen.getByText(/GPU Beta/)).toBeInTheDocument();
  });

  it("enrolls only after confirmation and lets the operator hide the one-time credential", async () => {
    const fetch = vi.fn(
      async (_url: string, options?: RequestInit) =>
        new Response(
          JSON.stringify(options?.method === "POST" ? { secret: "rcagent_one-time-fixture" } : []),
        ),
    );
    vi.stubGlobal("fetch", fetch);
    const user = userEvent.setup();
    render(
      <AppProviders>
        <NodeAgentControls nodeId="registered-node" />
      </AppProviders>,
    );
    await user.click(screen.getByRole("button", { name: "Enroll telemetry agent" }));
    expect(fetch.mock.calls.some(([, options]) => options?.method === "POST")).toBe(false);
    await user.click(within(await screen.findByRole("alertdialog")).getByRole("button", { name: "Confirm" }));
    expect(await screen.findByText("rcagent_one-time-fixture")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Hide credential" }));
    expect(screen.queryByText("rcagent_one-time-fixture")).not.toBeInTheDocument();
    expect(window.localStorage.getItem("agent_token")).toBeNull();
  });
});
