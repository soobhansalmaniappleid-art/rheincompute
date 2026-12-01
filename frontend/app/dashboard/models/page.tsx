"use client";
import { DataPanel, PortalHeading, Status, useResource } from "@/components/portal-ui";
import type { Deployment } from "@/lib/types";
export default function Page() {
  const { data, error } = useResource<Deployment[]>("/deployments");
  return (
    <>
      <PortalHeading
        kicker="CUSTOMER / MODELS"
        title="Models"
        description="Models planned or deployed on your dedicated GPU nodes."
      />
      {error && <p className="form-message form-error">{error}</p>}
      <DataPanel
        title="Model deployments"
        items={data}
        empty="No model deployment has been planned yet."
        render={(item) => (
          <div className="data-row" key={item.id}>
            <div>
              <strong>{item.served_name}</strong>
              <small>{item.model_id}</small>
            </div>
            <span>{new Date(item.created_at).toLocaleDateString()}</span>
            <Status value={item.status} />
          </div>
        )}
      />
    </>
  );
}
