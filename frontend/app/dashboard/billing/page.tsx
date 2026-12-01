"use client";
import { Tr } from "@/components/tr";
import Link from "next/link";
import { DataPanel, PortalHeading, Status, useResource } from "@/components/portal-ui";
import { InvoiceDetails } from "@/components/invoice-details";
import type { Invoice } from "@/lib/types";

export default function Page() {
  const { data, error } = useResource<Invoice[]>("/customer/billing");
  return (
    <>
      <PortalHeading
        kicker="CUSTOMER / BILLING"
        title="Billing"
        description="Provider costs and managed-service fees are shown separately."
      />
      {error && (
        <p className="form-message form-error" role="alert">
          {error}
        </p>
      )}
      <DataPanel
        title="Invoices"
        items={data}
        empty="No invoices have been issued yet."
        render={(item) => (
          <article className="panel" key={item.id}>
            <h3>
              {item.period} <Status value={item.status} />
            </h3>
            <InvoiceDetails invoice={item} />
            {item.invoice_number && (
              <Link href={`/dashboard/billing/${item.id}`} className="action-link">
                {item.invoice_number} · <Tr>View invoice ↗</Tr>
              </Link>
            )}
          </article>
        )}
      />
    </>
  );
}
