"use client";
import { useState } from "react";
import { Download } from "lucide-react";
import { ResourceTable } from "@/components/console/resource-table";
import { Metric, useResource } from "@/components/portal-ui";
import { Tr, useT } from "@/components/tr";
import type { KeyUsage as KeyUsageRow } from "@/lib/types";

/** Monthly usage per API key, so agencies can bill each of their customers. */
export function KeyUsage() {
  const tr = useT();
  const currentMonth = new Date().toISOString().slice(0, 7);
  const [period, setPeriod] = useState(currentMonth);
  const { data } = useResource<KeyUsageRow[]>(`/customer/usage/keys?period=${period}`);
  const rows = Array.isArray(data) ? data : null;
  const sum = (pick: (row: KeyUsageRow) => number) => (rows ?? []).reduce((total, row) => total + pick(row), 0);
  return (
    <>
      {rows && rows.length > 0 && (
        <div className="metric-grid">
          <Metric label="Requests" value={String(sum((row) => row.requests))} />
          <Metric label="Input tokens" value={String(sum((row) => row.prompt_tokens))} />
          <Metric label="Output tokens" value={String(sum((row) => row.completion_tokens))} />
          <Metric label="Errors" value={String(sum((row) => row.errors))} />
        </div>
      )}
      <ResourceTable
        title="Usage by API key"
        rows={rows}
        rowKey={(row) => `${row.organization_id}-${row.key_id ?? "unattributed"}`}
        empty="No gateway usage was recorded in this month."
        search={(row) => row.label}
        toolbar={
          <>
            <input
              type="month"
              className="rt-select"
              value={period}
              max={currentMonth}
              onChange={(event) => event.target.value && setPeriod(event.target.value)}
              aria-label={tr("Month")}
            />
            <a
              className="button button-outline"
              href={`/api/v1/customer/usage/keys.csv?period=${period}`}
              download
            >
              <Download size={15} aria-hidden /> <Tr>CSV</Tr>
            </a>
          </>
        }
        columns={[
          {
            key: "key",
            header: "API key",
            sort: (row) => row.label,
            render: (row) => <strong>{tr(row.label)}</strong>,
          },
          { key: "requests", header: "Requests", align: "end", sort: (row) => row.requests, render: (row) => row.requests },
          {
            key: "input",
            header: "Input tokens",
            align: "end",
            sort: (row) => row.prompt_tokens,
            render: (row) => row.prompt_tokens,
          },
          {
            key: "output",
            header: "Output tokens",
            align: "end",
            sort: (row) => row.completion_tokens,
            render: (row) => row.completion_tokens,
          },
          { key: "errors", header: "Errors", align: "end", sort: (row) => row.errors, render: (row) => row.errors },
          {
            key: "spend",
            header: "Gateway estimate (USD)",
            align: "end",
            sort: (row) => Number(row.estimated_gateway_spend_usd),
            render: (row) => `$${Number(row.estimated_gateway_spend_usd).toFixed(2)}`,
          },
          {
            key: "latency",
            header: "Avg latency (ms)",
            align: "end",
            sort: (row) => row.avg_latency_ms ?? -1,
            render: (row) => row.avg_latency_ms ?? "—",
          },
          {
            key: "limits",
            header: "Limits",
            render: (row) =>
              row.key_id ? `${row.rpm_limit} RPM · ${row.tpm_limit} TPM · $${Number(row.max_budget_usd)}` : "—",
          },
          {
            key: "state",
            header: "Key status",
            render: (row) => (row.key_id ? tr(row.revoked ? "Revoked" : "Active") : "—"),
          },
        ]}
      />
    </>
  );
}
