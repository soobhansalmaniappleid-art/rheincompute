"use client";
import { Tr } from "@/components/tr";
import { DataPanel, Metric, PortalHeading, Status, useResource } from "@/components/portal-ui";
import { useLanguage, t } from "@/lib/i18n";
import type { Deployment, Metric as NodeMetric, Node, Organization, Usage } from "@/lib/types";

type Overview = {
  organizations: Organization[];
  nodes: Node[];
  deployments: Deployment[];
  open_incidents: number;
  metrics: Record<string, NodeMetric>;
  monthly_management_fee_eur: string | null;
  estimated_gpu_cost_eur: string | null;
  usage: Usage;
};

export default function Page() {
  const { language } = useLanguage();
  const { data, error } = useResource<Overview>("/dashboard/overview");
  const unavailable = t(language, "Not available yet", "Noch nicht verfügbar");
  const running = data?.deployments.filter(
    (item) =>
      item.status === "running" &&
      data.nodes.some((node) => node.id === item.node_id && node.status === "running"),
  );
  return (
    <>
      <PortalHeading
        kicker="CUSTOMER / OVERVIEW"
        title="Your infrastructure"
        description="Your assigned nodes, active model plans, and operational status."
      />
      {error && (
        <p className="form-message form-error" role="alert">
          {error}
        </p>
      )}
      <div className="metric-grid">
        <Metric label="GPU nodes" value={data?.nodes.length ?? "—"} />
        <Metric
          label={t(language, "Active deployments", "Aktive Bereitstellungen")}
          value={running?.length ?? "—"}
        />
        <Metric label="Open incidents" value={data?.open_incidents ?? "—"} />
        <Metric
          label={t(language, "Monthly management fee", "Monatliche Verwaltungsgebühr")}
          value={
            data?.monthly_management_fee_eur != null ? `€${data.monthly_management_fee_eur}` : unavailable
          }
        />
        <Metric
          label={t(language, "Estimated monthly GPU cost", "Geschätzte monatliche GPU-Kosten")}
          value={data?.estimated_gpu_cost_eur != null ? `€${data.estimated_gpu_cost_eur}` : unavailable}
        />
        <Metric
          label={t(language, "Synchronized API requests", "Synchronisierte API-Anfragen")}
          value={data?.usage.requests ?? unavailable}
        />
      </div>
      {data?.usage.stale && (
        <p className="form-message">
          {t(
            language,
            "Usage telemetry is incomplete or older than 15 minutes.",
            "Nutzungstelemetrie ist unvollständig oder älter als 15 Minuten.",
          )}
        </p>
      )}
      <DataPanel
        title="Your GPU nodes"
        items={data?.nodes ?? null}
        empty="No GPU node has been assigned yet. Your infrastructure request will be reviewed first."
        render={(item) => {
          const sample = data?.metrics[item.id];
          const models = data?.deployments.filter((model) => model.node_id === item.id);
          return (
            <div className="data-row" key={item.id}>
              <div>
                <strong>{item.name}</strong>
                <small>
                  {item.gpu_model} · {item.region}
                </small>
                <small>
                  {sample?.gpu_utilization_pct != null
                    ? `${sample.gpu_utilization_pct}% GPU · ${sample.vram_used_mib ?? "—"} MiB VRAM`
                    : t(language, "Live GPU metrics unavailable", "Live-GPU-Messwerte nicht verfügbar")}
                </small>
                <small>
                  {models?.map((model) => `${model.model_id} (${model.status})`).join(", ") ||
                    t(language, "No model deployed", "Kein Modell bereitgestellt")}
                </small>
                {item.api_base_url && (
                  <small>
                    <Tr>API:</Tr> <code>{item.api_base_url}</code>
                  </small>
                )}
              </div>
              <span>
                {item.gpu_count} <Tr>GPU</Tr>
                {item.gpu_count > 1 ? "s" : ""}
              </span>
              <Status value={item.status} />
            </div>
          );
        }}
      />
    </>
  );
}
