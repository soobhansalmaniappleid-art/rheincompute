"use client";
import { Tr, useT } from "@/components/tr";
import { useState } from "react";
import { ConfirmDialog } from "@/components/confirm-dialog";
import { post } from "@/lib/api";
import { nodeStates } from "./types";
export function NodeLifecycle({
  nodeId,
  current,
  onChanged,
}: {
  nodeId: string;
  current: string;
  onChanged: () => void;
}) {
  const tr = useT();
  const [state, setState] = useState(current),
    [reason, setReason] = useState(""),
    [confirm, setConfirm] = useState(false),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  async function save() {
    setBusy(true);
    setError("");
    try {
      await post(`/admin/nodes/${nodeId}/lifecycle`, { state, reason, confirm: true });
      onChanged();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : tr("State change failed"));
    } finally {
      setBusy(false);
      setConfirm(false);
    }
  }
  return (
    <form
      className="panel portal-form"
      onSubmit={(event) => {
        event.preventDefault();
        setConfirm(true);
      }}
    >
      <h2>
        <Tr>Administrative lifecycle</Tr>
      </h2>
      <p>
        <Tr>
          This changes inventory policy; it does not stop or delete a service. Maintenance blocks new
          deployment jobs. Retiring requires stopped services and revoked agent credentials. The reason is
          visible in customer event history.
        </Tr>
      </p>
      <div className="field">
        <label htmlFor="lifecycle_state">
          <Tr>New lifecycle state</Tr>
        </label>
        <select id="lifecycle_state" value={state} onChange={(event) => setState(event.target.value)}>
          {nodeStates.map((item) => (
            <option key={item}>{item}</option>
          ))}
        </select>
      </div>
      <div className="field">
        <label htmlFor="lifecycle_reason">
          <Tr>Reason</Tr>
        </label>
        <textarea
          id="lifecycle_reason"
          value={reason}
          onChange={(event) => setReason(event.target.value)}
          minLength={10}
          maxLength={1000}
          required
        />
      </div>
      {error && (
        <p role="alert" className="form-message form-error">
          {error}
        </p>
      )}
      <button className="button button-primary" disabled={busy || current === "retired"}>
        <Tr>Review state change</Tr>
      </button>
      <ConfirmDialog
        open={confirm}
        onOpenChange={setConfirm}
        title="Change node lifecycle"
        description={tr(
          "Record {state} for this node? Runtime changes require a separate approved operation.",
          { state: tr(state) },
        )}
        onConfirm={() => void save()}
      />
    </form>
  );
}
