"use client";
import { Tr, useT } from "@/components/tr";

import { AdminCreateForm, DataPanel, PortalHeading, useResource } from "@/components/portal-ui";
import { ConfirmDialog } from "@/components/confirm-dialog";
import { CollectionControls, useAdminCollection } from "@/components/admin/collection";
import { InvoiceDetails } from "@/components/invoice-details";
import { InvoiceDraftForm } from "@/components/admin/invoice-draft-form";
import { toast } from "sonner";
import { api } from "@/lib/api";
import type { Contract, Invoice, Node, Organization, ProviderCharge } from "@/lib/types";
import { useState } from "react";

export default function Page() {
  const tr = useT();
  const invoices = useAdminCollection<Invoice>("/admin/billing");
  const contracts = useAdminCollection<Contract>("/admin/contracts");
  const charges = useAdminCollection<ProviderCharge>("/admin/provider-charges");
  const customers = useResource<Organization[]>("/admin/customers?limit=200");
  const nodes = useResource<Node[]>("/admin/nodes?limit=200");
  const [pending, setPending] = useState<{ id: string; status: string } | null>(null);
  const [editing, setEditing] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function update(id: string, status: string) {
    setError("");
    setBusy(true);
    try {
      await api(`/admin/billing/${id}`, { method: "PATCH", body: JSON.stringify({ status, confirm: true }) });
      toast.success(tr("Invoice status updated"));
      await invoices.reload();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : tr("Unable to update invoice"));
    } finally {
      setBusy(false);
      setPending(null);
    }
  }

  return (
    <>
      <PortalHeading
        kicker="CONTROL PLANE / FINANCE"
        title="Billing"
        description="Record actual supplier costs, then review a draft before issuing. Provider costs are passed through once; extra customer charges are separate. No payment is collected."
      />
      {(error || invoices.error || charges.error || contracts.error) && (
        <p className="form-message form-error">
          {error || invoices.error || charges.error || contracts.error}
        </p>
      )}
      <CollectionControls controls={contracts.controls} id="contracts" sorts={["created_at", "status"]} />
      <DataPanel
        title="Service contracts"
        items={contracts.data}
        empty="No customer contracts recorded yet."
        render={(item) => (
          <div className="data-row" key={item.id}>
            <div>
              <strong>
                {customers.data?.find((customer) => customer.id === item.organization_id)?.name ||
                  item.organization_id.slice(0, 8)}
              </strong>
              <small>
                {item.starts_on} → {item.ends_on || <Tr>{"Open ended"}</Tr>}
              </small>
            </div>
            <span>{item.support_scope}</span>
            <strong>€{item.managed_monthly_eur} / month</strong>
          </div>
        )}
      />
      <AdminCreateForm
        endpoint="/admin/contracts"
        fields={[
          {
            name: "organization_id",
            label: "Customer",
            required: true,
            options: (customers.data || []).map((item) => ({ value: item.id, label: item.name })),
          },
          {
            name: "managed_monthly_eur",
            label: "Contracted managed fee (EUR / month)",
            type: "number",
            required: true,
          },
          { name: "starts_on", label: "Contract start", type: "date", required: true },
          { name: "ends_on", label: "Contract end (optional)", type: "date" },
          { name: "support_scope", label: "Contracted support scope", required: true },
        ]}
        onCreated={contracts.reload}
      />
      <CollectionControls controls={charges.controls} id="charges" sorts={["created_at", "period"]} />
      <DataPanel
        title="Provider charges"
        items={charges.data}
        empty="No provider invoice charges recorded yet."
        render={(item) => (
          <div className="data-row" key={item.id}>
            <div>
              <strong>{item.description}</strong>
              <small>
                {item.external_reference} · {item.period} · {item.category}
              </small>
            </div>
            <span>
              {nodes.data?.find((node) => node.id === item.node_id)?.name || item.node_id.slice(0, 8)}
            </span>
            <strong>€{item.amount_eur}</strong>
          </div>
        )}
      />
      <AdminCreateForm
        endpoint="/admin/provider-charges"
        fields={[
          {
            name: "node_id",
            label: "GPU node",
            required: true,
            options: (nodes.data || []).map((item) => ({ value: item.id, label: item.name })),
          },
          { name: "period", label: "Billing period (YYYY-MM)", required: true },
          {
            name: "category",
            label: "Provider cost category",
            required: true,
            options: [
              { value: "gpu", label: "GPU" },
              { value: "storage", label: "Storage" },
              { value: "network", label: "Network" },
              { value: "other", label: "Other" },
            ],
          },
          { name: "external_reference", label: "Provider invoice or line reference", required: true },
          { name: "description", label: "Charge description", required: true },
          { name: "amount_eur", label: "Actual provider amount (EUR)", type: "number", required: true },
        ]}
        onCreated={async () => {
          await charges.reload();
          await invoices.reload();
        }}
      />
      <CollectionControls
        controls={invoices.controls}
        sorts={["created_at", "period", "status"]}
        statuses={["draft", "issued", "void"]}
      />
      <DataPanel
        title="Invoice records"
        items={invoices.data}
        empty="No invoice records yet."
        render={(item) => (
          <article className="panel" key={item.id}>
            <h3>
              {customers.data?.find((customer) => customer.id === item.organization_id)?.name ||
                item.organization_id.slice(0, 8)}{" "}
              · {item.period}
            </h3>
            <InvoiceDetails invoice={item} />
            <div className="form-links">
              <label>
                <Tr>Invoice status for</Tr> {item.period}{" "}
                <select
                  aria-label={tr("Invoice status for {period}", { period: item.period })}
                  value={item.status}
                  disabled={busy || item.status === "void"}
                  onChange={(event) => setPending({ id: item.id, status: event.target.value })}
                >
                  <option value={item.status}>{item.status}</option>
                  {item.status === "draft" && (
                    <option value="issued">
                      <Tr>Issue</Tr>
                    </option>
                  )}
                  {item.status !== "void" && (
                    <option value="void">
                      <Tr>Void</Tr>
                    </option>
                  )}
                </select>
              </label>
              {item.status === "draft" && (
                <button
                  className="button button-secondary"
                  onClick={() => setEditing(editing === item.id ? null : item.id)}
                >
                  <Tr>Edit draft</Tr>
                </button>
              )}
            </div>
            {editing === item.id && item.status === "draft" && (
              <InvoiceDraftForm
                key={item.id}
                invoice={item}
                onSaved={() => {
                  setEditing(null);
                  void invoices.reload();
                }}
              />
            )}
          </article>
        )}
      />
      <AdminCreateForm
        endpoint="/admin/billing"
        fields={[
          {
            name: "organization_id",
            label: "Customer",
            required: true,
            options: (customers.data || []).map((item) => ({ value: item.id, label: item.name })),
          },
          { name: "period", label: "Billing period (YYYY-MM)", required: true },
          { name: "storage_eur", label: "Additional storage charge (EUR)", type: "number" },
          { name: "network_eur", label: "Additional network charge (EUR)", type: "number" },
          { name: "setup_eur", label: "One-time setup charge (EUR)", type: "number" },
          { name: "additional_eur", label: "Additional charge (EUR)", type: "number" },
          { name: "additional_description", label: "Additional charge description" },
        ]}
        onCreated={invoices.reload}
      />
      <ConfirmDialog
        open={pending !== null}
        onOpenChange={(open) => {
          if (!open) setPending(null);
        }}
        title="Change invoice status"
        description="Confirm this financial record change. Issuing refreshes the provider cost snapshot and makes the invoice visible to the customer. Voiding withdraws it. Neither action records a payment."
        onConfirm={() => {
          if (pending) void update(pending.id, pending.status);
        }}
      />
    </>
  );
}
