"use client";
import { FormEvent, useState } from "react";
import Link from "next/link";
import { toast } from "sonner";
import { ResourceTable } from "@/components/console/resource-table";
import { Metric, PortalHeading, useResource } from "@/components/portal-ui";
import { Tr, useT } from "@/components/tr";
import { Button } from "@/components/ui/button";
import { post } from "@/lib/api";
import { euro } from "@/lib/compute";
import { ModelTable } from "@/components/ai-models";
import type { AiOverview, AiProject } from "@/lib/types";

export default function Page() {
  const tr = useT();
  const overview = useResource<AiOverview>("/customer/ai/overview");
  const projects = useResource<AiProject[]>("/customer/ai/projects");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const organizations = overview.data?.organizations ?? [];
  const enabled = organizations.some((item) => item.enabled);
  const credit = organizations.reduce((sum, item) => sum + Number(item.available_credit_eur), 0);
  const example = overview.data?.models.find((item) => item.kind === "chat")?.alias ?? "MODEL";

  async function create(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setMessage("");
    setBusy(true);
    const form = event.currentTarget;
    const values = Object.fromEntries(new FormData(form)) as Record<string, string>;
    try {
      await post("/customer/ai/projects", {
        organization_id: values.organization_id || organizations[0]?.id,
        name: values.name,
        monthly_budget_eur: values.monthly_budget_eur || null,
        rpm_limit: Number(values.rpm_limit || 60),
      });
      form.reset();
      await projects.reload();
      toast.success(tr("Project created"));
    } catch (cause) {
      setMessage(cause instanceof Error ? cause.message : tr("Could not create the project"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <PortalHeading
        kicker="CUSTOMER / AI API"
        title="AI API"
        description="One OpenAI-compatible endpoint for models hosted by EU providers. Create a project per end customer to get separate keys, budgets, usage reports and a data-processing overview."
      />
      {overview.error && (
        <p className="form-message form-error" role="alert">
          {overview.error}
        </p>
      )}
      {overview.data && !enabled && (
        <p className="form-message" role="status">
          <Tr>
            The AI API is activated after a short review. You can prepare projects and keys now; requests are
            accepted once your organization is enabled. Contact Support to start the review.
          </Tr>
        </p>
      )}
      <div className="metric-grid">
        <Metric label="Available credit" value={euro(credit)} />
        <Metric label="Models" value={overview.data?.models.length ?? "—"} />
        <Metric label="Projects" value={projects.data?.length ?? "—"} />
      </div>
      <section className="panel">
        <h2>
          <Tr>Endpoint</Tr>
        </h2>
        <p>
          <Tr>Use any OpenAI-compatible SDK with this base URL and a project key.</Tr>
        </p>
        <code className="secret-display">{overview.data?.base_url ?? "…"}</code>
        <pre className="code-sample">
          {`curl ${overview.data?.base_url ?? ""}/chat/completions \\
  -H "Authorization: Bearer $RHEINCOMPUTE_API_KEY" \\
  -H "Content-Type: application/json" \\
  -d '{"model": "${example}", "messages": [{"role": "user", "content": "Hallo"}]}'`}
        </pre>
        <p>
          <Tr>
            Prompts and answers pass through and are not stored. Usage is billed per token from your prepaid
            credit.
          </Tr>{" "}
          <Link href="/dashboard/credits">
            <Tr>Top up credit</Tr>
          </Link>
        </p>
      </section>
      <ModelTable models={overview.data?.models ?? null} />
      <ResourceTable
        title="Projects"
        rows={projects.data}
        rowKey={(row) => row.id}
        empty="No projects yet. Create one per end customer."
        search={(row) => row.name}
        columns={[
          {
            key: "name",
            header: "Project",
            sort: (row) => row.name,
            render: (row) => (
              <Link href={`/dashboard/ai/${row.id}`}>
                <strong>{row.name}</strong>
              </Link>
            ),
          },
          { key: "keys", header: "Active keys", align: "end", render: (row) => row.active_keys },
          {
            key: "spend",
            header: "This month",
            align: "end",
            sort: (row) => Number(row.month_spend_eur),
            render: (row) => euro(row.month_spend_eur, 4),
          },
          {
            key: "budget",
            header: "Monthly budget",
            align: "end",
            render: (row) => (row.monthly_budget_eur ? euro(row.monthly_budget_eur) : tr("None")),
          },
          { key: "rpm", header: "Requests / minute", align: "end", render: (row) => row.rpm_limit },
        ]}
      />
      <form className="create-section" style={{ marginTop: 20 }} onSubmit={create}>
        <h2>
          <Tr>New project</Tr>
        </h2>
        {message && (
          <p className="form-message form-error" role="alert">
            {message}
          </p>
        )}
        {organizations.length > 1 && (
          <div className="field">
            <label htmlFor="ai-organization">
              <Tr>Organization</Tr>
            </label>
            <select id="ai-organization" name="organization_id" required>
              {organizations.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.name}
                </option>
              ))}
            </select>
          </div>
        )}
        <div className="field">
          <label htmlFor="ai-name">
            <Tr>Project name (for example the end customer)</Tr>
          </label>
          <input id="ai-name" name="name" required minLength={2} maxLength={120} />
        </div>
        <div className="field">
          <label htmlFor="ai-budget">
            <Tr>Monthly budget in EUR (optional)</Tr>
          </label>
          <input id="ai-budget" name="monthly_budget_eur" type="number" min="0.01" step="0.01" />
        </div>
        <div className="field">
          <label htmlFor="ai-rpm">
            <Tr>Requests per minute per key</Tr>
          </label>
          <input id="ai-rpm" name="rpm_limit" type="number" min="1" max="600" defaultValue={60} />
        </div>
        <Button disabled={busy || organizations.length === 0}>{tr("Create project")}</Button>
      </form>
    </>
  );
}
