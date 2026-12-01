"use client";
import { Tr, useT } from "@/components/tr";

import { useCallback, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api, post } from "@/lib/api";
import { useLanguage } from "@/lib/i18n";
import { portalText } from "@/lib/portal-translations";

export function PortalHeading({
  kicker,
  title,
  description,
}: {
  kicker: string;
  title: string;
  description: string;
}) {
  const { language } = useLanguage();
  return (
    <div className="portal-heading">
      <span className="section-kicker">{portalText(language, kicker)}</span>
      <h1>{portalText(language, title)}</h1>
      <p>{portalText(language, description)}</p>
    </div>
  );
}

export function Metric({ label, value }: { label: string; value: string | number }) {
  const { language } = useLanguage();
  return (
    <div className="metric">
      <span>{portalText(language, label)}</span>
      <strong>{value}</strong>
    </div>
  );
}
export function Empty({ text }: { text: string }) {
  const { language } = useLanguage();
  return <p className="empty">{portalText(language, text)}</p>;
}
export function Status({ value }: { value: string }) {
  const { language } = useLanguage();
  return <span className="status">{portalText(language, value.replaceAll("_", " "))}</span>;
}

export function useResource<T>(path: string) {
  const query = useQuery<T>({
    queryKey: ["resource", path],
    queryFn: ({ signal }) => api<T>(path, { signal }),
  });
  const refetch = query.refetch;
  const reload = useCallback(async () => {
    await refetch();
  }, [refetch]);
  return { data: query.data ?? null, error: query.error?.message || "", loading: query.isPending, reload };
}

export function DataPanel<T>({
  title,
  items,
  empty,
  render,
}: {
  title: string;
  items: T[] | null;
  empty: string;
  render: (item: T) => React.ReactNode;
}) {
  const { language } = useLanguage();
  return (
    <section className="panel">
      <h2>{portalText(language, title)}</h2>
      {items === null ? (
        <Empty text="Loading…" />
      ) : items.length === 0 ? (
        <Empty text={empty} />
      ) : (
        <div className="data-list">{items.map(render)}</div>
      )}
    </section>
  );
}

export function AdminCreateForm({
  endpoint,
  fields,
  onCreated,
}: {
  endpoint: string;
  fields: {
    name: string;
    label: string;
    type?: string;
    required?: boolean;
    options?: { value: string; label: string }[];
  }[];
  onCreated: () => void;
}) {
  const tr = useT();
  const { language } = useLanguage();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    const form = event.currentTarget;
    const values = Object.fromEntries(new FormData(form));
    const invoiceAmounts = ["storage_eur", "network_eur", "setup_eur", "additional_eur"];
    const payload = Object.fromEntries(
      fields.map((field) => [
        field.name,
        field.type === "number"
          ? values[field.name]
            ? Number(values[field.name])
            : invoiceAmounts.includes(field.name)
              ? 0
              : null
          : field.name === "ends_on" && !values[field.name]
            ? null
            : values[field.name] || "",
      ]),
    );
    try {
      await post(endpoint, payload);
      form.reset();
      onCreated();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : tr("Unable to save"));
    } finally {
      setBusy(false);
    }
  }
  return (
    <form className="panel portal-form" onSubmit={submit}>
      {fields.map((field) => (
        <div className="field" key={field.name}>
          <label htmlFor={field.name}>{portalText(language, field.label)}</label>
          {field.options ? (
            <select name={field.name} id={field.name} required={field.required} defaultValue="">
              <option value="" disabled>
                <Tr>Select…</Tr>
              </option>
              {field.options.map((option) => (
                <option value={option.value} key={option.value}>
                  {portalText(language, option.label)}
                </option>
              ))}
            </select>
          ) : field.type === "textarea" ? (
            <textarea name={field.name} id={field.name} required={field.required} />
          ) : (
            <input
              name={field.name}
              id={field.name}
              type={field.type || "text"}
              required={field.required}
              min={field.type === "number" ? 0 : undefined}
              step={field.type === "number" ? "any" : undefined}
            />
          )}
        </div>
      ))}
      {error && (
        <div className="form-message form-error" role="alert">
          {error}
        </div>
      )}
      <button className="button button-primary" disabled={busy}>
        {portalText(language, busy ? "Saving…" : "Save record")} ↗
      </button>
    </form>
  );
}
