"use client";
import { Tr, useT } from "@/components/tr";
import Link from "next/link";
import { Metric, PortalHeading, useResource } from "@/components/portal-ui";
type Overview = {
  customers: number;
  nodes: number;
  active_nodes: number;
  active_deployments: number;
  pending_leads: number;
  failed_jobs: number;
  new_leads: number;
  open_incidents: number;
  period: string;
  issued_customer_charges_eur: string;
  issued_service_revenue_eur: string;
  issued_service_fees_eur: string;
  recorded_provider_charges_eur: string;
};
export default function Page() {
  const tr = useT();
  const { data, error } = useResource<Overview>("/admin/overview");
  return (
    <>
      <PortalHeading
        kicker="CONTROL PLANE / OVERVIEW"
        title="Infrastructure control"
        description="Live records from the RheinCompute management database."
      />
      {error && <p className="form-message form-error">{error}</p>}
      <div className="metric-grid">
        <Metric label="Customers" value={data?.customers ?? "—"} />
        <Metric label="Active GPU nodes" value={data?.active_nodes ?? "—"} />
        <Metric label="Active deployments" value={data?.active_deployments ?? "—"} />
        <Metric label="Failed deployment jobs" value={data?.failed_jobs ?? "—"} />
        <Metric label="Pending leads" value={data?.pending_leads ?? "—"} />
        <Metric label="Open incidents" value={data?.open_incidents ?? "—"} />
      </div>
      <div className="metric-grid" style={{ marginTop: 14 }}>
        <Metric
          label={tr("Invoiced customer charges {period}", { period: data?.period })}
          value={data ? `€${data.issued_customer_charges_eur}` : "—"}
        />
        <Metric
          label={tr("Invoiced service charges {period}", { period: data?.period })}
          value={data ? `€${data.issued_service_revenue_eur}` : "—"}
        />
        <Metric
          label={tr("Management fees invoiced {period}", { period: data?.period })}
          value={data ? `€${data.issued_service_fees_eur}` : "—"}
        />
        <Metric
          label={tr("Recorded provider charges {period}", { period: data?.period })}
          value={data ? `€${data.recorded_provider_charges_eur}` : "—"}
        />
      </div>
      <section className="panel">
        <h2>
          <Tr>Operations</Tr>
        </h2>
        <div className="form-links">
          <Link href="/admin/leads">
            <Tr>Review new requests ↗</Tr>
          </Link>
          <Link href="/admin/nodes">
            <Tr>Register a GPU node ↗</Tr>
          </Link>
          <Link href="/admin/deployments">
            <Tr>Plan a deployment ↗</Tr>
          </Link>
        </div>
      </section>
    </>
  );
}
