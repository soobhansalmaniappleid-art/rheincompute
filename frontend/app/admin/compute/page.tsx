"use client";
import { FormEvent, useState } from "react";
import { toast } from "sonner";
import { ConfirmDialog } from "@/components/confirm-dialog";
import { ResourceTable } from "@/components/console/resource-table";
import { StatusChip } from "@/components/console/status-chip";
import { PortalHeading, useResource } from "@/components/portal-ui";
import { Tr, useT } from "@/components/tr";
import { api, post } from "@/lib/api";
import { euro } from "@/lib/compute";
import { useLanguage } from "@/lib/i18n";
import type { ComputeInstance, ComputeSnapshot, GpuOffer, Organization } from "@/lib/types";

const STATUSES = ["awaiting_operator", "running", "terminating", "", "terminated", "cancelled", "failed"];

function values(event: FormEvent<HTMLFormElement>) {
  event.preventDefault();
  return Object.fromEntries(new FormData(event.currentTarget)) as Record<string, string>;
}

export default function Page() {
  const tr = useT();
  const { language } = useLanguage();
  const [filter, setFilter] = useState("awaiting_operator");
  const instances = useResource<ComputeInstance[]>(
    `/admin/compute/instances${filter ? `?status=${filter}` : ""}`,
  );
  const organizations = useResource<Organization[]>("/admin/customers?limit=100");
  const offers = useResource<GpuOffer[]>("/admin/offers?limit=100");
  const snapshots = useResource<ComputeSnapshot[]>("/admin/compute/snapshots");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [confirming, setConfirming] = useState<ComputeInstance | null>(null);
  const organizationName = (id: string) => organizations.data?.find((org) => org.id === id)?.name ?? id;

  async function run(action: () => Promise<unknown>, success: string, form?: HTMLFormElement) {
    setError("");
    setBusy(true);
    try {
      await action();
      form?.reset();
      await Promise.all([instances.reload(), organizations.reload(), offers.reload(), snapshots.reload()]);
      toast.success(tr(success));
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : tr("Update failed"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <PortalHeading
        kicker="CONTROL PLANE / COMPUTE"
        title="Self-service compute"
        description="Fulfil GPU orders, confirm provider deletions, enable organizations and record prepaid credit."
      />
      {error && (
        <p className="form-message form-error" role="alert">
          {error}
        </p>
      )}
      <ResourceTable
        title="GPU instances"
        rows={instances.data}
        rowKey={(item) => item.id}
        empty="No instances match this view."
        search={(item) =>
          `${item.name} ${organizationName(item.organization_id)} ${item.gpu ?? ""} ${item.provider_server_id ?? ""}`
        }
        toolbar={
          <select
            aria-label={tr("Filter by status")}
            value={filter}
            onChange={(event) => setFilter(event.target.value)}
            className="rt-select"
          >
            {STATUSES.map((value) => (
              <option value={value} key={value || "all"}>
                {value ? tr(value.replaceAll("_", " ")) : tr("All")}
              </option>
            ))}
          </select>
        }
        columns={[
          {
            key: "name",
            header: "Name",
            sort: (item) => item.name,
            render: (item) => (
              <>
                <strong>{item.name}</strong>
                <small>{organizationName(item.organization_id)}</small>
              </>
            ),
          },
          {
            key: "status",
            header: "Status",
            sort: (item) => item.status,
            render: (item) => <StatusChip value={item.status} />,
          },
          {
            key: "gpu",
            header: "GPU",
            render: (item) => (
              <>
                {item.gpu ?? "—"}
                <small>{item.region}</small>
              </>
            ),
          },
          {
            key: "software",
            header: "Software",
            render: (item) =>
              `${item.managed ? "MANAGED · " : ""}${item.runtime}${item.model_id ? ` · ${item.model_id}` : ""}`,
          },
          { key: "server", header: "Provider server", render: (item) => item.provider_server_id ?? "—" },
          {
            key: "price",
            header: "Price / hour",
            align: "end",
            sort: (item) => Number(item.hourly_price_eur),
            render: (item) => euro(item.hourly_price_eur),
          },
          {
            key: "created",
            header: "Created",
            sort: (item) => item.created_at,
            render: (item) => new Date(item.created_at).toLocaleString(language),
          },
          {
            key: "actions",
            header: "",
            align: "end",
            render: (item) => (
              <div className="rt-actions mutation-control">
                {item.status === "awaiting_operator" && (
                  <>
                    <form
                      className="rt-actions"
                      onSubmit={(event) => {
                        const data = values(event);
                        const form = event.currentTarget;
                        run(
                          () =>
                            post(`/admin/compute/instances/${item.id}/fulfill`, {
                              provider_server_id: data.provider_server_id,
                              public_address: data.public_address,
                              ssh_user: data.ssh_user || "root",
                            }),
                          "Instance marked running; billing started",
                          form,
                        );
                      }}
                    >
                      <input
                        name="provider_server_id"
                        required
                        placeholder={tr("Provider server ID")}
                        aria-label={tr("Provider server ID")}
                      />
                      <input
                        name="public_address"
                        required
                        placeholder={tr("Public address")}
                        aria-label={tr("Public address")}
                      />
                      <input name="ssh_user" defaultValue="root" size={7} aria-label={tr("SSH user")} />
                      <button className="action-link" disabled={busy}>
                        <Tr>Mark running ↗</Tr>
                      </button>
                    </form>
                    <form
                      className="rt-actions"
                      onSubmit={(event) => {
                        const data = values(event);
                        run(
                          () => post(`/admin/compute/instances/${item.id}/fail`, data),
                          "Order marked failed",
                        );
                      }}
                    >
                      <input
                        name="reason"
                        required
                        minLength={3}
                        placeholder={tr("Reason the order failed")}
                        aria-label={tr("Reason the order failed")}
                      />
                      <button className="action-link" disabled={busy}>
                        <Tr>Mark failed</Tr>
                      </button>
                    </form>
                  </>
                )}
                {item.status === "awaiting_operator" && item.authorized_keys && (
                  <button
                    type="button"
                    className="action-link"
                    onClick={() =>
                      navigator.clipboard
                        ?.writeText(item.authorized_keys! + "\n")
                        .then(() => toast.success(tr("authorized_keys copied")))
                    }
                  >
                    {tr("Copy SSH keys ({count})", { count: item.ssh_key_count })}
                  </button>
                )}
                {item.status === "running" && (
                  <form
                    className="rt-actions"
                    onSubmit={(event) => {
                      const data = values(event);
                      run(
                        () =>
                          api(`/admin/compute/instances/${item.id}/node`, {
                            method: "PATCH",
                            body: JSON.stringify({ node_id: data.node_id.trim() || null }),
                          }),
                        "Monitoring link updated",
                      );
                    }}
                  >
                    <input
                      name="node_id"
                      defaultValue={item.node_id ?? ""}
                      placeholder={tr("Monitored node ID")}
                      aria-label={tr("Monitored node ID")}
                    />
                    <button className="action-link" disabled={busy}>
                      <Tr>Link monitoring ↗</Tr>
                    </button>
                  </form>
                )}
                {item.status === "terminating" && (
                  <button className="action-link" disabled={busy} onClick={() => setConfirming(item)}>
                    <Tr>Confirm provider server deleted</Tr>
                  </button>
                )}
              </div>
            ),
          },
        ]}
      />
      <ResourceTable
        title="Snapshot requests"
        rows={snapshots.data}
        rowKey={(row) => row.id}
        empty="No snapshot requests are waiting."
        columns={[
          {
            key: "name",
            header: "Snapshot",
            render: (row) => (
              <>
                <strong>{row.name}</strong>
                <small>{row.instance_name}</small>
              </>
            ),
          },
          {
            key: "created",
            header: "Requested",
            render: (row) => new Date(row.created_at).toLocaleString(language),
          },
          {
            key: "actions",
            header: "",
            align: "end",
            render: (row) => (
              <div className="rt-actions mutation-control">
                <form
                  className="rt-actions"
                  onSubmit={(event) => {
                    const data = values(event);
                    run(
                      () =>
                        post(`/admin/compute/snapshots/${row.id}/complete`, {
                          provider_reference: data.provider_reference,
                        }),
                      "Snapshot recorded",
                    );
                  }}
                >
                  <input
                    name="provider_reference"
                    required
                    placeholder={tr("Provider snapshot ID")}
                    aria-label={tr("Provider snapshot ID")}
                  />
                  <button className="action-link" disabled={busy}>
                    <Tr>Mark created ↗</Tr>
                  </button>
                </form>
                <form
                  className="rt-actions"
                  onSubmit={(event) => {
                    const data = values(event);
                    run(
                      () => post(`/admin/compute/snapshots/${row.id}/decline`, { reason: data.reason }),
                      "Snapshot declined",
                    );
                  }}
                >
                  <input
                    name="reason"
                    required
                    minLength={3}
                    placeholder={tr("Reason for declining")}
                    aria-label={tr("Reason for declining")}
                  />
                  <button className="action-link" disabled={busy}>
                    <Tr>Decline</Tr>
                  </button>
                </form>
              </div>
            ),
          },
        ]}
      />
      <ResourceTable
        title="Organizations"
        rows={organizations.data}
        rowKey={(org) => org.id}
        empty="No organizations registered yet."
        search={(org) => org.name}
        columns={[
          {
            key: "name",
            header: "Organization",
            sort: (org) => org.name,
            render: (org) => <strong>{org.name}</strong>,
          },
          {
            key: "compute",
            header: "Self-service compute",
            sort: (org) => (org.compute_enabled ? 1 : 0),
            render: (org) => <StatusChip value={org.compute_enabled ? "enabled" : "disabled"} />,
          },
          {
            key: "credit",
            header: "Record credit",
            align: "end",
            render: (org) => (
              <form
                className="rt-actions mutation-control"
                onSubmit={(event) => {
                  const data = values(event);
                  const form = event.currentTarget;
                  run(
                    () =>
                      post(`/admin/organizations/${org.id}/credits`, {
                        ...data,
                        reference: data.reference || null,
                      }),
                    "Credit recorded",
                    form,
                  );
                }}
              >
                <select name="kind" defaultValue="topup" aria-label={tr("Entry type")}>
                  <option value="topup">{tr("Top-up (payment received)")}</option>
                  <option value="adjustment">{tr("Adjustment")}</option>
                </select>
                <input
                  name="amount_eur"
                  required
                  inputMode="decimal"
                  placeholder="EUR"
                  aria-label="EUR"
                  size={7}
                />
                <input
                  name="reference"
                  placeholder={tr("Payment reference")}
                  aria-label={tr("Payment reference")}
                />
                <input
                  name="description"
                  required
                  minLength={3}
                  placeholder={tr("Description")}
                  aria-label={tr("Description")}
                />
                <button className="action-link" disabled={busy}>
                  <Tr>Record credit ↗</Tr>
                </button>
              </form>
            ),
          },
          {
            key: "keys",
            header: "API key cap",
            align: "end",
            render: (org) => (
              <form
                className="rt-actions mutation-control"
                onSubmit={(event) => {
                  const data = values(event);
                  run(
                    () =>
                      api(`/admin/organizations/${org.id}/key-limit`, {
                        method: "PATCH",
                        body: JSON.stringify({ max_active_keys: Number(data.max_active_keys) }),
                      }),
                    "Key cap updated",
                  );
                }}
              >
                <input
                  name="max_active_keys"
                  type="number"
                  min={1}
                  max={500}
                  defaultValue={org.max_active_keys ?? 5}
                  aria-label={tr("API key cap")}
                  style={{ width: 70 }}
                />
                <button className="action-link" disabled={busy}>
                  <Tr>Save ↗</Tr>
                </button>
              </form>
            ),
          },
          {
            key: "toggle",
            header: "",
            align: "end",
            render: (org) => (
              <button
                className="action-link mutation-control"
                disabled={busy}
                onClick={() =>
                  run(
                    () =>
                      api(`/admin/organizations/${org.id}/compute`, {
                        method: "PATCH",
                        body: JSON.stringify({ enabled: !org.compute_enabled }),
                      }),
                    org.compute_enabled ? "Compute access disabled" : "Compute access enabled",
                  )
                }
              >
                {org.compute_enabled ? tr("Disable compute") : tr("Enable compute")}
              </button>
            ),
          },
        ]}
      />
      <ResourceTable
        title="Offers for self-service"
        rows={offers.data}
        rowKey={(offer) => offer.id}
        empty="No GPU offers recorded yet. Record verified offers under Providers first."
        search={(offer) => `${offer.gpu_model} ${offer.region} ${offer.name}`}
        columns={[
          {
            key: "gpu",
            header: "GPU",
            sort: (offer) => offer.gpu_model,
            render: (offer) => (
              <>
                <strong>
                  {offer.gpu_count}× {offer.gpu_model}
                </strong>
                <small>
                  {offer.region} · {offer.name}
                </small>
              </>
            ),
          },
          {
            key: "cost",
            header: "Provider cost / h",
            align: "end",
            sort: (offer) => Number(offer.hourly_cost_eur),
            render: (offer) => euro(offer.hourly_cost_eur),
          },
          {
            key: "price",
            header: "Customer price / h",
            align: "end",
            render: (offer) => (offer.customer_hourly_eur ? euro(offer.customer_hourly_eur) : "—"),
          },
          {
            key: "published",
            header: "Status",
            render: (offer) => <StatusChip value={offer.self_service ? "published" : "draft"} />,
          },
          {
            key: "edit",
            header: "",
            align: "end",
            render: (offer) => (
              <form
                className="rt-actions mutation-control"
                onSubmit={(event) => {
                  const data = values(event);
                  run(
                    () =>
                      api(`/admin/offers/${offer.id}/publication`, {
                        method: "PATCH",
                        body: JSON.stringify({
                          self_service: data.self_service === "on",
                          customer_hourly_eur: data.customer_hourly_eur || null,
                          provider_sku: data.provider_sku || null,
                          show_breakdown: data.show_breakdown === "on",
                        }),
                      }),
                    "Offer publication updated",
                  );
                }}
              >
                <input
                  name="customer_hourly_eur"
                  inputMode="decimal"
                  size={8}
                  defaultValue={offer.customer_hourly_eur ?? ""}
                  placeholder={tr("Customer price EUR/h")}
                  aria-label={tr("Customer price EUR/h")}
                />
                <input
                  name="provider_sku"
                  size={10}
                  defaultValue={offer.provider_sku ?? ""}
                  placeholder={tr("Provider SKU")}
                  aria-label={tr("Provider SKU")}
                />
                <label>
                  <input type="checkbox" name="self_service" defaultChecked={offer.self_service} />{" "}
                  <Tr>Sell to customers</Tr>
                </label>
                <label title={tr("Shows provider cost and our fee on the public pricing page")}>
                  <input type="checkbox" name="show_breakdown" defaultChecked={offer.show_breakdown} />{" "}
                  <Tr>Show cost breakdown publicly</Tr>
                </label>
                <button className="action-link" disabled={busy}>
                  <Tr>Save ↗</Tr>
                </button>
              </form>
            ),
          },
        ]}
      />
      <ConfirmDialog
        open={confirming !== null}
        onOpenChange={(open) => !open && setConfirming(null)}
        title="Confirm provider deletion?"
        description="Only confirm after the server is deleted at the provider. Customer billing already stopped when termination was requested."
        onConfirm={() =>
          confirming &&
          run(
            () => post(`/admin/compute/instances/${confirming.id}/confirm-terminated`, { confirm: true }),
            "Instance terminated",
          ).finally(() => setConfirming(null))
        }
      />
    </>
  );
}
