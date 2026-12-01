import type { Node, Deployment, Incident } from "@/lib/types";
export type NodeDetailData = Node & {
  provider_name: string | null;
  hardware_inventory: Record<string, unknown>;
  deployments: Deployment[];
  incidents: Incident[];
  telemetry: {
    observed_at: string;
    recorded_at: string;
    stale: boolean;
    metrics: Record<string, unknown>;
  } | null;
  agent: { active_credentials: number; last_heartbeat_at: string | null };
  cost: { period: string; confirmed_provider_cost_eur: string | null; allocation: string };
};
export const nodeStates = [
  "pending",
  "registering",
  "online",
  "offline",
  "degraded",
  "maintenance",
  "provisioning",
  "failed",
  "retired",
];
