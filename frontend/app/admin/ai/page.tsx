"use client";
import { FormEvent, useState } from "react";
import { toast } from "sonner";
import { ResourceTable } from "@/components/console/resource-table";
import { StatusChip } from "@/components/console/status-chip";
import { PortalHeading, useResource } from "@/components/portal-ui";
import { Tr, useT } from "@/components/tr";
import { Button } from "@/components/ui/button";
import { api, post } from "@/lib/api";
import { euro } from "@/lib/compute";
import { useLanguage } from "@/lib/i18n";
import type { AiAdminUsage, AiModelAdmin, AiProvider } from "@/lib/types";

const PROVIDER_FIELDS = ["name", "base_url", "country", "region", "dpa_url", "privacy_url"] as const;

function formValues(event: FormEvent<HTMLFormElement>) {
  event.preventDefault();
  return Object.fromEntries(new FormData(event.currentTarget)) as Record<string, string>;
}

const margin = (cost: string, price: string) =>
  Number(cost) > 0 ? `${Math.round(((Number(price) - Number(cost)) / Number(cost)) * 100)}%` : "—";

export default function Page() {
  const tr = useT();
  const { language } = useLanguage();
  const providers = useResource<AiProvider[]>("/admin/ai/providers");
  const models = useResource<AiModelAdmin[]>("/admin/ai/models");
  const currentMonth = new Date().toISOString().slice(0, 7);
  const [period, setPeriod] = useState(currentMonth);
  const usage = useResource<AiAdminUsage[]>(`/admin/ai/usage?period=${period}`);
  const [editingProvider, setEditingProvider] = useState<AiProvider | null>(null);
  const [editingModel, setEditingModel] = useState<AiModelAdmin | null>(null);
  const [upstream, setUpstream] = useState<{ provider: string; models: string[] } | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const providerName = (id: string) => providers.data?.find((item) => item.id === id)?.name ?? id;

  async function run(action: () => Promise<unknown>, success: string, form?: HTMLFormElement) {
    setError("");
    setBusy(true);
    try {
      await action();
      form?.reset();
      await Promise.all([providers.reload(), models.reload()]);
      toast.success(tr(success));
      return true;
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : tr("Update failed"));
      return false;
    } finally {
      setBusy(false);
    }
  }

  const providerBody = (item: AiProvider, enabled: boolean) => ({
    ...Object.fromEntries(PROVIDER_FIELDS.map((field) => [field, item[field]])),
    enabled,
  });
  const modelBody = (item: AiModelAdmin, enabled: boolean) => ({
    provider_id: item.provider_id,
    alias: item.alias,
    upstream_model: item.upstream_model,
    kind: item.kind,
    cost_input_eur_per_m: item.cost_input_eur_per_m,
    cost_output_eur_per_m: item.cost_output_eur_per_m,
    price_input_eur_per_m: item.price_input_eur_per_m,
    price_output_eur_per_m: item.price_output_eur_per_m,
    price_source_url: item.price_source_url,
    price_checked_on: item.price_checked_on,
    stream_usage_verified: item.streaming,
    enabled,
  });

  async function saveProvider(event: FormEvent<HTMLFormElement>) {
    const form = event.currentTarget;
    const values = formValues(event);
    const body = {
      ...Object.fromEntries(PROVIDER_FIELDS.map((field) => [field, values[field] || null])),
      country: values.country.toUpperCase(),
      enabled: editingProvider?.enabled ?? false,
    };
    const done = await run(
      () =>
        editingProvider
          ? api(`/admin/ai/providers/${editingProvider.id}`, { method: "PATCH", body: JSON.stringify(body) })
          : post("/admin/ai/providers", body),
      "Provider saved",
      form,
    );
    if (done) setEditingProvider(null);
  }

  async function storeKey(event: FormEvent<HTMLFormElement>, item: AiProvider) {
    const form = event.currentTarget;
    const values = formValues(event);
    await run(
      () => post(`/admin/ai/providers/${item.id}/api-key`, { api_key: values.api_key }),
      "API key stored",
      form,
    );
  }

  async function saveModel(event: FormEvent<HTMLFormElement>) {
    const form = event.currentTarget;
    const values = formValues(event);
    const body = {
      ...values,
      stream_usage_verified: values.stream_usage_verified === "on",
      enabled: editingModel?.enabled ?? false,
    };
    const done = await run(
      () =>
        editingModel
          ? api(`/admin/ai/models/${editingModel.id}`, { method: "PATCH", body: JSON.stringify(body) })
          : post("/admin/ai/models", body),
      "Model saved",
      form,
    );
    if (done) setEditingModel(null);
  }

  return (
    <>
      <PortalHeading
        kicker="CONTROL PLANE / AI API"
        title="Hosted AI API"
        description="EU inference providers, the models customers can call, provider cost and customer price per million tokens."
      />
      {error && (
        <p className="form-message form-error" role="alert">
          {error}
        </p>
      )}

      <ResourceTable
        title="Providers"
        rows={providers.data}
        rowKey={(row) => row.id}
        empty="No provider yet. Add one below, store its API key and run the connection test."
        columns={[
          {
            key: "name",
            header: "Provider",
            sort: (row) => row.name,
            render: (row) => (
              <>
                <strong>{row.name}</strong>
                <br />
                <code>{row.base_url}</code>
              </>
            ),
          },
          { key: "location", header: "Location", render: (row) => `${row.country} · ${row.region}` },
          {
            key: "key",
            header: "API key",
            render: (row) => (
              <form className="form-links" onSubmit={(event) => void storeKey(event, row)}>
                <span>{tr(row.api_key_stored ? "Stored" : "Missing")}</span>
                <input
                  name="api_key"
                  type="password"
                  autoComplete="off"
                  required
                  minLength={8}
                  aria-label={tr("New API key")}
                  placeholder={tr("New API key")}
                  size={14}
                />
                <button className="button button-outline" disabled={busy}>
                  <Tr>Store</Tr>
                </button>
              </form>
            ),
          },
          {
            key: "verified",
            header: "Connection test",
            render: (row) => (
              <>
                {row.verified_at ? new Date(row.verified_at).toLocaleDateString(language) : tr("Not tested")}{" "}
                <button
                  type="button"
                  className="button button-outline"
                  disabled={busy || !row.api_key_stored}
                  onClick={() =>
                    void run(async () => {
                      const result = await post<{ models: string[] }>(
                        `/admin/ai/providers/${row.id}/test`,
                        {},
                      );
                      setUpstream({ provider: row.name, models: result.models });
                    }, "Connection works")
                  }
                >
                  <Tr>Test</Tr>
                </button>
              </>
            ),
          },
          {
            key: "enabled",
            header: "Status",
            render: (row) => (
              <>
                <StatusChip value={row.enabled ? "enabled" : "disabled"} />{" "}
                <button
                  type="button"
                  className="button button-outline"
                  disabled={busy}
                  onClick={() =>
                    void run(
                      () =>
                        api(`/admin/ai/providers/${row.id}`, {
                          method: "PATCH",
                          body: JSON.stringify(providerBody(row, !row.enabled)),
                        }),
                      row.enabled ? "Provider disabled" : "Provider enabled",
                    )
                  }
                >
                  {tr(row.enabled ? "Disable" : "Enable")}
                </button>{" "}
                <button
                  type="button"
                  className="button button-outline"
                  onClick={() => setEditingProvider(row)}
                >
                  <Tr>Edit</Tr>
                </button>
              </>
            ),
          },
        ]}
      />
      {upstream && (
        <section className="panel" role="status">
          <h2>
            <Tr>Models offered by</Tr> {upstream.provider}
          </h2>
          <p>
            <Tr>Use one of these exact names as the upstream model.</Tr>
          </p>
          <pre className="code-sample">{upstream.models.join("\n") || "—"}</pre>
        </section>
      )}
      <form key={editingProvider?.id ?? "new-provider"} className="create-section" onSubmit={saveProvider}>
        <h2>{tr(editingProvider ? "Edit provider" : "Add provider")}</h2>
        <p>
          <Tr>
            Changing the base URL disables the provider until the connection test passes again. The API key is
            stored encrypted and never shown again.
          </Tr>
        </p>
        <div className="field">
          <label htmlFor="provider-name">
            <Tr>Name</Tr>
          </label>
          <input id="provider-name" name="name" required defaultValue={editingProvider?.name} />
        </div>
        <div className="field">
          <label htmlFor="provider-url">
            <Tr>OpenAI-compatible base URL (https, ending before /chat/completions)</Tr>
          </label>
          <input
            id="provider-url"
            name="base_url"
            type="url"
            required
            defaultValue={editingProvider?.base_url}
          />
        </div>
        <div className="field">
          <label htmlFor="provider-country">
            <Tr>Country of processing (ISO code)</Tr>
          </label>
          <input
            id="provider-country"
            name="country"
            required
            pattern="[A-Za-z]{2}"
            maxLength={2}
            defaultValue={editingProvider?.country}
          />
        </div>
        <div className="field">
          <label htmlFor="provider-region">
            <Tr>Region or data centre</Tr>
          </label>
          <input id="provider-region" name="region" required defaultValue={editingProvider?.region} />
        </div>
        <div className="field">
          <label htmlFor="provider-dpa">
            <Tr>Link to the provider's data processing agreement</Tr>
          </label>
          <input id="provider-dpa" name="dpa_url" type="url" defaultValue={editingProvider?.dpa_url ?? ""} />
        </div>
        <div className="field">
          <label htmlFor="provider-privacy">
            <Tr>Link to the provider's privacy policy</Tr>
          </label>
          <input
            id="provider-privacy"
            name="privacy_url"
            type="url"
            defaultValue={editingProvider?.privacy_url ?? ""}
          />
        </div>
        <div className="form-links">
          <Button disabled={busy}>{tr("Save provider")}</Button>
          {editingProvider && (
            <button type="button" className="button button-outline" onClick={() => setEditingProvider(null)}>
              <Tr>Cancel</Tr>
            </button>
          )}
        </div>
      </form>

      <ResourceTable
        title="Models"
        rows={models.data}
        rowKey={(row) => row.id}
        empty="No model yet."
        search={(row) => `${row.alias} ${row.upstream_model}`}
        columns={[
          {
            key: "alias",
            header: "Model",
            sort: (row) => row.alias,
            render: (row) => (
              <>
                <code>{row.alias}</code>
                <br />
                {providerName(row.provider_id)} · <code>{row.upstream_model}</code>
              </>
            ),
          },
          { key: "kind", header: "Type", render: (row) => tr(row.kind === "chat" ? "Chat" : "Embeddings") },
          {
            key: "input",
            header: "Input cost → price",
            align: "end",
            render: (row) =>
              `${euro(row.cost_input_eur_per_m, 2)} → ${euro(row.price_input_eur_per_m, 2)} (${margin(row.cost_input_eur_per_m, row.price_input_eur_per_m)})`,
          },
          {
            key: "output",
            header: "Output cost → price",
            align: "end",
            render: (row) =>
              `${euro(row.cost_output_eur_per_m, 2)} → ${euro(row.price_output_eur_per_m, 2)} (${margin(row.cost_output_eur_per_m, row.price_output_eur_per_m)})`,
          },
          {
            key: "source",
            header: "Price source",
            render: (row) => (
              <a href={row.price_source_url} rel="noreferrer" target="_blank">
                {new Date(row.price_checked_on).toLocaleDateString(language)}
              </a>
            ),
          },
          { key: "stream", header: "Streaming", render: (row) => tr(row.streaming ? "Yes" : "No") },
          {
            key: "enabled",
            header: "Status",
            render: (row) => (
              <>
                <StatusChip value={row.enabled ? "enabled" : "disabled"} />{" "}
                <button
                  type="button"
                  className="button button-outline"
                  disabled={busy}
                  onClick={() =>
                    void run(
                      () =>
                        api(`/admin/ai/models/${row.id}`, {
                          method: "PATCH",
                          body: JSON.stringify(modelBody(row, !row.enabled)),
                        }),
                      row.enabled ? "Model disabled" : "Model enabled",
                    )
                  }
                >
                  {tr(row.enabled ? "Disable" : "Enable")}
                </button>{" "}
                <button type="button" className="button button-outline" onClick={() => setEditingModel(row)}>
                  <Tr>Edit</Tr>
                </button>
              </>
            ),
          },
        ]}
      />
      <form key={editingModel?.id ?? "new-model"} className="create-section" onSubmit={saveModel}>
        <h2>{tr(editingModel ? "Edit model" : "Add model")}</h2>
        <p>
          <Tr>
            Copy the provider cost from its official price page and enter that page as the source. The
            customer price cannot be lower than the cost.
          </Tr>
        </p>
        <div className="field">
          <label htmlFor="model-provider">
            <Tr>Provider</Tr>
          </label>
          <select id="model-provider" name="provider_id" required defaultValue={editingModel?.provider_id}>
            {(providers.data ?? []).map((item) => (
              <option key={item.id} value={item.id}>
                {item.name}
              </option>
            ))}
          </select>
        </div>
        <div className="field">
          <label htmlFor="model-alias">
            <Tr>Name customers use (lowercase, for example llama-3.3-70b)</Tr>
          </label>
          <input
            id="model-alias"
            name="alias"
            required
            pattern="[a-z0-9][a-z0-9._:-]{1,80}"
            defaultValue={editingModel?.alias}
          />
        </div>
        <div className="field">
          <label htmlFor="model-upstream">
            <Tr>Upstream model name at the provider</Tr>
          </label>
          <input
            id="model-upstream"
            name="upstream_model"
            required
            defaultValue={editingModel?.upstream_model}
          />
        </div>
        <div className="field">
          <label htmlFor="model-kind">
            <Tr>Type</Tr>
          </label>
          <select id="model-kind" name="kind" defaultValue={editingModel?.kind ?? "chat"}>
            <option value="chat">{tr("Chat")}</option>
            <option value="embedding">{tr("Embeddings")}</option>
          </select>
        </div>
        {(
          [
            ["cost_input_eur_per_m", "Provider cost, input (EUR per 1M tokens)"],
            ["cost_output_eur_per_m", "Provider cost, output (EUR per 1M tokens)"],
            ["price_input_eur_per_m", "Customer price, input (EUR per 1M tokens)"],
            ["price_output_eur_per_m", "Customer price, output (EUR per 1M tokens)"],
          ] as const
        ).map(([name, label]) => (
          <div className="field" key={name}>
            <label htmlFor={`model-${name}`}>{tr(label)}</label>
            <input
              id={`model-${name}`}
              name={name}
              type="number"
              min="0"
              step="0.0001"
              required
              defaultValue={editingModel?.[name]}
            />
          </div>
        ))}
        <div className="field">
          <label htmlFor="model-source">
            <Tr>Provider price page</Tr>
          </label>
          <input
            id="model-source"
            name="price_source_url"
            type="url"
            required
            defaultValue={editingModel?.price_source_url}
          />
        </div>
        <div className="field">
          <label htmlFor="model-checked">
            <Tr>Price checked on</Tr>
          </label>
          <input
            id="model-checked"
            name="price_checked_on"
            type="date"
            required
            max={new Date().toISOString().slice(0, 10)}
            defaultValue={editingModel?.price_checked_on}
          />
        </div>
        <label className="field">
          <input
            type="checkbox"
            name="stream_usage_verified"
            defaultChecked={editingModel?.streaming ?? false}
          />{" "}
          <Tr>Offer streaming (only after checking that the provider returns token usage in streams)</Tr>
        </label>
        <div className="form-links">
          <Button disabled={busy || !providers.data?.length}>{tr("Save model")}</Button>
          {editingModel && (
            <button type="button" className="button button-outline" onClick={() => setEditingModel(null)}>
              <Tr>Cancel</Tr>
            </button>
          )}
        </div>
      </form>

      <ResourceTable
        title="Usage and margin"
        rows={usage.data}
        rowKey={(row) => row.organization_id}
        empty="No AI API usage in this month."
        toolbar={
          <input
            type="month"
            className="rt-select"
            value={period}
            max={currentMonth}
            onChange={(event) => event.target.value && setPeriod(event.target.value)}
            aria-label={tr("Month")}
          />
        }
        columns={[
          {
            key: "org",
            header: "Organization",
            sort: (row) => row.organization,
            render: (row) => row.organization,
          },
          { key: "requests", header: "Requests", align: "end", render: (row) => row.requests },
          {
            key: "tokens",
            header: "Tokens in / out",
            align: "end",
            render: (row) => `${row.input_tokens} / ${row.output_tokens}`,
          },
          { key: "cost", header: "Provider cost", align: "end", render: (row) => euro(row.cost_eur, 4) },
          { key: "price", header: "Charged", align: "end", render: (row) => euro(row.price_eur, 4) },
          {
            key: "margin",
            header: "Margin",
            align: "end",
            sort: (row) => Number(row.margin_eur),
            render: (row) => euro(row.margin_eur, 4),
          },
          {
            key: "missing",
            header: "Without usage data",
            align: "end",
            render: (row) => (row.usage_missing ? <strong>{row.usage_missing}</strong> : 0),
          },
        ]}
      />
    </>
  );
}
