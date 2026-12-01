"use client";
import { useState } from "react";
import Link from "next/link";
import { Plus, RefreshCw } from "lucide-react";
import { toast } from "sonner";
import { ConfirmDialog } from "@/components/confirm-dialog";
import { ResourceTable } from "@/components/console/resource-table";
import { StatusChip } from "@/components/console/status-chip";
import { Metric, PortalHeading, useResource } from "@/components/portal-ui";
import { Tr, useT } from "@/components/tr";
import { post } from "@/lib/api";
import { ACTIVE_STATUSES, RUNTIMES, TERMINABLE_STATUSES, euro } from "@/lib/compute";
import { useLanguage } from "@/lib/i18n";
import type { ComputeInstance, CreditAccount } from "@/lib/types";

export default function Page() {
  const tr = useT();
  const { language } = useLanguage();
  const instances = useResource<ComputeInstance[]>("/customer/compute/instances");
  const accounts = useResource<CreditAccount[]>("/customer/credits");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [pending, setPending] = useState<ComputeInstance | null>(null);
  const account = accounts.data?.[0];
  const enabled = accounts.data?.some((item) => item.compute_enabled) ?? false;
  const active = instances.data?.filter((item) => ACTIVE_STATUSES.includes(item.status)) ?? [];
  const hourly = active
    .filter((item) => item.status === "running")
    .reduce((sum, item) => sum + Number(item.hourly_price_eur), 0);

  async function terminate(item: ComputeInstance) {
    setError("");
    setBusy(true);
    try {
      await post(`/customer/compute/instances/${item.id}/terminate`, { confirm: true });
      await Promise.all([instances.reload(), accounts.reload()]);
      toast.success(tr("Termination requested; billing has stopped"));
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : tr("Could not terminate the instance"));
    } finally {
      setBusy(false);
      setPending(null);
    }
  }

  return (
    <>
      <PortalHeading
        kicker="CUSTOMER / COMPUTE"
        title="GPU instances"
        description="Dedicated GPU servers billed per second from prepaid credit. The hourly price is fixed when you order."
      />
      <div className="page-actions">
        {enabled ? (
          <Link href="/dashboard/compute/new" className="button button-primary">
            <Plus size={16} aria-hidden /> <Tr>Create instance</Tr>
          </Link>
        ) : null}
        <button
          type="button"
          className="button button-outline"
          onClick={() => Promise.all([instances.reload(), accounts.reload()])}
        >
          <RefreshCw size={15} aria-hidden /> <Tr>Refresh</Tr>
        </button>
        <Link href="/dashboard/credits" className="button button-outline">
          <Tr>Add credit</Tr>
        </Link>
      </div>
      {error && (
        <p className="form-message form-error" role="alert">
          {error}
        </p>
      )}
      {accounts.data && !enabled && (
        <p className="form-message" role="status">
          <Tr>
            Self-service compute is reviewed before activation. Ask support to enable it for your
            organization.
          </Tr>{" "}
          <Link href="/dashboard/support">
            <Tr>Contact support ↗</Tr>
          </Link>
        </p>
      )}
      <div className="metric-grid">
        <Metric label="Prepaid credit (EUR)" value={account ? euro(account.balance_eur) : "—"} />
        <Metric label="Active instances" value={instances.data ? active.length : "—"} />
        <Metric label="Current spend per hour" value={instances.data ? euro(hourly) : "—"} />
        <Metric
          label="Credit lasts at this rate"
          value={
            account && hourly > 0
              ? `${Math.floor(Number(account.balance_eur) / hourly)} ${tr("hours")}`
              : tr("No running instances")
          }
        />
      </div>
      <ResourceTable
        title="Instances"
        rows={instances.data}
        rowKey={(item) => item.id}
        empty="No GPU instances yet."
        search={(item) =>
          `${item.name} ${item.gpu ?? ""} ${item.region ?? ""} ${item.status} ${item.model_id ?? ""}`
        }
        columns={[
          {
            key: "name",
            header: "Name",
            sort: (item) => item.name,
            render: (item) => (
              <>
                <Link href={`/dashboard/compute/${item.id}`}>
                  <strong>{item.name}</strong>
                </Link>
                {item.model_id && <small>{item.model_id}</small>}
              </>
            ),
          },
          {
            key: "status",
            header: "Status",
            sort: (item) => item.status,
            render: (item) => (
              <>
                <StatusChip value={item.status} />
                {item.status_detail && <small>{tr(item.status_detail)}</small>}
              </>
            ),
          },
          { key: "gpu", header: "GPU", sort: (item) => item.gpu ?? "", render: (item) => item.gpu ?? "—" },
          {
            key: "region",
            header: "Region",
            sort: (item) => item.region ?? "",
            render: (item) => item.region ?? "—",
          },
          {
            key: "software",
            header: "Software",
            render: (item) => tr(RUNTIMES.find(([value]) => value === item.runtime)?.[1] ?? item.runtime),
          },
          {
            key: "connect",
            header: "Connect",
            render: (item) =>
              item.ssh_command ? (
                <button
                  type="button"
                  className="action-link"
                  title={tr("Copy")}
                  onClick={() =>
                    navigator.clipboard
                      ?.writeText(item.ssh_command!)
                      .then(() => toast.success(tr("Command copied")))
                  }
                >
                  <code>{item.ssh_command}</code>
                </button>
              ) : (
                "—"
              ),
          },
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
            render: (item) =>
              TERMINABLE_STATUSES.includes(item.status) ? (
                <button
                  className="action-link mutation-control"
                  disabled={busy}
                  onClick={() => setPending(item)}
                >
                  <Tr>Terminate</Tr>
                </button>
              ) : null,
          },
        ]}
      />
      <ConfirmDialog
        open={pending !== null}
        onOpenChange={(open) => !open && setPending(null)}
        title="Terminate GPU instance?"
        description="Billing stops now and the server and its local data are deleted. This cannot be undone."
        onConfirm={() => pending && terminate(pending)}
      />
    </>
  );
}
