"use client";
import { FormEvent, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { Download } from "lucide-react";
import { toast } from "sonner";
import { ConfirmDialog } from "@/components/confirm-dialog";
import { DataProcessing } from "@/components/ai-data-processing";
import { ResourceTable } from "@/components/console/resource-table";
import { StatusChip } from "@/components/console/status-chip";
import { Metric, PortalHeading, useResource } from "@/components/portal-ui";
import { Tr, useT } from "@/components/tr";
import { Button } from "@/components/ui/button";
import { api, post } from "@/lib/api";
import { euro } from "@/lib/compute";
import { useLanguage } from "@/lib/i18n";
import type { AiKey, AiProjectDetail, AiUsageRow } from "@/lib/types";

const TABS = ["Keys", "Usage", "Settings", "Data processing"] as const;
type Tab = (typeof TABS)[number];
type IssuedKey = AiKey & { secret: string; base_url: string };

function UsageTable({ title, rows }: { title: string; rows: AiUsageRow[] | null }) {
  return (
    <ResourceTable
      title={title}
      rows={rows}
      rowKey={(row) => row.label}
      empty="No requests in this month."
      columns={[
        {
          key: "label",
          header: "Name",
          sort: (row) => row.label,
          render: (row) => <strong>{row.label}</strong>,
        },
        {
          key: "requests",
          header: "Requests",
          align: "end",
          sort: (row) => row.requests,
          render: (row) => row.requests,
        },
        {
          key: "input",
          header: "Input tokens",
          align: "end",
          sort: (row) => row.input_tokens,
          render: (row) => row.input_tokens,
        },
        {
          key: "output",
          header: "Output tokens",
          align: "end",
          sort: (row) => row.output_tokens,
          render: (row) => row.output_tokens,
        },
        { key: "errors", header: "Errors", align: "end", render: (row) => row.errors },
        {
          key: "price",
          header: "Cost",
          align: "end",
          sort: (row) => Number(row.price_eur),
          render: (row) => euro(row.price_eur, 4),
        },
      ]}
    />
  );
}

export default function Page() {
  const tr = useT();
  const router = useRouter();
  const { language } = useLanguage();
  const { id } = useParams<{ id: string }>();
  const currentMonth = new Date().toISOString().slice(0, 7);
  const [period, setPeriod] = useState(currentMonth);
  const { data, error, reload } = useResource<AiProjectDetail>(
    `/customer/ai/projects/${id}?period=${period}`,
  );
  const [tab, setTab] = useState<Tab>("Keys");
  const [issued, setIssued] = useState<IssuedKey | null>(null);
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [revoking, setRevoking] = useState<AiKey | null>(null);
  const [archiving, setArchiving] = useState(false);
  const when = (value: string | null) => (value ? new Date(value).toLocaleString(language) : "—");

  async function run(action: () => Promise<unknown>, success: string) {
    setMessage("");
    setBusy(true);
    try {
      await action();
      await reload();
      toast.success(tr(success));
      return true;
    } catch (cause) {
      setMessage(cause instanceof Error ? cause.message : tr("Update failed"));
      return false;
    } finally {
      setBusy(false);
    }
  }

  async function createKey(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const label = String(new FormData(form).get("label"));
    await run(async () => {
      setIssued(await post<IssuedKey>(`/customer/ai/projects/${id}/keys`, { label }));
      form.reset();
    }, "Key created");
  }

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const values = Object.fromEntries(new FormData(event.currentTarget)) as Record<string, string>;
    await run(
      () =>
        api(`/customer/ai/projects/${id}`, {
          method: "PATCH",
          body: JSON.stringify({
            name: values.name,
            monthly_budget_eur: values.monthly_budget_eur || null,
            rpm_limit: Number(values.rpm_limit),
          }),
        }),
      "Project saved",
    );
  }

  if (error)
    return (
      <p className="form-message form-error" role="alert">
        {error}
      </p>
    );
  if (!data)
    return (
      <p role="status">
        <Tr>Loading…</Tr>
      </p>
    );
  const archived = Boolean(data.archived_at);
  return (
    <>
      <p style={{ marginTop: 24 }}>
        <Link href="/dashboard/ai">
          <Tr>← AI API</Tr>
        </Link>
      </p>
      <PortalHeading kicker="CUSTOMER / AI API / PROJECT" title={data.name} description={data.base_url} />
      {archived && (
        <p className="form-message" role="status">
          <Tr>This project is archived. Its keys no longer work.</Tr>
        </p>
      )}
      {message && (
        <p className="form-message form-error" role="alert">
          {message}
        </p>
      )}
      <div className="metric-grid">
        <Metric label="This month" value={euro(data.month_spend_eur, 4)} />
        <Metric
          label="Monthly budget"
          value={data.monthly_budget_eur ? euro(data.monthly_budget_eur) : tr("None")}
        />
        <Metric label="Active keys" value={data.active_keys} />
        <Metric label="Requests / minute" value={data.rpm_limit} />
      </div>
      <div role="tablist" aria-label={tr("Project sections")} className="node-tabs">
        {TABS.map((value) => (
          <button
            key={value}
            role="tab"
            type="button"
            className="button button-outline"
            aria-selected={value === tab}
            onClick={() => setTab(value)}
          >
            {tr(value)}
          </button>
        ))}
      </div>

      {tab === "Keys" && (
        <>
          {issued && (
            <section className="panel" role="status">
              <h2>
                <Tr>New key — copy it now</Tr>
              </h2>
              <p>
                <Tr>It is shown only once. We keep only a fingerprint.</Tr>
              </p>
              <code className="secret-display">{issued.secret}</code>
              <p>
                <Tr>Base URL:</Tr> <code>{issued.base_url}</code>
              </p>
              <div className="form-links">
                <button
                  type="button"
                  className="button button-outline"
                  onClick={() =>
                    void navigator.clipboard?.writeText(issued.secret).then(() => toast.success(tr("Copied")))
                  }
                >
                  <Tr>Copy key</Tr>
                </button>
                <button type="button" className="button button-outline" onClick={() => setIssued(null)}>
                  <Tr>Done</Tr>
                </button>
              </div>
            </section>
          )}
          <ResourceTable
            title="Keys"
            rows={data.keys}
            rowKey={(row) => row.id}
            empty="No keys yet."
            columns={[
              {
                key: "label",
                header: "Name",
                sort: (row) => row.label,
                render: (row) => <strong>{row.label}</strong>,
              },
              { key: "prefix", header: "Key", render: (row) => <code>{row.prefix}…</code> },
              { key: "created", header: "Created", render: (row) => when(row.created_at) },
              { key: "used", header: "Last used", render: (row) => when(row.last_used_at) },
              {
                key: "status",
                header: "Status",
                render: (row) => <StatusChip value={row.revoked_at ? "revoked" : "active"} />,
              },
              {
                key: "actions",
                header: "",
                align: "end",
                render: (row) =>
                  row.revoked_at ? null : (
                    <button type="button" className="button button-outline" onClick={() => setRevoking(row)}>
                      <Tr>Revoke</Tr>
                    </button>
                  ),
              },
            ]}
          />
          {!archived && (
            <form className="create-section" style={{ marginTop: 20 }} onSubmit={createKey}>
              <h2>
                <Tr>New key</Tr>
              </h2>
              <div className="field">
                <label htmlFor="key-label">
                  <Tr>Key name (for example the application)</Tr>
                </label>
                <input id="key-label" name="label" required minLength={2} maxLength={120} />
              </div>
              <Button disabled={busy}>{tr("Create key")}</Button>
            </form>
          )}
        </>
      )}

      {tab === "Usage" && (
        <>
          <div className="form-links" style={{ margin: "16px 0" }}>
            <input
              type="month"
              className="rt-select"
              value={period}
              max={currentMonth}
              onChange={(event) => event.target.value && setPeriod(event.target.value)}
              aria-label={tr("Month")}
            />
            <a
              className="button button-outline"
              href={`/api/v1/customer/ai/projects/${id}/usage.csv?period=${period}`}
              download
            >
              <Download size={15} aria-hidden /> <Tr>CSV</Tr>
            </a>
          </div>
          <div className="metric-grid">
            <Metric label="Requests" value={data.usage.total.requests} />
            <Metric label="Input tokens" value={data.usage.total.input_tokens} />
            <Metric label="Output tokens" value={data.usage.total.output_tokens} />
            <Metric label="Cost" value={euro(data.usage.total.price_eur, 4)} />
          </div>
          <UsageTable title="By model" rows={data.usage.by_model} />
          <UsageTable title="By key" rows={data.usage.by_key} />
        </>
      )}

      {tab === "Settings" && (
        <>
          <form className="create-section" style={{ marginTop: 20 }} onSubmit={save}>
            <h2>
              <Tr>Limits</Tr>
            </h2>
            <div className="field">
              <label htmlFor="project-name">
                <Tr>Project name</Tr>
              </label>
              <input
                id="project-name"
                name="name"
                defaultValue={data.name}
                required
                minLength={2}
                maxLength={120}
              />
            </div>
            <div className="field">
              <label htmlFor="project-budget">
                <Tr>Monthly budget in EUR (optional)</Tr>
              </label>
              <input
                id="project-budget"
                name="monthly_budget_eur"
                type="number"
                min="0.01"
                step="0.01"
                defaultValue={data.monthly_budget_eur ?? ""}
              />
            </div>
            <div className="field">
              <label htmlFor="project-rpm">
                <Tr>Requests per minute per key</Tr>
              </label>
              <input
                id="project-rpm"
                name="rpm_limit"
                type="number"
                min="1"
                max="600"
                defaultValue={data.rpm_limit}
              />
            </div>
            <p>
              <Tr>
                When the budget is used up, requests are refused until the next month or until you raise it.
              </Tr>
            </p>
            <Button disabled={busy || archived}>{tr("Save")}</Button>
          </form>
          {!archived && (
            <section className="panel">
              <h2>
                <Tr>Archive project</Tr>
              </h2>
              <p>
                <Tr>Archiving revokes all keys of this project. Usage history stays available.</Tr>
              </p>
              <button type="button" className="button button-outline" onClick={() => setArchiving(true)}>
                <Tr>Archive</Tr>
              </button>
            </section>
          )}
        </>
      )}

      {tab === "Data processing" && <DataProcessing projectId={id} />}

      <ConfirmDialog
        open={revoking !== null}
        onOpenChange={(open) => !open && setRevoking(null)}
        title="Revoke key"
        description="Applications using this key stop working immediately."
        onConfirm={() => {
          const key = revoking;
          setRevoking(null);
          if (key) void run(() => post(`/customer/ai/keys/${key.id}/revoke`, {}), "Key revoked");
        }}
      />
      <ConfirmDialog
        open={archiving}
        onOpenChange={setArchiving}
        title="Archive project"
        description="All keys of this project stop working immediately."
        onConfirm={() => {
          setArchiving(false);
          void run(() => post(`/customer/ai/projects/${id}/archive`, {}), "Project archived").then(
            (done) => done && router.push("/dashboard/ai"),
          );
        }}
      />
    </>
  );
}
