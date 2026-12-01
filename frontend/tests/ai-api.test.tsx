import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AppProviders } from "@/components/app-providers";
import OverviewPage from "@/app/dashboard/ai/page";
import ProjectPage from "@/app/dashboard/ai/[id]/page";
import type { AiDataProcessing, AiOverview, AiProject, AiProjectDetail } from "@/lib/types";

const push = vi.fn();
vi.mock("next/navigation", () => ({
  useRouter: () => ({ push }),
  usePathname: () => "/dashboard/ai",
  useParams: () => ({ id: "p-1" }),
}));

const overview = (enabled: boolean): AiOverview => ({
  base_url: "https://rheincompute.de/ai/v1",
  organizations: [{ id: "org-1", name: "Agentur GmbH", enabled, available_credit_eur: "12.5000" }],
  models: [
    {
      id: "m-1",
      alias: "llama-3.3-70b",
      kind: "chat",
      enabled: true,
      streaming: false,
      price_input_eur_per_m: "0.8000",
      price_output_eur_per_m: "1.0000",
      provider: "IONOS",
      country: "DE",
      region: "Berlin",
    },
  ],
});
const project: AiProject = {
  id: "p-1",
  organization_id: "org-1",
  name: "Kunde Müller GmbH",
  monthly_budget_eur: "50.00",
  rpm_limit: 60,
  active_keys: 1,
  month_spend_eur: "0.0013",
  created_at: "2026-11-20T10:00:00Z",
  archived_at: null,
};
const row = {
  label: "llama-3.3-70b",
  requests: 2,
  input_tokens: 1008,
  output_tokens: 500,
  price_eur: "0.0013",
  errors: 0,
};
const detail: AiProjectDetail = {
  ...project,
  base_url: "https://rheincompute.de/ai/v1",
  keys: [
    {
      id: "k-1",
      project_id: "p-1",
      label: "Website-Chat",
      prefix: "rc-AbCdEfG",
      created_at: "2026-11-20T10:00:00Z",
      last_used_at: null,
      revoked_at: null,
    },
  ],
  usage: { period: "2026-11", total: { ...row, label: "Total" }, by_model: [row], by_key: [] },
};
const processing: AiDataProcessing = {
  project: "Kunde Müller GmbH",
  generated_at: "2026-11-27T10:00:00Z",
  control_plane: { location: "Google Cloud us-central1 (Iowa, USA)", country: "US" },
  providers: [
    {
      name: "IONOS",
      country: "DE",
      region: "Berlin",
      dpa_url: "https://ionos.example/avv",
      privacy_url: null,
      used_last_90_days: true,
    },
  ],
  stored: ["Model"],
  not_stored: ["Prompts and messages"],
  retention_days: 400,
};

function mockApi(enabled = true) {
  const fetch = vi.fn(async (input: RequestInfo | URL, options?: RequestInit) => {
    const url = String(input);
    if (options?.method === "POST" && url.endsWith("/keys"))
      return new Response(
        JSON.stringify({
          ...detail.keys[0],
          id: "k-2",
          secret: "rc-secret-shown-once",
          base_url: detail.base_url,
        }),
        { status: 201 },
      );
    if (options?.method === "POST") return new Response(JSON.stringify(project), { status: 201 });
    if (url.includes("/data-processing")) return new Response(JSON.stringify(processing));
    if (url.includes("/customer/ai/projects/p-1")) return new Response(JSON.stringify(detail));
    if (url.endsWith("/customer/ai/projects")) return new Response(JSON.stringify([project]));
    return new Response(JSON.stringify(overview(enabled)));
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
const posted = (fetch: ReturnType<typeof mockApi>, suffix: string) =>
  fetch.mock.calls.find(([url, options]) => options?.method === "POST" && String(url).endsWith(suffix));

describe("hosted AI API", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("shows the endpoint, priced models and projects, and creates a project per end customer", async () => {
    const fetch = mockApi();
    renderPage(OverviewPage);
    expect(await screen.findByText("€0.80 / 1M")).toBeInTheDocument();
    expect(screen.getByText("IONOS · DE · Berlin")).toBeInTheDocument();
    expect(screen.getAllByText("https://rheincompute.de/ai/v1").length).toBeGreaterThan(0);
    expect(screen.getByRole("link", { name: "Kunde Müller GmbH" })).toHaveAttribute(
      "href",
      "/dashboard/ai/p-1",
    );
    expect(screen.queryByText(/activated after a short review/)).not.toBeInTheDocument();
    await userEvent.type(screen.getByLabelText(/Project name/), "Kunde Schmidt AG");
    await userEvent.type(screen.getByLabelText(/Monthly budget/), "25");
    await userEvent.click(screen.getByRole("button", { name: "Create project" }));
    await waitFor(() => expect(posted(fetch, "/customer/ai/projects")).toBeTruthy());
    expect(JSON.parse(String(posted(fetch, "/customer/ai/projects")![1]!.body))).toEqual({
      organization_id: "org-1",
      name: "Kunde Schmidt AG",
      monthly_budget_eur: "25",
      rpm_limit: 60,
    });
  });

  it("explains the review before the organization is enabled", async () => {
    mockApi(false);
    renderPage(OverviewPage);
    expect(await screen.findByText(/activated after a short review/)).toBeInTheDocument();
  });

  it("shows a new key once and revokes only after confirmation", async () => {
    const fetch = mockApi();
    renderPage(ProjectPage);
    expect(await screen.findByText("rc-AbCdEfG…")).toBeInTheDocument();
    await userEvent.type(screen.getByLabelText(/Key name/), "CRM");
    await userEvent.click(screen.getByRole("button", { name: "Create key" }));
    expect(await screen.findByText("rc-secret-shown-once")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Revoke" }));
    expect(posted(fetch, "/revoke")).toBeUndefined();
    await userEvent.click(screen.getByRole("button", { name: "Confirm" }));
    await waitFor(() => expect(posted(fetch, "/customer/ai/keys/k-1/revoke")).toBeTruthy());
  });

  it("reports usage per model with a CSV export", async () => {
    mockApi();
    renderPage(ProjectPage);
    await userEvent.click(await screen.findByRole("tab", { name: "Usage" }));
    expect(screen.getAllByText("1008")).toHaveLength(2); // total metric and the model row
    expect(screen.getAllByText("€0.0013").length).toBeGreaterThan(0);
    expect(screen.getByRole("link", { name: /CSV/ }).getAttribute("href")).toMatch(
      /\/api\/v1\/customer\/ai\/projects\/p-1\/usage\.csv\?period=\d{4}-\d{2}/,
    );
  });

  it("warns in the data-processing overview while requests leave the EU or operator details are missing", async () => {
    mockApi();
    renderPage(ProjectPage);
    await userEvent.click(await screen.findByRole("tab", { name: "Data processing" }));
    expect(await screen.findByText(/pass through places outside the EU\/EEA/)).toHaveTextContent(
      "Google Cloud us-central1 (Iowa, USA)",
    );
    expect(screen.getByText(/operator details are not published yet/)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "https://ionos.example/avv" })).toBeInTheDocument();
    expect(screen.getByText("Prompts and messages")).toBeInTheDocument();
  });
});
