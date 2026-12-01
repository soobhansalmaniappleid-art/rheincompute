"use client";
import { Tr } from "@/components/tr";
import Link from "next/link";
import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { useLanguage, t } from "@/lib/i18n";
import { PortalHeading, Status } from "@/components/portal-ui";
import type { Node, Deployment } from "@/lib/types";

type Metrics = {
  cpu_pct: number | null;
  ram_pct: number | null;
  disk_pct: number | null;
  network_rx_bytes_per_sec: number | null;
  network_tx_bytes_per_sec: number | null;
  gpus: {
    index: number;
    name: string;
    utilization_pct: number | null;
    memory_used_mib: number | null;
    memory_total_mib: number | null;
    temperature_c: number | null;
    power_w: number | null;
  }[];
};
type CommandNode = Node & {
  provider_name: string;
  deployments: Deployment[];
  telemetry: { observed_at: string; stale: boolean; metrics: Metrics } | null;
};
export function CommandCenter({ admin = false }: { admin?: boolean }) {
  const { language } = useLanguage();
  const [filter, setFilter] = useState("");
  const path = `/${admin ? "admin" : "customer"}/command-center`;
  const query = useQuery<{ nodes: CommandNode[]; limit: number }>({
    queryKey: ["resource", path],
    queryFn: ({ signal }) => api(path, { signal }),
    refetchInterval: 45000,
  });
  const unavailable = t(language, "Not available", "Nicht verfügbar");
  const value = (number: number | null, unit: string) =>
    number === null ? unavailable : `${number.toFixed(1)} ${unit}`;
  const nodes = query.data?.nodes.filter((item) =>
    [item.name, item.provider_name, item.region, item.gpu_model, item.status]
      .join(" ")
      .toLowerCase()
      .includes(filter.toLowerCase()),
  );
  return (
    <>
      <PortalHeading
        kicker="ONE WORKLOAD / ANY INFRASTRUCTURE"
        title={t(language, "Infrastructure Command Center", "Infrastruktur-Kommandozentrale")}
        description={t(
          language,
          "One view across your registered providers and nodes. Hardware reports, inference status and recorded cost estimates are distinct.",
          "Eine Ansicht für registrierte Anbieter und Nodes. Hardwareberichte, Inferenzstatus und erfasste Kostenschätzungen sind getrennt.",
        )}
      />
      <div className="field">
        <label htmlFor="node_filter">
          {t(language, "Filter provider, node, region or GPU", "Anbieter, Node, Region oder GPU filtern")}
        </label>
        <input id="node_filter" value={filter} onChange={(event) => setFilter(event.target.value)} />
      </div>
      {query.error && (
        <p role="alert" className="form-message form-error">
          {query.error.message}
        </p>
      )}
      {query.isPending && <p role="status">{t(language, "Loading nodes…", "Nodes werden geladen…")}</p>}
      {nodes?.length === 0 && (
        <p>{t(language, "No nodes match this view.", "Keine Nodes passen zu dieser Ansicht.")}</p>
      )}
      {query.data && query.data.nodes.length >= query.data.limit && (
        <p>
          {t(
            language,
            "The first 500 registered nodes are shown.",
            "Die ersten 500 registrierten Nodes werden angezeigt.",
          )}
        </p>
      )}
      {nodes?.map((item) => (
        <article className="panel" key={item.id}>
          <h2>
            <Link href={`/${admin ? "admin" : "dashboard"}/infrastructure/nodes/${item.id}`}>
              {item.name} ↗
            </Link>{" "}
            <Status value={item.lifecycle_status || "pending"} />
          </h2>
          <p>
            <Tr>Inference service:</Tr> <Status value={item.status} />
          </p>
          <p>
            {item.provider_name} · {item.region} · {item.gpu_model} · {item.vram_gb ?? "—"} <Tr>GB VRAM ·</Tr>{" "}
            {item.gpu_count} <Tr>GPU</Tr>
          </p>
          <p>
            {item.cpu_cores ?? "—"} <Tr>CPU ·</Tr> {item.ram_gb ?? "—"} <Tr>GB RAM ·</Tr>{" "}
            {item.storage_gb ?? "—"} <Tr>GB storage</Tr>
          </p>
          <p>
            {t(language, "Recorded hourly cost", "Erfasste Stundenkosten")}:{" "}
            {item.hourly_cost_eur === null ? unavailable : `€${item.hourly_cost_eur}`} ·{" "}
            {t(language, "Monthly estimate", "Monatliche Schätzung")}:{" "}
            {item.provider_monthly_eur === null ? unavailable : `€${item.provider_monthly_eur}`}
          </p>
          {item.telemetry ? (
            <>
              <p>
                {item.telemetry.stale
                  ? t(language, "Stale agent report", "Veralteter Agent-Bericht")
                  : t(language, "Recent agent report", "Aktueller Agent-Bericht")}{" "}
                · {new Date(item.telemetry.observed_at).toLocaleString()}
              </p>
              <p>
                <Tr>CPU</Tr> {value(item.telemetry.metrics.cpu_pct, "%")} <Tr>· RAM</Tr>{" "}
                {value(item.telemetry.metrics.ram_pct, "%")} <Tr>· Disk</Tr>{" "}
                {value(item.telemetry.metrics.disk_pct, "%")}
              </p>
              <p>
                <Tr>Network RX</Tr> {value(item.telemetry.metrics.network_rx_bytes_per_sec, "B/s")}{" "}
                <Tr>· TX</Tr> {value(item.telemetry.metrics.network_tx_bytes_per_sec, "B/s")}
              </p>
              {item.telemetry.metrics.gpus.length === 0 && (
                <p>{t(language, "GPU sensors unavailable", "GPU-Sensoren nicht verfügbar")}</p>
              )}
              {item.telemetry.metrics.gpus.map((gpu) => (
                <p key={gpu.index}>
                  <Tr>GPU</Tr> {gpu.index}: {gpu.name} · {value(gpu.utilization_pct, "%")} ·{" "}
                  {value(gpu.memory_used_mib, "MiB")} / {value(gpu.memory_total_mib, "MiB")} ·{" "}
                  {value(gpu.temperature_c, "°C")} · {value(gpu.power_w, "W")}
                </p>
              ))}
            </>
          ) : (
            <p>
              {t(
                language,
                "No agent telemetry received. Hardware readings are unavailable.",
                "Keine Agent-Telemetrie empfangen. Hardwaremesswerte sind nicht verfügbar.",
              )}
            </p>
          )}
          <h3>{t(language, "Model deployments", "Modellbereitstellungen")}</h3>
          {item.deployments.length === 0 ? (
            <p>{t(language, "No deployment registered.", "Keine Bereitstellung registriert.")}</p>
          ) : (
            item.deployments.map((deployment) => (
              <p key={deployment.id}>
                {deployment.model_id} <Status value={deployment.status} />
              </p>
            ))
          )}
          {item.api_base_url && (
            <p>
              <Tr>API:</Tr> <code>{item.api_base_url}</code>
            </p>
          )}
        </article>
      ))}
    </>
  );
}
