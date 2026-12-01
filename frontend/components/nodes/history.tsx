"use client";
import { Tr } from "@/components/tr";
import { useState } from "react";
import { DataPanel, useResource } from "@/components/portal-ui";
export function NodeHistory({ base, kind }: { base: string; kind: "events" | "logs" | "audit" }) {
  const [offset, setOffset] = useState(0);
  const endpoint = `${base}/${kind}${kind === "events" ? `?limit=20&offset=${offset}` : ""}`;
  const resource =
    useResource<
      { id: string; kind?: string; message?: string; phase?: string; action?: string; created_at: string }[]
    >(endpoint);
  if (resource.error)
    return (
      <p role="alert" className="form-message form-error">
        {resource.error}
      </p>
    );
  return (
    <>
      <p>
        {kind === "events" ? (
          <Tr>{"Recorded node events, newest first."}</Tr>
        ) : (
          <Tr>
            {
              "Latest 100 safe task outcomes or authorized action records. Raw shell output and secrets are excluded."
            }
          </Tr>
        )}
      </p>
      <DataPanel
        title={kind}
        items={resource.data}
        empty="No records available."
        render={(item) => (
          <div className="data-row" key={item.id}>
            <strong>{item.kind || item.phase || item.action}</strong>
            <span>{item.message}</span>
            <small>{new Date(item.created_at).toLocaleString()}</small>
          </div>
        )}
      />
      {kind === "events" && (
        <div className="form-links">
          <button
            className="button button-outline"
            disabled={offset === 0}
            onClick={() => setOffset(Math.max(0, offset - 20))}
          >
            <Tr>Previous</Tr>
          </button>
          <button
            className="button button-outline"
            disabled={!resource.data || resource.data.length < 20}
            onClick={() => setOffset(offset + 20)}
          >
            <Tr>Next</Tr>
          </button>
        </div>
      )}
    </>
  );
}
