"use client";
import { FormEvent, useState } from "react";
import { toast } from "sonner";
import { Tr, useT } from "@/components/tr";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api";
import type { Organization } from "@/lib/types";

type Field = "billing_street" | "billing_postal_code" | "billing_city" | "vat_id";

/** Invoice recipient details; only organization owners can save them. */
export function BillingDetailsForm({
  organization,
  onSaved,
}: {
  organization: Organization;
  onSaved: () => void;
}) {
  const tr = useT();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setBusy(true);
    const values = Object.fromEntries(new FormData(event.currentTarget)) as Record<Field, string>;
    try {
      await api(`/customer/organizations/${organization.id}/billing-details`, {
        method: "PATCH",
        body: JSON.stringify({ ...values, vat_id: values.vat_id.trim().toUpperCase() || null }),
      });
      onSaved();
      toast.success(tr("Billing details saved"));
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : tr("Update failed"));
    } finally {
      setBusy(false);
    }
  }

  const field = (name: Field, label: string, extra: Record<string, unknown> = {}) => (
    <div className="field">
      <label htmlFor={`${organization.id}-${name}`}>{tr(label)}</label>
      <input
        id={`${organization.id}-${name}`}
        name={name}
        defaultValue={organization[name] ?? ""}
        {...extra}
      />
    </div>
  );

  return (
    <form className="panel portal-form" onSubmit={save}>
      <h2>
        {tr("Billing details")} · {organization.name}
      </h2>
      <p className="full">
        <Tr>Printed on your invoices. Issued invoices keep the address they were issued with.</Tr>
      </p>
      {error && (
        <p className="form-message form-error" role="alert">
          {error}
        </p>
      )}
      {field("billing_street", "Street and number", { required: true, minLength: 3 })}
      {field("billing_postal_code", "Postal code", { required: true, minLength: 3 })}
      {field("billing_city", "City", { required: true, minLength: 2 })}
      {field("vat_id", "VAT ID (optional)", {
        pattern: "[A-Za-z]{2}[A-Za-z0-9]{2,18}",
        placeholder: "DE123456789",
      })}
      <Button disabled={busy}>{tr("Save billing details ↗")}</Button>
    </form>
  );
}
