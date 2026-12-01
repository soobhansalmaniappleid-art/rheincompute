"use client";
import { Tr, useT } from "@/components/tr";
import { FormEvent, useState } from "react";
import { post } from "@/lib/api";
import { Button } from "@/components/ui/button";
import type { ModelSpec, Node, Organization } from "@/lib/types";

export function DeploymentForm({
  customers,
  nodes,
  models,
  onCreated,
}: {
  customers: Organization[];
  nodes: Node[];
  models: ModelSpec[];
  onCreated: () => Promise<void>;
}) {
  const tr = useT();
  const [customerId, setCustomerId] = useState("");
  const [modelId, setModelId] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const model = models.find((item) => item.id === modelId);
  async function create(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    const form = event.currentTarget;
    const values = Object.fromEntries(new FormData(form));
    try {
      await post("/admin/deployments", {
        ...values,
        model_spec_id: model?.id,
        model_id: model?.repository_id,
        model_revision: model?.revision,
        served_name: "customer-model",
        max_model_len: Number(values.max_model_len),
        tensor_parallel_size: Number(values.tensor_parallel_size),
        gpu_device_count: Number(values.gpu_device_count),
        gpu_memory_utilization: Number(values.gpu_memory_utilization),
      });
      form.reset();
      setCustomerId("");
      setModelId("");
      await onCreated();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : tr("Deployment plan failed"));
    } finally {
      setBusy(false);
    }
  }
  return (
    <form className="panel portal-form" onSubmit={create}>
      <h2>
        <Tr>Configure model deployment</Tr>
      </h2>
      <div className="field">
        <label htmlFor="plan_customer">
          <Tr>Customer</Tr>
        </label>
        <select
          id="plan_customer"
          name="organization_id"
          value={customerId}
          onChange={(event) => setCustomerId(event.target.value)}
          required
        >
          <option value="">
            <Tr>Select…</Tr>
          </option>
          {customers
            .filter((x) => x.status === "active")
            .map((x) => (
              <option key={x.id} value={x.id}>
                {x.name}
              </option>
            ))}
        </select>
      </div>
      <div className="field">
        <label htmlFor="plan_node">
          <Tr>Dedicated GPU node</Tr>
        </label>
        <select key={customerId} id="plan_node" name="node_id" required defaultValue="">
          <option value="">
            <Tr>Select…</Tr>
          </option>
          {nodes
            .filter((x) => x.organization_id === customerId)
            .map((x) => (
              <option key={x.id} value={x.id}>
                {x.name} · {x.gpu_count} × {x.gpu_model}
              </option>
            ))}
        </select>
      </div>
      <div className="field">
        <label htmlFor="plan_model">
          <Tr>Reviewed model</Tr>
        </label>
        <select id="plan_model" value={modelId} onChange={(event) => setModelId(event.target.value)} required>
          <option value="">
            <Tr>Select…</Tr>
          </option>
          {models
            .filter((x) => x.enabled)
            .map((x) => (
              <option key={x.id} value={x.id}>
                {x.name} · {x.revision || "default"}
              </option>
            ))}
        </select>
      </div>
      {model && (
        <p>
          {model.repository_id} <Tr>· revision</Tr> {model.revision || <Tr>{"repository default"}</Tr>}{" "}
          <Tr>· reviewed context ceiling</Tr> {model.max_context_length}
          <Tr>. GPU memory must be sized separately.</Tr>
        </p>
      )}
      <div className="field">
        <label htmlFor="plan_context">
          <Tr>Context length</Tr>
        </label>
        <input
          key={modelId}
          id="plan_context"
          name="max_model_len"
          type="number"
          min={128}
          max={model?.max_context_length || 10000000}
          defaultValue={Math.min(8192, model?.max_context_length || 8192)}
          required
        />
      </div>
      <div className="field">
        <label htmlFor="plan_gpu">
          <Tr>Allocated GPUs</Tr>
        </label>
        <input
          id="plan_gpu"
          name="gpu_device_count"
          type="number"
          min={1}
          max={64}
          defaultValue={1}
          required
        />
      </div>
      <div className="field">
        <label htmlFor="plan_tensor">
          <Tr>Tensor parallel size</Tr>
        </label>
        <input
          id="plan_tensor"
          name="tensor_parallel_size"
          type="number"
          min={1}
          max={64}
          defaultValue={1}
          required
        />
      </div>
      <div className="field">
        <label htmlFor="plan_memory">
          <Tr>GPU memory utilization limit</Tr>
        </label>
        <input
          id="plan_memory"
          name="gpu_memory_utilization"
          type="number"
          min={0.1}
          max={0.95}
          step={0.001}
          defaultValue={0.9}
          required
        />
      </div>
      {error && (
        <p className="form-message form-error" role="alert">
          {error}
        </p>
      )}
      <Button disabled={busy || models.length === 0}>
        <Tr>Create deployment plan ↗</Tr>
      </Button>
    </form>
  );
}
