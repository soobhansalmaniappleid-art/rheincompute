"use client";
import { Tr, useT } from "@/components/tr";
import { useEffect, useState } from "react";
import { AdminCreateForm, DataPanel, PortalHeading, Status, useResource } from "@/components/portal-ui";
import { CollectionControls, useAdminCollection } from "@/components/admin/collection";
import { DeploymentForm } from "@/components/admin/deployment-form";
import { ConfirmDialog } from "@/components/confirm-dialog";
import { post } from "@/lib/api";
import type { AdminJob, Deployment, DeploymentEvent, ModelSpec, Node, Organization } from "@/lib/types";

function JobTimeline({ jobId }: { jobId: string }) {
  const { data, error, reload } = useResource<DeploymentEvent[]>(`/admin/jobs/${jobId}/events`);
  useEffect(() => {
    const timer = window.setInterval(() => void reload(), 10000);
    return () => window.clearInterval(timer);
  }, [reload]);
  return (
    <>
      {error && (
        <p className="form-message form-error" role="alert">
          {error}
        </p>
      )}
      <DataPanel
        title="Job lifecycle log"
        items={data}
        empty="No lifecycle events recorded yet."
        render={(event) => (
          <div className="data-row" key={event.id}>
            <div>
              <strong>{event.phase}</strong>
              <small>{event.message}</small>
            </div>
            <time>{new Date(event.created_at).toLocaleString()}</time>
          </div>
        )}
      />
    </>
  );
}

function StateHistory({ deploymentId }: { deploymentId: string }) {
  const { data, error, reload } = useResource<
    { id: string; previous_state: string | null; state: string; detail: string; created_at: string }[]
  >(`/admin/deployments/${deploymentId}/transitions`);
  useEffect(() => {
    const timer = window.setInterval(() => void reload(), 10000);
    return () => window.clearInterval(timer);
  }, [reload]);
  return (
    <>
      {error && <p role="alert">{error}</p>}
      <DataPanel
        title="Deployment state history"
        items={data}
        empty="No state transitions recorded."
        render={(item) => (
          <div className="data-row" key={item.id}>
            <div>
              <strong>
                {item.previous_state || <Tr>{"New"}</Tr>} → {item.state}
              </strong>
              <small>{item.detail}</small>
            </div>
            <time>{new Date(item.created_at).toLocaleString()}</time>
          </div>
        )}
      />
    </>
  );
}

export default function Page() {
  const tr = useT();
  const deployments = useAdminCollection<Deployment>("/admin/deployments");
  const jobs = useResource<AdminJob[]>("/admin/jobs");
  const nodes = useResource<Node[]>("/admin/nodes?limit=200");
  const customers = useResource<Organization[]>("/admin/customers?limit=200");
  const models = useResource<ModelSpec[]>("/admin/models?limit=200");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [jobId, setJobId] = useState<string | null>(null);
  const [historyId, setHistoryId] = useState<string | null>(null);
  const [pending, setPending] = useState<{ path: string; title: string } | null>(null);
  useEffect(() => {
    const timer = window.setInterval(() => {
      void deployments.reload();
      void jobs.reload();
      void nodes.reload();
    }, 10000);
    return () => window.clearInterval(timer);
  }, [deployments.reload, jobs.reload, nodes.reload]);
  async function apply() {
    if (!pending) return;
    setBusy(true);
    setError("");
    try {
      await post(pending.path, { confirm: true, request_id: crypto.randomUUID() });
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : tr("Infrastructure action failed"));
    } finally {
      await Promise.all([deployments.reload(), jobs.reload()]);
      setBusy(false);
    }
  }
  return (
    <>
      <PortalHeading
        kicker="CONTROL PLANE / DEPLOYMENT"
        title="Deployments"
        description="Deploy reviewed models to dedicated GPU nodes over the private management network."
      />
      {(error || deployments.error || jobs.error || models.error) && (
        <p className="form-message form-error" role="alert">
          {error || deployments.error || jobs.error || models.error}
        </p>
      )}
      <CollectionControls
        controls={deployments.controls}
        sorts={["created_at", "status"]}
        statuses={[
          "pending",
          "provisioning",
          "preparing",
          "deploying",
          "health_check",
          "running",
          "stopping",
          "stopped",
          "failed",
          "degraded",
        ]}
      />
      <DataPanel
        title="Deployment records"
        items={deployments.data}
        empty="No deployments match this view."
        render={(item) => (
          <div className="data-row" key={item.id}>
            <div>
              <strong>{item.served_name}</strong>
              <small>
                {item.model_id} <Tr>· revision</Tr> {item.model_revision || "default"}
              </small>
              <small>
                {item.max_model_len} <Tr>context ·</Tr> {item.tensor_parallel_size} <Tr>tensor parallel ·</Tr>{" "}
                {item.gpu_device_count} <Tr>GPU ·</Tr> {item.gpu_memory_utilization} <Tr>memory limit</Tr>
              </small>
            </div>
            <span>{nodes.data?.find((x) => x.id === item.node_id)?.name || item.node_id.slice(0, 8)}</span>
            <div>
              <Status value={item.status} />
              {["pending", "failed", "stopped", "degraded"].includes(item.status) && (
                <button
                  disabled={busy}
                  className="action-link"
                  onClick={() =>
                    setPending({
                      path: `/admin/deployments/${item.id}/deploy`,
                      title: "Deploy configured model",
                    })
                  }
                >
                  <Tr>Deploy ↗</Tr>
                </button>
              )}
              {["running", "stopped", "degraded"].includes(item.status) && (
                <button
                  disabled={busy}
                  className="action-link"
                  onClick={() =>
                    setPending({ path: `/admin/deployments/${item.id}/restart`, title: "Restart inference" })
                  }
                >
                  <Tr>Restart ↗</Tr>
                </button>
              )}
              {["running", "degraded"].includes(item.status) && (
                <button
                  disabled={busy}
                  className="action-link"
                  onClick={() =>
                    setPending({ path: `/admin/deployments/${item.id}/stop`, title: "Stop inference" })
                  }
                >
                  <Tr>Stop ↗</Tr>
                </button>
              )}
              <button className="button button-outline" onClick={() => setHistoryId(item.id)}>
                <Tr>State history</Tr>
              </button>
            </div>
          </div>
        )}
      />
      {historyId && <StateHistory key={historyId} deploymentId={historyId} />}
      <DataPanel
        title="Deployment and infrastructure jobs"
        items={jobs.data}
        empty="No jobs recorded yet."
        render={(job) => (
          <div className="data-row" key={job.id}>
            <div>
              <strong>
                {job.kind} <Tr>· attempt</Tr> {job.attempt}
              </strong>
              <small>{job.error || job.id}</small>
            </div>
            <span>{new Date(job.created_at).toLocaleString()}</span>
            <div>
              <Status value={job.status} />
              <button className="button button-outline" onClick={() => setJobId(job.id)}>
                <Tr>View log</Tr>
              </button>
              {job.status === "failed" &&
                job.attempt < 3 &&
                !jobs.data?.some((child) => child.retry_of_id === job.id) && (
                  <button
                    className="action-link"
                    disabled={busy}
                    onClick={() =>
                      setPending({
                        path: `/admin/jobs/${job.id}/retry`,
                        title: "Retry failed infrastructure job",
                      })
                    }
                  >
                    <Tr>Retry ↗</Tr>
                  </button>
                )}
            </div>
          </div>
        )}
      />
      {jobId && <JobTimeline key={jobId} jobId={jobId} />}
      <DeploymentForm
        customers={customers.data || []}
        nodes={nodes.data || []}
        models={models.data || []}
        onCreated={deployments.reload}
      />
      <DataPanel
        title="Reviewed model catalog"
        items={models.data}
        empty="Register an operator-reviewed model before planning deployment."
        render={(item) => (
          <div className="data-row" key={item.id}>
            <strong>{item.name}</strong>
            <span>{item.repository_id}</span>
            <small>{item.license_reference}</small>
          </div>
        )}
      />
      <AdminCreateForm
        endpoint="/admin/models"
        fields={[
          { name: "name", label: "Model name", required: true },
          { name: "repository_id", label: "Model repository ID", required: true },
          { name: "revision", label: "Reviewed revision or commit" },
          { name: "license_reference", label: "License and review reference", required: true },
          {
            name: "max_context_length",
            label: "Reviewed model context ceiling",
            type: "number",
            required: true,
          },
        ]}
        onCreated={models.reload}
      />
      <ConfirmDialog
        open={pending !== null}
        onOpenChange={(open) => {
          if (!open) setPending(null);
        }}
        title={pending?.title || "Infrastructure action"}
        description="This changes a real customer's service. Deploy/restart may interrupt requests; stop makes inference unavailable. Only reviewed node configuration will be used."
        onConfirm={() => void apply()}
      />
    </>
  );
}
