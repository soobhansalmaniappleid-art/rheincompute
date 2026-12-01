"use client";
import { Tr } from "@/components/tr";
import Link from "next/link";
import { useState } from "react";
import { DataPanel, PortalHeading, Status, useResource } from "@/components/portal-ui";
import { useLanguage, t } from "@/lib/i18n";
import type { Node } from "@/lib/types";
import { nodeStates } from "./types";

export function NodeInventory({ admin = false }: { admin?: boolean }) {
  const { language } = useLanguage();
  const [search, setSearch] = useState(""),
    [state, setState] = useState(""),
    [offset, setOffset] = useState(0);
  const base = admin ? "/admin/infrastructure/nodes" : "/customer/nodes";
  const params = new URLSearchParams({ limit: "20", offset: String(offset), q: search });
  if (state) params.set("state_filter", state);
  const resource = useResource<Node[]>(`${base}?${params}`);
  return (
    <>
      <PortalHeading
        kicker="INFRASTRUCTURE / REGISTRY"
        title={t(language, "Nodes", "Nodes")}
        description={t(
          language,
          "Registered customer hardware and provider capacity. Administrative lifecycle is distinct from inference service status.",
          "Registrierte Kundenhardware und Anbieterkapazität. Der administrative Lebenszyklus ist vom Inferenzstatus getrennt.",
        )}
      />
      <div className="portal-form">
        <div className="field">
          <label htmlFor="inventory_search">{t(language, "Search nodes", "Nodes suchen")}</label>
          <input
            id="inventory_search"
            value={search}
            onChange={(event) => {
              setSearch(event.target.value);
              setOffset(0);
            }}
          />
        </div>
        <div className="field">
          <label htmlFor="inventory_state">{t(language, "Lifecycle", "Lebenszyklus")}</label>
          <select
            id="inventory_state"
            value={state}
            onChange={(event) => {
              setState(event.target.value);
              setOffset(0);
            }}
          >
            <option value="">
              <Tr>All</Tr>
            </option>
            {nodeStates.map((item) => (
              <option key={item}>{item}</option>
            ))}
          </select>
        </div>
      </div>
      {resource.error ? (
        <p role="alert" className="form-message form-error">
          {resource.error}
        </p>
      ) : (
        <DataPanel
          title="Nodes"
          items={resource.data}
          empty="No nodes match this view."
          render={(item) => (
            <div className="data-row" key={item.id}>
              <div>
                <Link href={`/${admin ? "admin" : "dashboard"}/infrastructure/nodes/${item.id}`}>
                  <strong>{item.name} ↗</strong>
                </Link>
                <small>
                  {item.region} · {item.ownership_type?.replaceAll("_", " ")}
                </small>
              </div>
              <span>
                {item.gpu_model} · {item.gpu_count} <Tr>GPU ·</Tr> {item.vram_gb ?? "—"} <Tr>GB</Tr>
              </span>
              <div>
                <Status value={item.lifecycle_status || "pending"} />
                <small>
                  <Tr>Inference:</Tr> {item.status}
                </small>
              </div>
            </div>
          )}
        />
      )}
      <div className="form-links">
        <button
          className="button button-outline"
          disabled={offset === 0}
          onClick={() => setOffset(Math.max(0, offset - 20))}
        >
          <Tr>Previous</Tr>
        </button>
        <span>
          <Tr>Page</Tr> {offset / 20 + 1}
        </span>
        <button
          className="button button-outline"
          disabled={!resource.data || resource.data.length < 20}
          onClick={() => setOffset(offset + 20)}
        >
          <Tr>Next</Tr>
        </button>
      </div>
    </>
  );
}
