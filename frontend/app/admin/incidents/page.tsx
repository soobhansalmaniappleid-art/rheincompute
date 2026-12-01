"use client";
import { Tr } from "@/components/tr";
import { useState } from "react";
import { RecordForm } from "@/components/admin/record-form";
import { CollectionControls, useAdminCollection } from "@/components/admin/collection";
import { AdminCreateForm, DataPanel, PortalHeading, Status, useResource } from "@/components/portal-ui";
import type { Incident, Organization } from "@/lib/types";
export default function Page() {
  const { data, error, reload, controls } = useAdminCollection<Incident>("/admin/incidents");
  const [selected, setSelected] = useState<Incident | null>(null);
  const customers = useResource<Organization[]>("/admin/customers?limit=200");
  return (
    <>
      <PortalHeading
        kicker="CONTROL PLANE / INCIDENTS"
        title="Incidents"
        description="Operational issues recorded by customer and node."
      />
      {error && <p className="form-message form-error">{error}</p>}
      <CollectionControls
        controls={controls}
        sorts={["created_at", "status"]}
        statuses={["open", "resolved"]}
      />
      <DataPanel
        title="Incident records"
        items={data}
        empty="No incidents recorded."
        render={(item) => (
          <div className="data-row" key={item.id}>
            <div>
              <strong>{item.title}</strong>
              <small>{item.details}</small>
            </div>
            <span>
              {customers.data?.find((x) => x.id === item.organization_id)?.name ||
                item.organization_id.slice(0, 8)}
            </span>
            <div>
              <Status value={item.status} />
              <button className="action-link" onClick={() => setSelected(item)}>
                <Tr>Update status ↗</Tr>
              </button>
            </div>
          </div>
        )}
      />
      {selected && (
        <RecordForm
          key={selected.id}
          title="Update incident status"
          endpoint={`/admin/incidents/${selected.id}`}
          initial={{ ...selected }}
          fields={[
            {
              name: "status",
              label: "Status",
              required: true,
              options: [
                { value: "open", label: "Open" },
                { value: "resolved", label: "Resolved" },
              ],
            },
          ]}
          onSaved={() => {
            setSelected(null);
            void reload();
          }}
        />
      )}
      <AdminCreateForm
        endpoint="/admin/incidents"
        fields={[
          {
            name: "organization_id",
            label: "Customer",
            required: true,
            options: (customers.data || []).map((x) => ({ value: x.id, label: x.name })),
          },
          { name: "title", label: "Incident title", required: true },
          { name: "details", label: "Details" },
        ]}
        onCreated={reload}
      />
    </>
  );
}
