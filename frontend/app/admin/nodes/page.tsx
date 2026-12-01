"use client";
import { Tr, useT } from "@/components/tr";

import { useEffect, useState } from "react";
import { AdminCreateForm, DataPanel, PortalHeading, Status, useResource } from "@/components/portal-ui";
import { NodeAgentControls } from "@/components/admin/node-agent-controls";
import { RecordForm } from "@/components/admin/record-form";
import { nodeFields } from "@/components/admin/node-fields";
import { CollectionControls, useAdminCollection } from "@/components/admin/collection";
import { ConfirmDialog } from "@/components/confirm-dialog";
import { post } from "@/lib/api";
import type { GpuOffer, Node, NodeActionJob, Organization, Provider } from "@/lib/types";

export default function Page() {
  const tr = useT();
  const nodes = useAdminCollection<Node>("/admin/nodes");
  const [selected, setSelected] = useState<Node | null>(null);
  const [pending, setPending] = useState<{
    node: Node;
    action: "stop_inference" | "restart_inference" | "prepare_host";
  } | null>(null);
  const [busy, setBusy] = useState(false);
  const actions = useResource<NodeActionJob[]>("/admin/node-actions");
  const customers = useResource<Organization[]>("/admin/customers?limit=200");
  const providers = useResource<Provider[]>("/admin/providers?limit=200");
  const offers = useResource<GpuOffer[]>("/admin/offers?limit=200&sort_by=recorded_at");
  const [actionError, setActionError] = useState("");
  useEffect(() => {
    const timer = window.setInterval(() => {
      void nodes.reload();
      void actions.reload();
    }, 10000);
    return () => window.clearInterval(timer);
  }, []);

  async function runAction(node: Node, action: "stop_inference" | "restart_inference" | "prepare_host") {
    setActionError("");
    setBusy(true);
    try {
      await post(
        action === "prepare_host" ? `/admin/nodes/${node.id}/prepare` : `/admin/nodes/${node.id}/actions`,
        { action, confirm: true },
      );
      await Promise.all([nodes.reload(), actions.reload()]);
    } catch (cause) {
      setActionError(cause instanceof Error ? cause.message : tr("Node action failed"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <PortalHeading
        kicker="CONTROL PLANE / GPU NODES"
        title="GPU nodes"
        description="Dedicated servers assigned to a single customer organization."
      />
      {(nodes.error || actionError) && (
        <p className="form-message form-error">{nodes.error || actionError}</p>
      )}
      <CollectionControls
        controls={nodes.controls}
        statuses={["provisioning", "ready", "running", "stopped", "offline"]}
      />
      <DataPanel
        title="Registered nodes"
        items={nodes.data}
        empty="No GPU nodes registered yet."
        render={(item) => (
          <div className="data-row" key={item.id}>
            <div>
              <strong>{item.name}</strong>
              <small>
                {item.gpu_model} · {item.gpu_count} <Tr>GPU ·</Tr> {item.region}
              </small>
              <small>
                <Tr>Private:</Tr> {item.private_address || <Tr>{"not connected"}</Tr>} <Tr>· API:</Tr>{" "}
                {item.api_domain || <Tr>{"not configured"}</Tr>}
              </small>
            </div>
            <span>
              {customers.data?.find((customer) => customer.id === item.organization_id)?.name ||
                item.organization_id.slice(0, 8)}
            </span>
            <div>
              <Status value={item.status} />
              <button className="action-link" onClick={() => setSelected(item)}>
                <Tr>Edit node ↗</Tr>
              </button>
              {["provisioning", "stopped"].includes(item.status) && (
                <button
                  className="action-link"
                  disabled={busy}
                  onClick={() => setPending({ node: item, action: "prepare_host" })}
                >
                  <Tr>Prepare host ↗</Tr>
                </button>
              )}
              {["running", "offline", "stopped"].includes(item.status) && (
                <>
                  {item.status === "running" && (
                    <button
                      className="action-link"
                      disabled={busy}
                      onClick={() => setPending({ node: item, action: "stop_inference" })}
                    >
                      <Tr>Stop inference ↗</Tr>
                    </button>
                  )}
                  <button
                    className="action-link"
                    disabled={busy}
                    onClick={() => setPending({ node: item, action: "restart_inference" })}
                  >
                    <Tr>Restart inference ↗</Tr>
                  </button>
                </>
              )}
            </div>
          </div>
        )}
      />
      <DataPanel
        title="Node actions"
        items={actions.data}
        empty="No node actions requested yet."
        render={(item) => (
          <div className="data-row" key={item.id}>
            <div>
              <strong>{item.action.replaceAll("_", " ")}</strong>
              <small>{item.error || item.node_id}</small>
            </div>
            <span>{new Date(item.created_at).toLocaleString()}</span>
            <Status value={item.status} />
          </div>
        )}
      />
      {selected && <NodeAgentControls key={`agent-${selected.id}`} nodeId={selected.id} />}
      {selected && (
        <RecordForm
          key={selected.id}
          title="Edit registered node"
          endpoint={`/admin/nodes/${selected.id}`}
          initial={{ ...selected }}
          fields={nodeFields(customers.data || [], providers.data || [], offers.data || [])}
          onSaved={() => {
            setSelected(null);
            void nodes.reload();
          }}
        />
      )}
      <AdminCreateForm
        endpoint="/admin/nodes"
        fields={nodeFields(
          (customers.data || []).filter((x) => x.status === "active"),
          (providers.data || []).filter((x) => x.enabled),
          offers.data || [],
        )}
        onCreated={nodes.reload}
      />
      <ConfirmDialog
        open={pending !== null}
        onOpenChange={(open) => {
          if (!open) setPending(null);
        }}
        title={pending?.action === "prepare_host" ? "Prepare GPU host" : "Change inference service"}
        description={
          pending?.action === "prepare_host"
            ? "Apply reviewed OS, driver/runtime and firewall configuration over private SSH? A private reviewed host configuration file is required."
            : "This operation interrupts the customer's API service. Continue with the registered node?"
        }
        onConfirm={() => {
          if (pending) void runAction(pending.node, pending.action);
        }}
      />
    </>
  );
}
