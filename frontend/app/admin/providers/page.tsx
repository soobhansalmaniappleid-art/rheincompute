"use client";
import { Tr, useT } from "@/components/tr";

import { FormEvent, useState } from "react";
import { AdminCreateForm, DataPanel, PortalHeading, useResource } from "@/components/portal-ui";
import { RecordForm } from "@/components/admin/record-form";
import { CollectionControls, useAdminCollection } from "@/components/admin/collection";
import { post } from "@/lib/api";
import type { GpuOffer, Provider } from "@/lib/types";

export default function Page() {
  const tr = useT();
  const { data, error, reload, controls } = useAdminCollection<Provider>("/admin/providers", "updated_at");
  const [selectedProvider, setSelectedProvider] = useState<Provider | null>(null);
  const offers = useAdminCollection<GpuOffer>("/admin/offers", "recorded_at");
  const [message, setMessage] = useState("");

  async function saveOffer(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setMessage("");
    const form = event.currentTarget;
    const values = Object.fromEntries(new FormData(form));
    const payload = {
      ...values,
      gpu_count: Number(values.gpu_count),
      vram_gb: Number(values.vram_gb),
      cpu_cores: Number(values.cpu_cores),
      ram_gb: Number(values.ram_gb),
      storage_gb: Number(values.storage_gb),
      hourly_cost_eur: Number(values.hourly_cost_eur),
    };
    try {
      await post(`/admin/providers/${values.provider_id}/offers`, payload);
      form.reset();
      await offers.reload();
      setMessage(tr("Provider offer recorded with its source reference."));
    } catch (cause) {
      setMessage(cause instanceof Error ? cause.message : tr("Unable to record offer"));
    }
  }

  async function saveCredential(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setMessage("");
    const form = event.currentTarget;
    const values = Object.fromEntries(new FormData(form));
    try {
      await post(`/admin/providers/${values.provider_id}/credentials`, {
        name: values.name,
        secret: values.secret,
      });
      form.reset();
      setMessage(tr("Credential encrypted and saved. Its value will not be displayed again."));
    } catch (cause) {
      setMessage(cause instanceof Error ? cause.message : tr("Unable to store credential"));
    }
  }

  return (
    <>
      <PortalHeading
        kicker="CONTROL PLANE / SUPPLY"
        title="Providers"
        description="GPU capacity partners and encrypted API credentials."
      />
      {error && <p className="form-message form-error">{error}</p>}
      <CollectionControls controls={controls} sorts={["updated_at", "name", "region"]} />
      <DataPanel
        title="Provider directory"
        items={data}
        empty="No GPU provider registered yet."
        render={(item) => (
          <div className="data-row" key={item.id}>
            <strong>{item.name}</strong>
            <span>{item.region}</span>
            <div>
              <small>
                {item.enabled ? <Tr>{"Enabled"}</Tr> : <Tr>{"Disabled"}</Tr>} · {item.regions.join(", ")}
              </small>
              <button className="action-link" onClick={() => setSelectedProvider(item)}>
                <Tr>Edit provider ↗</Tr>
              </button>
            </div>
          </div>
        )}
      />
      {selectedProvider && (
        <RecordForm
          key={selectedProvider.id}
          title="Edit provider"
          endpoint={`/admin/providers/${selectedProvider.id}`}
          initial={{ ...selectedProvider }}
          fields={[
            { name: "name", label: "Provider name", required: true },
            { name: "region", label: "Primary region", required: true },
            { name: "regions", label: "Available regions (comma separated)", type: "list" },
            { name: "notes", label: "Notes" },
            { name: "enabled", label: "New infrastructure availability", type: "boolean" },
          ]}
          onSaved={() => {
            setSelectedProvider(null);
            void reload();
          }}
        />
      )}
      <CollectionControls controls={offers.controls} id="offers" sorts={["recorded_at", "name", "region"]} />
      <DataPanel
        title="Recorded GPU offers"
        items={offers.data}
        empty="No reviewed provider offers recorded yet."
        render={(item) => (
          <div className="data-row" key={item.id}>
            <div>
              <strong>{item.name}</strong>
              <small>
                {item.gpu_count} × {item.gpu_model} · {item.vram_gb} <Tr>GB VRAM ·</Tr> {item.region}
              </small>
            </div>
            <span>
              {item.cpu_cores} <Tr>CPU ·</Tr> {item.ram_gb} <Tr>GB RAM ·</Tr> {item.storage_gb}{" "}
              <Tr>GB storage</Tr>
            </span>
            <div>
              <strong>€{item.hourly_cost_eur}/h</strong>
              <small>{item.source_reference}</small>
            </div>
          </div>
        )}
      />
      <AdminCreateForm
        endpoint="/admin/providers"
        fields={[
          { name: "name", label: "Provider name", required: true },
          { name: "region", label: "Operating region", required: true },
          { name: "notes", label: "Notes" },
        ]}
        onCreated={reload}
      />
      {(data || []).length > 0 && (
        <form className="panel portal-form" onSubmit={saveOffer}>
          <h2>
            <Tr>Record a verified provider offer</Tr>
          </h2>
          <p>
            <Tr>
              Record the provider quote or listing reference. Availability and final charges must be confirmed
              with the provider.
            </Tr>
          </p>
          <div className="field">
            <label htmlFor="offer_provider">
              <Tr>Provider</Tr>
            </label>
            <select id="offer_provider" name="provider_id" required defaultValue="">
              <option value="" disabled>
                <Tr>Select…</Tr>
              </option>
              {data?.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.name}
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="offer_name">
              <Tr>Offer name</Tr>
            </label>
            <input id="offer_name" name="name" required />
          </div>
          <div className="field">
            <label htmlFor="offer_region">
              <Tr>Region</Tr>
            </label>
            <input id="offer_region" name="region" required />
          </div>
          <div className="field">
            <label htmlFor="offer_gpu_model">
              <Tr>GPU model</Tr>
            </label>
            <input id="offer_gpu_model" name="gpu_model" required />
          </div>
          {["gpu_count", "vram_gb", "cpu_cores", "ram_gb", "storage_gb", "hourly_cost_eur"].map((name) => (
            <div className="field" key={name}>
              <label htmlFor={`offer_${name}`}>{name.replaceAll("_", " ")}</label>
              <input
                id={`offer_${name}`}
                name={name}
                type="number"
                min={name === "hourly_cost_eur" ? 0 : 1}
                step={name === "hourly_cost_eur" ? "0.01" : "1"}
                required
              />
            </div>
          ))}
          <div className="field full">
            <label htmlFor="offer_reference">
              <Tr>Provider quote or listing reference</Tr>
            </label>
            <input id="offer_reference" name="source_reference" required />
          </div>
          <button className="button button-primary">
            <Tr>Record offer ↗</Tr>
          </button>
        </form>
      )}
      {(data || []).length > 0 && (
        <form className="panel portal-form" onSubmit={saveCredential}>
          <div className="field">
            <label htmlFor="provider_id">
              <Tr>Provider</Tr>
            </label>
            <select id="provider_id" name="provider_id" required defaultValue="">
              <option value="" disabled>
                <Tr>Select…</Tr>
              </option>
              {data?.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.name}
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="credential_name">
              <Tr>Credential name</Tr>
            </label>
            <input id="credential_name" name="name" placeholder="billing_api_token" minLength={2} required />
          </div>
          <div className="field full">
            <label htmlFor="credential_secret">
              <Tr>Secret value</Tr>
            </label>
            <input
              id="credential_secret"
              name="secret"
              type="password"
              autoComplete="off"
              minLength={12}
              required
            />
          </div>
          {message && (
            <p className="form-message" role="status">
              {message}
            </p>
          )}
          <button className="button button-primary">
            <Tr>Store encrypted credential ↗</Tr>
          </button>
        </form>
      )}
    </>
  );
}
