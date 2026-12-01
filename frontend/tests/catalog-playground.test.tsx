import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, it, expect, vi } from "vitest";
import { AppProviders } from "@/components/app-providers";
import { ServiceCatalog } from "@/components/service-catalog";
import { QuoteForm } from "@/components/quote-form";
import Playground from "@/app/dashboard/playground/page";
import type { ServicePackage } from "@/lib/types";

const plan: ServicePackage = {
  id: "6aee1234-8a53-403c-9ddf-545a8c7f6cd6",
  name: "Reviewed operations",
  name_de: "Geprüfter Betrieb",
  summary: "A scoped infrastructure service.",
  summary_de: "Ein definierter Infrastrukturservice.",
  scope: "One model and reviewed maintenance.",
  scope_de: "Ein Modell und geprüfte Wartung.",
  monthly_fee_eur: "120.00",
  setup_fee_eur: null,
  status: "published",
  updated_at: "2026-11-02T12:00:00Z",
};

describe("service catalog and live inference", () => {
  it("shows published prices and a package-specific request link without inventing setup fees", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => new Response(JSON.stringify([plan]))),
    );
    render(
      <AppProviders>
        <ServiceCatalog />
      </AppProviders>,
    );
    expect(await screen.findByText("Reviewed operations")).toBeInTheDocument();
    expect(screen.getByText(/€120.00/)).toBeInTheDocument();
    expect(screen.getByText(/One-time setup: Quoted individually/)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Request this scope/ })).toHaveAttribute(
      "href",
      `/request-quote?package=${plan.id}`,
    );
  });

  it("validates existing-site details and submits the structured quote to the backend", async () => {
    const fetch = vi.fn(
      async (_path: string, options?: RequestInit) =>
        new Response(JSON.stringify(options?.method === "POST" ? { id: "lead", status: "new" } : [plan]), {
          status: options?.method === "POST" ? 201 : 200,
        }),
    );
    vi.stubGlobal("fetch", fetch);
    const user = userEvent.setup();
    render(
      <AppProviders>
        <QuoteForm />
      </AppProviders>,
    );
    for (const [label, value] of [
      ["Company name", "Existing GPU GmbH"],
      ["Business email", "buyer@example.org"],
      ["Country code (ISO 3166-1)", "DE"],
      ["AI model", "Qwen"],
      ["GPU requirements", "Existing GPU"],
      ["Estimated monthly usage", "1M tokens"],
      ["Data residency requirements", "EU"],
    ])
      await user.type(screen.getByLabelText(label), value);
    await user.selectOptions(screen.getByLabelText("Infrastructure location"), "on_premise");
    await user.selectOptions(screen.getByLabelText("Service package"), plan.id);
    await user.click(screen.getByRole("button", { name: /Send request/ }));
    expect(await screen.findByText(/Describe your existing infrastructure/)).toBeInTheDocument();
    expect(fetch.mock.calls.some(([, options]) => options?.method === "POST")).toBe(false);
    await user.type(
      screen.getByLabelText("Existing hardware, provider and private connectivity"),
      "Existing NVIDIA server; private VPN required.",
    );
    await user.click(screen.getByRole("button", { name: /Send request/ }));
    expect(await screen.findByRole("status")).toHaveTextContent("Your request was received");
    const call = fetch.mock.calls.find(([, options]) => options?.method === "POST");
    expect(call?.[0]).toBe("/api/v1/public/leads");
    expect(JSON.parse(call?.[1]?.body as string)).toMatchObject({
      deployment_target: "on_premise",
      service_package_id: plan.id,
      requested_runtime: "vllm",
      workload_type: "inference",
    });
  });

  it("renders only a model response returned by the API and clears the secret on request", async () => {
    const fetch = vi.fn(
      async (path: string, options?: RequestInit) =>
        new Response(
          JSON.stringify(
            path.endsWith("/playground")
              ? { content: "Controlled remote answer", model: "customer-model" }
              : [{ id: "deployment", model_id: "Qwen", status: "running" }],
          ),
        ),
    );
    vi.stubGlobal("fetch", fetch);
    const user = userEvent.setup();
    render(
      <AppProviders>
        <Playground />
      </AppProviders>,
    );
    await screen.findByRole("option", { name: /Qwen/ });
    await user.selectOptions(screen.getByLabelText("Deployment"), "deployment");
    await user.type(screen.getByLabelText("Deployment API key"), "sk-local-control-key");
    await user.type(screen.getByLabelText("Message"), "Hello private model");
    await user.click(screen.getByRole("button", { name: "Send to model" }));
    expect(await screen.findByText("Controlled remote answer")).toBeInTheDocument();
    const call = fetch.mock.calls.find(([, options]) => options?.method === "POST");
    expect(JSON.parse(call?.[1]?.body as string)).toMatchObject({
      deployment_id: "deployment",
      api_key: "sk-local-control-key",
      max_tokens: 128,
    });
    expect(window.localStorage.getItem("api_key")).toBeNull();
    await user.click(screen.getByRole("button", { name: "Clear conversation and key" }));
    expect(screen.queryByText("Controlled remote answer")).not.toBeInTheDocument();
    expect(screen.getByLabelText("Deployment API key")).toHaveValue("");
  });

  it("reports a failed model request without fabricating an assistant reply", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(
        async (path: string) =>
          new Response(
            JSON.stringify(
              path.endsWith("/playground")
                ? { detail: "Gateway unavailable" }
                : [{ id: "deployment", model_id: "Qwen", status: "running" }],
            ),
            { status: path.endsWith("/playground") ? 502 : 200 },
          ),
      ),
    );
    const user = userEvent.setup();
    render(
      <AppProviders>
        <Playground />
      </AppProviders>,
    );
    await screen.findByRole("option", { name: /Qwen/ });
    await user.selectOptions(screen.getByLabelText("Deployment"), "deployment");
    await user.type(screen.getByLabelText("Deployment API key"), "sk-local-control-key");
    await user.type(screen.getByLabelText("Message"), "Hello");
    await user.click(screen.getByRole("button", { name: "Send to model" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Gateway unavailable");
    expect(screen.queryByText("assistant")).not.toBeInTheDocument();
  });
});
