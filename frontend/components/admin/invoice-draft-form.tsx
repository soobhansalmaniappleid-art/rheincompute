"use client";
import { useT } from "@/components/tr";
import type { Invoice } from "@/lib/types";
import { RecordForm, type RecordField } from "./record-form";

const fields: RecordField[] = [
  { name: "storage_eur", label: "Additional storage charge (EUR)", type: "number", required: true },
  { name: "network_eur", label: "Additional network charge (EUR)", type: "number", required: true },
  { name: "setup_eur", label: "Setup charge (EUR)", type: "number", required: true },
  { name: "additional_eur", label: "Additional charge (EUR)", type: "number", required: true },
  { name: "additional_description", label: "Additional charge description" },
];

export function InvoiceDraftForm({ invoice, onSaved }: { invoice: Invoice; onSaved: () => void }) {
  const tr = useT();
  return (
    <RecordForm
      title={tr("Edit draft {period}", { period: invoice.period })}
      endpoint={`/admin/billing/${invoice.id}/draft`}
      fields={fields}
      initial={invoice}
      onSaved={onSaved}
      description="Save the customer charges and refresh recorded provider costs? Issued invoices cannot be edited."
    />
  );
}
