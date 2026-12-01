"use client";
import { DataPanel, PortalHeading, Status, useResource } from "@/components/portal-ui";
import type { Organization, SupportTicket } from "@/lib/types";
export default function Page() {
  const { data, error } = useResource<SupportTicket[]>("/admin/support");
  const customers = useResource<Organization[]>("/admin/customers?limit=200");
  return (
    <>
      <PortalHeading
        kicker="CONTROL PLANE / SUPPORT"
        title="Customer support"
        description="Requests submitted from customer portals."
      />
      {error && <p className="form-message form-error">{error}</p>}
      <DataPanel
        title="Support requests"
        items={data}
        empty="No support requests received yet."
        render={(item) => (
          <div className="data-row" key={item.id}>
            <div>
              <strong>{item.subject}</strong>
              <small>{item.message}</small>
            </div>
            <span>
              {customers.data?.find((x) => x.id === item.organization_id)?.name ||
                item.organization_id.slice(0, 8)}
            </span>
            <Status value={item.status} />
          </div>
        )}
      />
    </>
  );
}
