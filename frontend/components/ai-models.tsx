"use client";
import { ResourceTable } from "@/components/console/resource-table";
import { useT } from "@/components/tr";
import { euro } from "@/lib/compute";
import type { AiModel } from "@/lib/types";

export const perMillion = (value: string) => `${euro(value, 2)} / 1M`;

/** Models customers can call, with the price per million tokens and where they are processed. */
export function ModelTable({ models, title = "Models" }: { models: AiModel[] | null; title?: string }) {
  const tr = useT();
  return (
    <ResourceTable
      title={title}
      rows={models}
      rowKey={(row) => row.id}
      empty="No models are available yet."
      search={(row) => `${row.alias} ${row.provider ?? ""}`}
      columns={[
        {
          key: "alias",
          header: "Model",
          sort: (row) => row.alias,
          render: (row) => <code>{row.alias}</code>,
        },
        { key: "kind", header: "Type", render: (row) => tr(row.kind === "chat" ? "Chat" : "Embeddings") },
        {
          key: "location",
          header: "Processed in",
          render: (row) => `${row.provider ?? ""} · ${row.country ?? ""} · ${row.region ?? ""}`,
        },
        {
          key: "input",
          header: "Input",
          align: "end",
          sort: (row) => Number(row.price_input_eur_per_m),
          render: (row) => perMillion(row.price_input_eur_per_m),
        },
        {
          key: "output",
          header: "Output",
          align: "end",
          sort: (row) => Number(row.price_output_eur_per_m),
          render: (row) => (row.kind === "chat" ? perMillion(row.price_output_eur_per_m) : "—"),
        },
        { key: "stream", header: "Streaming", render: (row) => tr(row.streaming ? "Yes" : "No") },
      ]}
    />
  );
}
