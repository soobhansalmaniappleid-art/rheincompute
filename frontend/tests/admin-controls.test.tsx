import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { AppProviders } from "@/components/app-providers";
import { RecordForm } from "@/components/admin/record-form";
import { CustomerLifecycle } from "@/components/admin/customer-lifecycle";
import { DeploymentForm } from "@/components/admin/deployment-form";
import type { Node, Organization } from "@/lib/types";

const customer: Organization = {
  id: "alpha",
  name: "Alpha GmbH",
  country: "DE",
  status: "active",
  suspension_reason: null,
};

describe("admin operations", () => {
  it("confirms provider changes and sends disabled status and explicit regions", async () => {
    const fetch = vi.fn(
      async (_url: string, _options?: RequestInit) => new Response(JSON.stringify({ id: "provider" })),
    );
    vi.stubGlobal("fetch", fetch);
    const user = userEvent.setup();
    const saved = vi.fn();
    render(
      <AppProviders>
        <RecordForm
          title="Edit provider"
          endpoint="/admin/providers/provider"
          fields={[
            { name: "name", label: "Provider name", required: true },
            { name: "regions", label: "Available regions", type: "list" },
            { name: "enabled", label: "Status", type: "boolean" },
          ]}
          initial={{ name: "Supplier", regions: ["DE"], enabled: true }}
          onSaved={saved}
        />
      </AppProviders>,
    );
    await user.selectOptions(screen.getByLabelText("Status"), "false");
    await user.clear(screen.getByLabelText("Available regions"));
    await user.type(screen.getByLabelText("Available regions"), "DE, NL");
    await user.click(screen.getByRole("button", { name: /Review changes/ }));
    expect(fetch).not.toHaveBeenCalled();
    await user.click(within(await screen.findByRole("alertdialog")).getByRole("button", { name: "Confirm" }));
    await waitFor(() => expect(saved).toHaveBeenCalledOnce());
    expect(JSON.parse(fetch.mock.calls[0][1]?.body as string)).toEqual({
      name: "Supplier",
      regions: ["DE", "NL"],
      enabled: false,
      confirm: true,
    });
  });

  it("shows incomplete suspension and refreshes persisted customer state", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(
        async (_url: string, _options?: RequestInit) =>
          new Response(JSON.stringify({ detail: "Suspension incomplete; retry key revocation" }), {
            status: 502,
          }),
      ),
    );
    const changed = vi.fn(async () => {});
    const user = userEvent.setup();
    render(
      <AppProviders>
        <CustomerLifecycle customer={customer} onChanged={changed} />
      </AppProviders>,
    );
    await user.type(screen.getByLabelText("Suspension reason"), "Contract review");
    await user.click(screen.getByRole("button", { name: /Suspend customer/ }));
    await user.click(within(await screen.findByRole("alertdialog")).getByRole("button", { name: "Confirm" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Suspension incomplete");
    await waitFor(() => expect(changed).toHaveBeenCalledOnce());
  });

  it("filters nodes by customer and sends model revision and resource parameters", async () => {
    const fetch = vi.fn(
      async (_url: string, _options?: RequestInit) =>
        new Response(JSON.stringify({ id: "deployment" }), { status: 201 }),
    );
    vi.stubGlobal("fetch", fetch);
    const base: Omit<Node, "id" | "name" | "organization_id"> = {
      provider_id: "supplier",
      offer_id: null,
      region: "DE",
      gpu_model: "NVIDIA GPU",
      gpu_count: 2,
      vram_gb: 80,
      cpu_cores: 32,
      ram_gb: 128,
      storage_gb: 1000,
      status: "provisioning",
      api_base_url: null,
      provider_monthly_eur: null,
      hourly_cost_eur: "2",
    };
    const user = userEvent.setup(),
      created = vi.fn(async () => {});
    render(
      <AppProviders>
        <DeploymentForm
          customers={[customer, { ...customer, id: "beta", name: "Beta GmbH" }]}
          nodes={[
            { ...base, id: "gpu-alpha", name: "Alpha GPU", organization_id: "alpha" },
            { ...base, id: "gpu-beta", name: "Beta GPU", organization_id: "beta" },
          ]}
          models={[
            {
              id: "qwen",
              name: "Reviewed Qwen",
              repository_id: "Qwen/Qwen3-8B",
              revision: "reviewed-commit",
              license_reference: "Operator review",
              max_context_length: 8192,
              enabled: true,
            },
          ]}
          onCreated={created}
        />
      </AppProviders>,
    );
    await user.selectOptions(screen.getByLabelText("Customer"), "alpha");
    expect(screen.queryByRole("option", { name: /Beta GPU/ })).not.toBeInTheDocument();
    await user.selectOptions(screen.getByLabelText("Dedicated GPU node"), "gpu-alpha");
    await user.selectOptions(screen.getByLabelText("Reviewed model"), "qwen");
    await user.clear(screen.getByLabelText("Context length"));
    await user.type(screen.getByLabelText("Context length"), "4096");
    await user.click(screen.getByRole("button", { name: /Create deployment plan/ }));
    await waitFor(() => expect(created).toHaveBeenCalledOnce());
    const payload = JSON.parse(fetch.mock.calls[0][1]?.body as string);
    expect(payload).toMatchObject({
      organization_id: "alpha",
      node_id: "gpu-alpha",
      model_spec_id: "qwen",
      model_id: "Qwen/Qwen3-8B",
      model_revision: "reviewed-commit",
      max_model_len: 4096,
      gpu_device_count: 1,
      tensor_parallel_size: 1,
    });
  });
});
