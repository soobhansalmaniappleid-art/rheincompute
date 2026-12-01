"use client";
import { Tr } from "@/components/tr";
import { DataPanel, Metric, PortalHeading, useResource } from "@/components/portal-ui";
import { useLanguage, t } from "@/lib/i18n";
import type { Usage } from "@/lib/types";
import { UsageChart } from "@/components/usage-chart";
import { KeyUsage } from "@/components/key-usage";

export default function Page() {
  const { language } = useLanguage();
  const { data, error } = useResource<Usage>("/usage");
  const unavailable = t(language, "Not available yet", "Noch nicht verfügbar");
  return (
    <>
      <PortalHeading
        kicker="CUSTOMER / USAGE"
        title="Usage"
        description="Actual gateway records synchronized from your dedicated GPU node. Estimated gateway spend is not the provider invoice."
      />
      {error && (
        <p className="form-message form-error" role="alert">
          {error}
        </p>
      )}
      {data && (
        <p className="form-message" role="status">
          {!data.available
            ? t(
                language,
                "Usage telemetry is not connected yet.",
                "Die Nutzungstelemetrie ist noch nicht verbunden.",
              )
            : t(
                language,
                "Totals cover synchronized records. Missing samples are excluded from latency and error calculations.",
                "Summen umfassen synchronisierte Datensätze. Fehlende Messwerte werden bei Latenz und Fehlern ausgeschlossen.",
              )}
          {data.last_synced_at && (
            <>
              {" "}
              {t(language, "Last synchronized", "Zuletzt synchronisiert")}:{" "}
              {new Date(data.last_synced_at).toLocaleString(language)}.
            </>
          )}
          {data.total_nodes > 0 && (
            <>
              {" "}
              {data.synced_nodes}/{data.total_nodes}{" "}
              {t(language, "nodes synchronized", "Nodes synchronisiert")}.
            </>
          )}
          {data.stale && (
            <>
              {" "}
              {t(
                language,
                "Some telemetry is missing or older than 15 minutes.",
                "Einige Telemetriedaten fehlen oder sind älter als 15 Minuten.",
              )}
            </>
          )}
        </p>
      )}
      <div className="metric-grid">
        <Metric label="API requests" value={data?.requests ?? unavailable} />
        <Metric label="Input tokens" value={data?.prompt_tokens ?? unavailable} />
        <Metric label="Output tokens" value={data?.completion_tokens ?? unavailable} />
        <Metric
          label="Gateway estimate (USD)"
          value={
            data?.estimated_gateway_spend_usd != null ? `$${data.estimated_gateway_spend_usd}` : unavailable
          }
        />
        <Metric
          label={t(language, "Average latency", "Mittlere Latenz")}
          value={
            data?.average_latency_ms != null
              ? `${Number(data.average_latency_ms).toFixed(0)} ms`
              : unavailable
          }
        />
        <Metric
          label={t(language, "Observed errors", "Beobachtete Fehler")}
          value={data?.error_count ?? unavailable}
        />
        <Metric
          label={t(language, "GPU hours this month (serving)", "GPU-Stunden diesen Monat (aktiv)")}
          value={data?.gpu_hours ?? unavailable}
        />
      </div>
      {data && (
        <p>
          {data.latency_sample_count} {t(language, "requests with latency;", "Anfragen mit Latenz;")}{" "}
          {data.status_sample_count}{" "}
          {t(language, "requests with a known result.", "Anfragen mit bekanntem Ergebnis.")}
        </p>
      )}
      {data && <UsageChart records={data.recent} />}
      <KeyUsage />
      <DataPanel
        title="Recent requests"
        items={data?.recent ?? null}
        empty="No gateway usage has been synchronized yet."
        render={(item) => (
          <div className="data-row" key={item.request_id}>
            <div>
              <strong>{item.model || <Tr>{"Model"}</Tr>}</strong>
              <small>{item.request_id}</small>
            </div>
            <div>
              {item.prompt_tokens} <Tr>in ·</Tr> {item.completion_tokens} <Tr>out</Tr>
              <small>
                {item.latency_ms != null ? `${item.latency_ms} ms` : unavailable} ·{" "}
                {item.succeeded === null
                  ? unavailable
                  : item.succeeded
                    ? t(language, "Success", "Erfolgreich")
                    : t(language, "Failed", "Fehlgeschlagen")}
              </small>
            </div>
            <span>{new Date(item.created_at).toLocaleString(language)}</span>
          </div>
        )}
      />
    </>
  );
}
