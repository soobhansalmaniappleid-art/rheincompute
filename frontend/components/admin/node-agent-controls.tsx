"use client";
import { Tr, useT } from "@/components/tr";
import { useState } from "react";
import { useResource } from "@/components/portal-ui";
import { ConfirmDialog } from "@/components/confirm-dialog";
import { post } from "@/lib/api";

type Credential = { id: string; expires_at: string; revoked_at: string | null; last_used_at: string | null };
export function NodeAgentControls({ nodeId }: { nodeId: string }) {
  const tr = useT();
  const resource = useResource<Credential[]>(`/admin/nodes/${nodeId}/agent-credentials`);
  const [pending, setPending] = useState<string | null>(null),
    [secret, setSecret] = useState("");
  const [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  async function execute() {
    if (!pending) return;
    setBusy(true);
    setError("");
    try {
      const result = await post<{ secret?: string }>(
        pending === "enroll"
          ? `/admin/nodes/${nodeId}/agent-enrollments`
          : `/admin/nodes/${nodeId}/agent-credentials/${pending}/revoke`,
        { confirm: true },
      );
      setSecret(result.secret || "");
      await resource.reload();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : tr("Agent operation failed"));
    } finally {
      setBusy(false);
      setPending(null);
    }
  }
  return (
    <section className="panel">
      <h2>
        <Tr>Read-only node agent</Tr>
      </h2>
      <p>
        <Tr>
          Generate a one-time registration token valid for ten minutes. Install the protected configuration
          over private SSH. The agent exchanges it for a revocable 90-day telemetry credential; it cannot run
          remote commands.
        </Tr>
      </p>
      {(error || resource.error) && (
        <p role="alert" className="form-message form-error">
          {error || resource.error}
        </p>
      )}
      {secret && (
        <div className="form-message">
          <p>
            <Tr>
              Copy this ten-minute registration token once into the private node configuration. Revoke any
              existing credential before registering a replacement.
            </Tr>
          </p>
          <code style={{ overflowWrap: "anywhere" }}>{secret}</code>
          <button className="button button-outline" onClick={() => setSecret("")}>
            <Tr>Hide credential</Tr>
          </button>
        </div>
      )}
      {resource.data?.map((item) => (
        <div className="data-row" key={item.id}>
          <span>
            <Tr>Expires</Tr> {new Date(item.expires_at).toLocaleDateString()} ·{" "}
            {item.last_used_at ? (
              tr("Last report {time}", { time: new Date(item.last_used_at).toLocaleString() })
            ) : (
              <Tr>{"No reports received"}</Tr>
            )}
          </span>
          {item.revoked_at ? (
            <span>
              <Tr>Revoked</Tr>
            </span>
          ) : (
            <button className="button button-outline" disabled={busy} onClick={() => setPending(item.id)}>
              <Tr>Revoke agent</Tr>
            </button>
          )}
        </div>
      ))}
      <button className="button button-primary" disabled={busy} onClick={() => setPending("enroll")}>
        <Tr>Enroll telemetry agent</Tr>
      </button>
      <ConfirmDialog
        open={pending !== null}
        onOpenChange={(open) => {
          if (!open) setPending(null);
        }}
        title="Change agent access"
        description="Confirm a node-scoped telemetry credential change. Revocation stops incoming reports; inference services are untouched."
        onConfirm={() => void execute()}
      />
    </section>
  );
}
