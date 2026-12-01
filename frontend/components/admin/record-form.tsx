"use client";
import { FormEvent, useState } from "react";
import { api } from "@/lib/api";
import { ConfirmDialog } from "@/components/confirm-dialog";
import { Button } from "@/components/ui/button";
import { toast } from "sonner";
import { useT, Tr } from "@/components/tr";

export type RecordField = {
  name: string;
  label: string;
  type?: "number" | "list" | "boolean" | "textarea";
  required?: boolean;
  options?: { value: string; label: string }[];
};

export function RecordForm({
  title,
  endpoint,
  fields,
  initial,
  onSaved,
  description = "Apply these changes to the registered record? Infrastructure identity changes are restricted by the server.",
}: {
  title: string;
  endpoint: string;
  fields: RecordField[];
  initial: Record<string, unknown>;
  onSaved: () => void;
  description?: string;
}) {
  const tr = useT();
  const [payload, setPayload] = useState<Record<string, unknown> | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  function prepare(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    const values = Object.fromEntries(new FormData(event.currentTarget));
    const result = Object.fromEntries(
      fields.map((field) => {
        const raw = String(values[field.name] ?? "");
        return [
          field.name,
          field.type === "number"
            ? raw === ""
              ? null
              : Number(raw)
            : field.type === "list"
              ? raw
                  .split(",")
                  .map((value) => value.trim())
                  .filter(Boolean)
              : field.type === "boolean"
                ? raw === "true"
                : raw,
        ];
      }),
    );
    setPayload({ ...result, confirm: true });
  }
  async function save() {
    if (!payload) return;
    setBusy(true);
    setError("");
    try {
      await api(endpoint, { method: "PATCH", body: JSON.stringify(payload) });
      toast.success(tr("Record updated"));
      onSaved();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : tr("Update failed"));
    } finally {
      setBusy(false);
      setPayload(null);
    }
  }
  return (
    <>
      <form className="panel portal-form" onSubmit={prepare}>
        <h2>{tr(title)}</h2>
        {fields.map((field) => {
          const value = initial[field.name];
          const defaultValue = Array.isArray(value) ? value.join(", ") : value == null ? "" : String(value);
          return (
            <div className="field" key={field.name}>
              <label htmlFor={`edit_${field.name}`}>{tr(field.label)}</label>
              {field.type === "boolean" ? (
                <select id={`edit_${field.name}`} name={field.name} defaultValue={defaultValue}>
                  <option value="true">
                    <Tr>Enabled</Tr>
                  </option>
                  <option value="false">
                    <Tr>Disabled</Tr>
                  </option>
                </select>
              ) : field.options ? (
                <select
                  id={`edit_${field.name}`}
                  name={field.name}
                  defaultValue={defaultValue}
                  required={field.required}
                >
                  <option value="">
                    <Tr>None</Tr>
                  </option>
                  {field.options.map((option) => (
                    <option key={option.value} value={option.value}>
                      {tr(option.label)}
                    </option>
                  ))}
                </select>
              ) : field.type === "textarea" ? (
                <textarea
                  id={`edit_${field.name}`}
                  name={field.name}
                  defaultValue={defaultValue}
                  required={field.required}
                />
              ) : (
                <input
                  id={`edit_${field.name}`}
                  name={field.name}
                  defaultValue={defaultValue}
                  type={field.type === "number" ? "number" : "text"}
                  min={field.type === "number" ? 0 : undefined}
                  step={field.type === "number" ? "any" : undefined}
                  required={field.required}
                />
              )}
            </div>
          );
        })}
        {error && (
          <p className="form-message form-error" role="alert">
            {error}
          </p>
        )}
        <Button disabled={busy}>
          <Tr>Review changes ↗</Tr>
        </Button>
      </form>
      <ConfirmDialog
        open={payload !== null}
        onOpenChange={(open) => {
          if (!open) setPayload(null);
        }}
        title={title}
        description={description}
        onConfirm={() => void save()}
      />
    </>
  );
}
