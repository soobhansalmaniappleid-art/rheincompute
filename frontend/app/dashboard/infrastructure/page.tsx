"use client";
import { Tr, useT } from "@/components/tr";
import { DataPanel, PortalHeading, Status, useResource } from "@/components/portal-ui";
import type { Node } from "@/lib/types";
export default function Page() {
  const tr = useT();
  const { data, error } = useResource<Node[]>("/infrastructure");
  return (
    <>
      <PortalHeading
        kicker="CUSTOMER / NODES"
        title="Infrastructure"
        description="Dedicated GPU nodes assigned to your organization."
      />
      {error && <p className="form-message form-error">{error}</p>}
      <DataPanel
        title="GPU nodes"
        items={data}
        empty="No GPU node is assigned yet."
        render={(item) => (
          <div className="data-row" key={item.id}>
            <div>
              <strong>{item.name}</strong>
              <small>
                {item.gpu_model} · {item.gpu_count} <Tr>GPU ·</Tr>{" "}
                {item.vram_gb ? `${item.vram_gb} GB VRAM` : <Tr>{"VRAM pending"}</Tr>}
              </small>
              <small>
                {item.cpu_cores ? (
                  tr("{count} CPU cores", { count: item.cpu_cores })
                ) : (
                  <Tr>{"CPU pending"}</Tr>
                )}{" "}
                · {item.ram_gb ? `${item.ram_gb} GB RAM` : <Tr>{"RAM pending"}</Tr>} ·{" "}
                {item.storage_gb ? (
                  tr("{count} GB storage", { count: item.storage_gb })
                ) : (
                  <Tr>{"Storage pending"}</Tr>
                )}
              </small>
            </div>
            <span>{item.region}</span>
            <Status value={item.status} />
          </div>
        )}
      />
    </>
  );
}
