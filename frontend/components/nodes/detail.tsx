"use client";
import { Tr, useT } from "@/components/tr";
import { useState } from "react";
import Link from "next/link";
import { PortalHeading, Status, useResource } from "@/components/portal-ui";
import { NodeAgentControls } from "@/components/admin/node-agent-controls";
import { NodeMetrics } from "./metrics";
import { NodeHistory } from "./history";
import { NodeLifecycle } from "./lifecycle";
import type { NodeDetailData } from "./types";
const tabs = [
  "Overview",
  "Hardware",
  "Metrics",
  "Services",
  "Deployments",
  "Logs",
  "Cost",
  "Events",
  "Configuration",
  "Security and Access",
  "Audit",
];

export function NodeDetail({ nodeId, admin = false }: { nodeId: string; admin?: boolean }) {
  const tr = useT();
  const base = `/${admin ? "admin" : "customer"}/nodes/${nodeId}`;
  const resource = useResource<NodeDetailData>(base);
  const [tab, setTab] = useState("Overview");
  const item = resource.data;
  if (resource.error)
    return (
      <p role="alert" className="form-message form-error">
        {resource.error}
      </p>
    );
  if (!item)
    return (
      <p role="status">
        <Tr>Loading node…</Tr>
      </p>
    );
  const time = (value: string | null | undefined) =>
    value ? new Date(value).toLocaleString() : tr("Not reported");
  return (
    <>
      <Link href={`/${admin ? "admin" : "dashboard"}/infrastructure/nodes`}>
        <Tr>← Nodes</Tr>
      </Link>
      <PortalHeading
        kicker="INFRASTRUCTURE / NODE DETAIL"
        title={item.name}
        description={`${item.provider_name || tr("Customer infrastructure")} · ${item.region} · ${item.ownership_type?.replaceAll("_", " ") || tr("Registered node")}`}
      />
      <div role="tablist" aria-label={tr("Node sections")} className="node-tabs">
        {tabs.map((value) => (
          <button
            className="button button-outline"
            key={value}
            role="tab"
            id={`node-tab-${value.replaceAll(" ", "-")}`}
            aria-selected={value === tab}
            aria-controls="node-section"
            onClick={() => setTab(value)}
          >
            {tr(value)}
          </button>
        ))}
      </div>
      <section role="tabpanel" id="node-section" aria-labelledby={`node-tab-${tab.replaceAll(" ", "-")}`}>
        {tab === "Overview" && (
          <div className="panel">
            <h2>
              <Tr>Node lifecycle</Tr> <Status value={item.lifecycle_status || "pending"} />
            </h2>
            <p>
              <Tr>Inference service:</Tr> <Status value={item.status} />
            </p>
            <p>
              <Tr>Last authenticated heartbeat:</Tr> {time(item.last_agent_seen_at)}
            </p>
            <p>
              <Tr>Last successful inference check:</Tr> {time(item.last_health_check_at)}
            </p>
            <p>
              <Tr>Latest hardware measurement:</Tr> {time(item.telemetry?.observed_at)}{" "}
              {item.telemetry?.stale && tr("— stale")}
            </p>
            <p>
              <Tr>Availability zone:</Tr> {item.availability_zone || <Tr>{"Not recorded"}</Tr>}
            </p>
            <h3>
              <Tr>Incidents</Tr>
            </h3>
            {item.incidents.length === 0 ? (
              <p>
                <Tr>No incidents recorded for this node.</Tr>
              </p>
            ) : (
              item.incidents.map((incident) => (
                <p key={incident.id}>
                  {incident.title} <Status value={incident.status} />
                </p>
              ))
            )}
          </div>
        )}
        {tab === "Hardware" && (
          <div className="panel">
            <h2>
              <Tr>Registered hardware</Tr>
            </h2>
            <p>
              {item.gpu_model} · {item.gpu_count} <Tr>GPU ·</Tr> {item.vram_gb ?? "—"} <Tr>GB VRAM</Tr>
            </p>
            <p>
              {item.cpu_cores ?? "—"} <Tr>CPU cores ·</Tr> {item.ram_gb ?? "—"} <Tr>GB RAM ·</Tr>{" "}
              {item.storage_gb ?? "—"} <Tr>GB storage</Tr>
            </p>
            <h3>
              <Tr>Discovered hardware</Tr>
            </h3>
            {Object.keys(item.hardware_inventory).length ? (
              <pre style={{ overflowX: "auto" }}>{JSON.stringify(item.hardware_inventory, null, 2)}</pre>
            ) : (
              <p>
                <Tr>
                  No hardware inventory reported by the agent. Registered specifications are not a
                  compatibility guarantee.
                </Tr>
              </p>
            )}
          </div>
        )}
        {tab === "Metrics" && <NodeMetrics base={base} />}
        {tab === "Services" && (
          <div className="panel">
            <h2>
              <Tr>Services</Tr>
            </h2>
            <p>
              <Tr>Inference service:</Tr> <Status value={item.status} />
            </p>
            <p>
              <Tr>Last successful end-to-end inference probe:</Tr> {time(item.last_health_check_at)}
            </p>
            <p>
              <Tr>Agent version:</Tr> {String(item.hardware_inventory.agent_version || tr("Not reported"))}{" "}
              <Tr>· Discovery received:</Tr> {time(item.hardware_inventory.reported_at as string | undefined)}
            </p>
            <p>
              <Tr>Docker:</Tr> {String(item.hardware_inventory.docker_service || tr("unknown"))} ·{" "}
              {String(item.hardware_inventory.docker_version || tr("Version unavailable"))}
            </p>
            <p>
              <Tr>Toolkit:</Tr> {String(item.hardware_inventory.toolkit_status || tr("unknown"))}
            </p>
            <p>
              <Tr>vLLM:</Tr> {String(item.hardware_inventory.vllm_service || tr("unknown"))}{" "}
              <Tr>· LiteLLM:</Tr> {String(item.hardware_inventory.litellm_service || tr("unknown"))}
            </p>
            <p>
              <Tr>
                Installed software does not establish GPU compatibility. Individual inference-service readings
                remain unknown without a verified source. An old successful probe is not current health
                evidence.
              </Tr>
            </p>
          </div>
        )}
        {tab === "Deployments" && (
          <div className="panel">
            <h2>
              <Tr>Latest 100 registered deployments</Tr>
            </h2>
            {item.deployments.length === 0 ? (
              <p>
                <Tr>No model deployment registered.</Tr>
              </p>
            ) : (
              item.deployments.map((deployment) => (
                <details key={deployment.id}>
                  <summary>
                    {deployment.model_id} · {deployment.status}
                  </summary>
                  <p>
                    <Tr>Revision:</Tr> {deployment.model_revision || <Tr>{"Not pinned"}</Tr>}
                  </p>
                  <p>
                    <Tr>Context</Tr> {deployment.max_model_len} <Tr>· Tensor parallel</Tr>{" "}
                    {deployment.tensor_parallel_size} <Tr>· GPU allocation</Tr> {deployment.gpu_device_count}
                  </p>
                  <p>
                    <Tr>GPU memory fraction</Tr> {deployment.gpu_memory_utilization} <Tr>· Updated</Tr>{" "}
                    {time(deployment.updated_at)}
                  </p>
                </details>
              ))
            )}
          </div>
        )}
        {tab === "Logs" && <NodeHistory base={base} kind="logs" />}
        {tab === "Events" && <NodeHistory base={base} kind="events" />}
        {tab === "Audit" && <NodeHistory base={base} kind="audit" />}
        {tab === "Cost" && (
          <div className="panel">
            <h2>
              <Tr>Node cost ·</Tr> {item.cost.period}
            </h2>
            <p>
              <Tr>Confirmed provider records:</Tr>{" "}
              {item.cost.confirmed_provider_cost_eur === null ? (
                <Tr>{"Not available"}</Tr>
              ) : (
                `€${item.cost.confirmed_provider_cost_eur}`
              )}
            </p>
            <p>
              <Tr>Recorded hourly estimate:</Tr>{" "}
              {item.hourly_cost_eur === null ? <Tr>{"Not available"}</Tr> : `€${item.hourly_cost_eur}`}
            </p>
            <p>
              <Tr>Recorded monthly estimate:</Tr>{" "}
              {item.provider_monthly_eur === null ? (
                <Tr>{"Not available"}</Tr>
              ) : (
                `€${item.provider_monthly_eur}`
              )}
            </p>
            <p>
              {item.cost.allocation}
              <Tr>. No provider record does not mean infrastructure is free.</Tr>
            </p>
          </div>
        )}
        {tab === "Configuration" && (
          <>
            <div className="panel">
              <h2>
                <Tr>Configuration</Tr>
              </h2>
              <p>
                <Tr>Ownership:</Tr> {item.ownership_type}
              </p>
              <p>
                <Tr>Region:</Tr> {item.region} <Tr>· Zone:</Tr>{" "}
                {item.availability_zone || <Tr>{"Not recorded"}</Tr>}
              </p>
              <p>
                <Tr>Currency:</Tr> {item.currency || <Tr>{"EUR"}</Tr>}{" "}
                <Tr>(multi-currency conversion is unsupported)</Tr>
              </p>
              <p>
                <Tr>API:</Tr> {item.api_base_url || <Tr>{"Not deployed"}</Tr>}
              </p>
              {admin && (
                <p>
                  <Tr>Provider server ID:</Tr> {item.provider_server_id || <Tr>{"Not recorded"}</Tr>}
                </p>
              )}
            </div>
            {admin && (
              <NodeLifecycle
                nodeId={nodeId}
                current={item.stored_lifecycle_status || "pending"}
                onChanged={() => void resource.reload()}
              />
            )}
          </>
        )}
        {tab === "Security and Access" && (
          <>
            <div className="panel">
              <h2>
                <Tr>Access</Tr>
              </h2>
              <p>
                <Tr>Active agent credentials:</Tr> {item.agent.active_credentials} <Tr>· Last heartbeat:</Tr>{" "}
                {time(item.agent.last_heartbeat_at)}
              </p>
              <p>
                <Tr>
                  No shell access or infrastructure secrets are exposed here. Machine access can be revoked
                  independently from inference API access.
                </Tr>
              </p>
              {admin ? (
                <p>
                  <Tr>Private address:</Tr> {item.private_address || <Tr>{"Not configured"}</Tr>}{" "}
                  <Tr>· SSH user:</Tr> {item.ssh_user || <Tr>{"Not configured"}</Tr>}
                </p>
              ) : (
                <Link href="/dashboard/api-keys">
                  <Tr>Manage model API keys ↗</Tr>
                </Link>
              )}
            </div>
            {admin && <NodeAgentControls nodeId={nodeId} />}
          </>
        )}
      </section>
    </>
  );
}
