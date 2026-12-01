"use client";
import { FormEvent, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { toast } from "sonner";
import { ResourceTable } from "@/components/console/resource-table";
import { StatusChip } from "@/components/console/status-chip";
import { Metric, PortalHeading, useResource } from "@/components/portal-ui";
import { NodeMetrics } from "@/components/nodes/metrics";
import { Tr, useT } from "@/components/tr";
import { Button } from "@/components/ui/button";
import { post } from "@/lib/api";
import { RUNTIMES, euro } from "@/lib/compute";
import { useLanguage } from "@/lib/i18n";
import type { ComputeDetail } from "@/lib/types";

const TABS = ["Overview", "Network", "Stats", "Billing", "Snapshots", "Activity"] as const;
type Tab = (typeof TABS)[number];

export default function Page() {
  const tr = useT();
  const { language } = useLanguage();
  const { id } = useParams<{ id: string }>();
  const { data, error, reload } = useResource<ComputeDetail>(`/customer/compute/instances/${id}`);
  const [tab, setTab] = useState<Tab>("Overview");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const when = (value: string | null) => (value ? new Date(value).toLocaleString(language) : "—");

  async function requestSnapshot(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setMessage("");
    setBusy(true);
    const form = event.currentTarget;
    const name = String(new FormData(form).get("name"));
    try {
      await post(`/customer/compute/instances/${id}/snapshots`, { name, confirm: true });
      form.reset();
      await reload();
      toast.success(tr("Snapshot requested"));
    } catch (cause) {
      setMessage(cause instanceof Error ? cause.message : tr("Could not request the snapshot"));
    } finally {
      setBusy(false);
    }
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
  const runtime = RUNTIMES.find(([value]) => value === data.runtime);
  return (
    <>
      <p style={{ marginTop: 24 }}>
        <Link href="/dashboard/compute">
          <Tr>← GPU instances</Tr>
        </Link>
      </p>
      <PortalHeading
        kicker="CUSTOMER / COMPUTE / INSTANCE"
        title={data.name}
        description={`${data.specs.gpu ?? ""} · ${data.region ?? ""} · ${data.specs.provider}`}
      />
      <div role="tablist" aria-label={tr("Instance sections")} className="node-tabs">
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
      {tab === "Overview" && (
        <section>
          <div className="metric-grid">
            <Metric label="Status" value={tr(data.status.replaceAll("_", " "))} />
            <Metric label="Price / hour" value={euro(data.hourly_price_eur)} />
            <Metric label="Spent on this instance" value={euro(data.charges.total_eur)} />
            <Metric label="Software" value={tr(runtime?.[1] ?? data.runtime)} />
          </div>
          <div className="panel">
            <h2>
              <Tr>Machine</Tr>
            </h2>
            <p>
              {data.specs.vram_gb} GB VRAM · {data.specs.cpu_cores} vCPU · {data.specs.ram_gb} GB RAM ·{" "}
              {data.specs.storage_gb} GB
            </p>
            {data.model_id && (
              <p>
                <Tr>Model:</Tr> {data.model_id}
              </p>
            )}
            <p>
              <Tr>Created</Tr>: {when(data.created_at)} · <Tr>Started</Tr>: {when(data.started_at)}
              {data.stopped_at && (
                <>
                  {" "}
                  · <Tr>Stopped</Tr>: {when(data.stopped_at)}
                </>
              )}
            </p>
            {data.status_detail && <p>{tr(data.status_detail)}</p>}
          </div>
          {data.managed && (
            <div className="panel">
              <h2>
                <Tr>Managed by RheinCompute</Tr>
              </h2>
              <ul>
                <li>
                  <Tr>We install the model and the API gateway.</Tr>
                </li>
                <li>
                  <Tr>We monitor the server and are alerted when it stops answering.</Tr>
                </li>
                <li>
                  <Tr>We apply updates and fix problems; you reach us through Support.</Tr>
                </li>
              </ul>
              <p>
                <Tr>
                  A single GPU server is not highly available. No uptime guarantee applies unless it is agreed
                  in writing.
                </Tr>
              </p>
            </div>
          )}
        </section>
      )}
      {tab === "Network" && (
        <section className="panel">
          <h2>
            <Tr>Network</Tr>
          </h2>
          {data.public_address ? (
            <dl className="data-list">
              <div className="data-row">
                <span>
                  <Tr>Public address</Tr>
                </span>
                <code>{data.public_address}</code>
                <span />
              </div>
              <div className="data-row">
                <span>
                  <Tr>SSH user</Tr>
                </span>
                <code>{data.ssh_user}</code>
                <span />
              </div>
              <div className="data-row">
                <span>
                  <Tr>Connect</Tr>
                </span>
                <code>{data.ssh_command ?? "—"}</code>
                <span />
              </div>
              <div className="data-row">
                <span>
                  <Tr>Region</Tr>
                </span>
                <span>{data.region}</span>
                <span />
              </div>
              <div className="data-row">
                <span>
                  <Tr>SSH keys installed</Tr>
                </span>
                <span>{data.ssh_key_count}</span>
                <span />
              </div>
            </dl>
          ) : (
            <p>
              <Tr>The address appears once the server is running.</Tr>
            </p>
          )}
          <p>
            <Tr>Firewall changes and additional ports are made by our team on request through Support.</Tr>
          </p>
        </section>
      )}
      {tab === "Stats" &&
        (data.node_id ? (
          <NodeMetrics base={`/customer/nodes/${data.node_id}`} />
        ) : (
          <section className="panel">
            <h2>
              <Tr>Stats</Tr>
            </h2>
            <p>
              <Tr>
                Hardware statistics are not connected yet. They appear once our team connects monitoring to
                this server; until then no values are shown.
              </Tr>
            </p>
          </section>
        ))}
      {tab === "Billing" && (
        <>
          <div className="metric-grid">
            <Metric label="Spent on this instance" value={euro(data.charges.total_eur)} />
            <Metric label="Price / hour" value={euro(data.hourly_price_eur)} />
          </div>
          <ResourceTable
            title="Charges"
            rows={data.charges.entries}
            rowKey={(row) => row.id}
            empty="Nothing has been charged yet. Billing starts when the server is running."
            columns={[
              { key: "date", header: "Date", render: (row) => when(row.created_at) },
              { key: "description", header: "Description", render: (row) => row.description },
              {
                key: "amount",
                header: "Amount",
                align: "end",
                sort: (row) => Number(row.amount_eur),
                render: (row) => euro(row.amount_eur, 4),
              },
            ]}
          />
        </>
      )}
      {tab === "Snapshots" && (
        <>
          <ResourceTable
            title="Snapshots"
            rows={data.snapshots}
            rowKey={(row) => row.id}
            empty="No snapshots yet."
            columns={[
              {
                key: "name",
                header: "Name",
                sort: (row) => row.name,
                render: (row) => <strong>{row.name}</strong>,
              },
              { key: "status", header: "Status", render: (row) => <StatusChip value={row.status} /> },
              {
                key: "detail",
                header: "Details",
                render: (row) =>
                  row.provider_reference ? <code>{row.provider_reference}</code> : row.note || "—",
              },
              { key: "created", header: "Requested", render: (row) => when(row.created_at) },
            ]}
          />
          {data.status === "running" ? (
            <form className="create-section" style={{ marginTop: 20 }} onSubmit={requestSnapshot}>
              <h2>
                <Tr>Request a snapshot</Tr>
              </h2>
              <p>
                <Tr>
                  Our team creates snapshots at the provider and confirms any storage cost with you first. Up
                  to two per instance.
                </Tr>
              </p>
              {message && (
                <p className="form-message form-error" role="alert">
                  {message}
                </p>
              )}
              <div className="field">
                <label htmlFor="snapshot-name">
                  <Tr>Snapshot name</Tr>
                </label>
                <input
                  id="snapshot-name"
                  name="name"
                  required
                  pattern="[A-Za-z0-9._-]{1,80}"
                  placeholder="before-upgrade"
                />
              </div>
              <Button disabled={busy}>{tr("Request snapshot ↗")}</Button>
            </form>
          ) : (
            <p className="form-message">
              <Tr>Snapshots can be requested while the instance is running.</Tr>
            </p>
          )}
        </>
      )}
      {tab === "Activity" && (
        <ResourceTable
          title="Activity"
          rows={data.events}
          rowKey={(row) => row.id}
          empty="No activity yet."
          columns={[
            {
              key: "date",
              header: "Date",
              sort: (row) => row.created_at,
              render: (row) => when(row.created_at),
            },
            { key: "message", header: "Event", render: (row) => tr(row.message) },
          ]}
        />
      )}
    </>
  );
}
