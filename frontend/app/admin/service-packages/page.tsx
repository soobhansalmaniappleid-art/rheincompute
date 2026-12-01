"use client";
import { Tr, useT } from "@/components/tr";
import { useState } from "react";
import { AdminCreateForm, DataPanel, PortalHeading } from "@/components/portal-ui";
import { CollectionControls, useAdminCollection } from "@/components/admin/collection";
import { RecordForm, type RecordField } from "@/components/admin/record-form";
import type { ServicePackage } from "@/lib/types";

const fields: RecordField[] = [
  { name: "name", label: "Package name (English)", required: true },
  { name: "name_de", label: "Package name (German)", required: true },
  { name: "summary", label: "Summary (English)", required: true },
  { name: "summary_de", label: "Summary (German)", required: true },
  { name: "scope", label: "Included scope and support coverage (English)", required: true, type: "textarea" },
  {
    name: "scope_de",
    label: "Included scope and support coverage (German)",
    required: true,
    type: "textarea",
  },
  { name: "setup_fee_eur", label: "Setup fee (EUR; blank means custom quote)", type: "number" },
  { name: "monthly_fee_eur", label: "Monthly management fee (EUR; excludes provider)", type: "number" },
];

export default function Page() {
  const tr = useT();
  const resource = useAdminCollection<ServicePackage>("/admin/service-packages");
  const [editing, setEditing] = useState<string | null>(null);
  return (
    <>
      <PortalHeading
        kicker="CONTROL PLANE / SERVICE CATALOG"
        title="Service packages"
        description="Create drafts, review fees and scope, then explicitly publish them to Pricing. GPU capacity is confirmed separately."
      />
      {resource.error && (
        <p role="alert" className="form-message form-error">
          {resource.error}
        </p>
      )}
      <CollectionControls controls={resource.controls} statuses={["draft", "published", "archived"]} />
      <DataPanel
        title="Packages"
        items={resource.data}
        empty="No packages recorded. Public pricing remains proposal-based."
        render={(item) => (
          <article className="panel" key={item.id}>
            <h2>
              {item.name} · {item.status}
            </h2>
            <p>{item.summary}</p>
            <p>
              <Tr>Management €</Tr>
              {item.monthly_fee_eur ?? "—"} / month · Setup €{item.setup_fee_eur ?? "—"}
            </p>
            <button
              className="button button-outline"
              onClick={() => setEditing(editing === item.id ? null : item.id)}
            >
              <Tr>Edit / publish</Tr>
            </button>
            {editing === item.id && (
              <RecordForm
                key={item.updated_at}
                title={tr("Review {name}", { name: item.name })}
                endpoint={`/admin/service-packages/${item.id}`}
                initial={item}
                fields={[
                  ...fields,
                  {
                    name: "status",
                    label: "Publication status",
                    required: true,
                    options: [
                      { value: "draft", label: "Draft" },
                      { value: "published", label: "Published" },
                      { value: "archived", label: "Archived" },
                    ],
                  },
                ]}
                description="Apply this scope and fee revision? Published packages are publicly visible. Existing request snapshots remain unchanged."
                onSaved={() => {
                  setEditing(null);
                  void resource.reload();
                }}
              />
            )}
          </article>
        )}
      />
      <AdminCreateForm endpoint="/admin/service-packages" fields={fields} onCreated={resource.reload} />
    </>
  );
}
