"use client";
import { Tr, useT } from "@/components/tr";
import { useEffect } from "react";
import { DataPanel, PortalHeading, Status, useResource } from "@/components/portal-ui";
import type { Metric, Node } from "@/lib/types";
type Monitoring = { nodes: Node[]; metrics: Record<string, Metric> };
export default function Page() {
  const tr = useT();
  const { data, error, reload } = useResource<Monitoring>("/admin/monitoring");
  useEffect(() => {
    const timer = window.setInterval(() => {
      void reload();
    }, 30000);
    return () => window.clearInterval(timer);
  }, []);
  return (
    <>
      <PortalHeading
        kicker="CONTROL PLANE / MONITORING"
        title="Monitoring"
        description="GPU and service metrics collected through the private WireGuard network."
      />
      {error && <p className="form-message form-error">{error}</p>}
      <DataPanel
        title="GPU nodes"
        items={data?.nodes ?? null}
        empty="No GPU nodes registered yet."
        render={(item) => {
          const current = data?.metrics[item.id];
          const fresh = current && Date.now() - new Date(current.recorded_at).getTime() < 180000;
          return (
            <div className="data-row" key={item.id}>
              <div>
                <strong>{item.name}</strong>
                <small>
                  {item.gpu_model} · {item.region}
                </small>
                <small>
                  <Tr>Last seen:</Tr>{" "}
                  {item.last_seen_at ? new Date(item.last_seen_at).toLocaleString() : "never"}
                </small>
              </div>
              <div>
                <strong>
                  {fresh && current.gpu_utilization_pct ? (
                    `${current.gpu_utilization_pct}% GPU`
                  ) : (
                    <Tr>{"No fresh GPU metric"}</Tr>
                  )}
                </strong>
                <small>
                  {fresh && current.vram_used_mib ? (
                    tr("{mib} MiB VRAM used", { mib: current.vram_used_mib })
                  ) : (
                    <Tr>{"VRAM unavailable"}</Tr>
                  )}
                </small>
                <small>
                  <Tr>vLLM:</Tr>{" "}
                  {fresh
                    ? current.vllm_up == null
                      ? "unknown"
                      : current.vllm_up
                        ? "up"
                        : "down"
                    : "unknown"}{" "}
                  <Tr>· DCGM:</Tr>{" "}
                  {fresh
                    ? current.dcgm_up == null
                      ? "unknown"
                      : current.dcgm_up
                        ? "up"
                        : "down"
                    : "unknown"}
                </small>
                {fresh &&
                  Object.entries(current.details || {}).map(([name, value]) => (
                    <small key={name}>
                      {name.replaceAll("_", " ")}: {value ?? <Tr>{"Not available yet"}</Tr>}
                    </small>
                  ))}
              </div>
              <Status value={item.status} />
            </div>
          );
        }}
      />
    </>
  );
}
