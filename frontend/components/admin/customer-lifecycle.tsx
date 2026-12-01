"use client";
import { Tr, useT } from "@/components/tr";
import { useState } from "react";
import { ConfirmDialog } from "@/components/confirm-dialog";
import { post } from "@/lib/api";
import type { Organization } from "@/lib/types";
import { toast } from "sonner";

export function CustomerLifecycle({
  customer,
  onChanged,
}: {
  customer: Organization;
  onChanged: () => Promise<void>;
}) {
  const tr = useT();
  const [action, setAction] = useState<"suspend" | "resume" | null>(null);
  const [reason, setReason] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function apply() {
    if (!action) return;
    setBusy(true);
    setError("");
    try {
      await post(`/admin/customers/${customer.id}/${action}`, { confirm: true, reason });
      toast.success(
        action === "suspend"
          ? tr("Customer suspended; application keys revoked")
          : tr("Customer reactivated"),
      );
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : tr("Customer status update failed"));
    } finally {
      await onChanged();
      setBusy(false);
    }
  }
  return (
    <section className="panel">
      <h2>
        <Tr>Customer access ·</Tr> {customer.status}
      </h2>
      {customer.suspension_reason && <p>{customer.suspension_reason}</p>}
      <p>
        <Tr>
          Suspension revokes application keys and blocks new deployment access. GPU capacity remains
          allocated; the customer retains read access and support.
        </Tr>
      </p>
      {customer.status !== "suspended" && (
        <div className="field mutation-control">
          <label htmlFor="suspension_reason">
            <Tr>Suspension reason</Tr>
          </label>
          <input
            id="suspension_reason"
            value={reason}
            onChange={(event) => setReason(event.target.value)}
            minLength={3}
            maxLength={500}
          />
        </div>
      )}
      {error && (
        <p className="form-message form-error" role="alert">
          {error}
        </p>
      )}
      <button
        className="action-link"
        disabled={busy || (customer.status !== "suspended" && reason.trim().length < 3)}
        onClick={() => setAction(customer.status === "suspended" ? "resume" : "suspend")}
      >
        {customer.status === "suspended" ? (
          <Tr>{"Reactivate customer"}</Tr>
        ) : customer.status === "suspending" ? (
          <Tr>{"Retry key revocation"}</Tr>
        ) : (
          <Tr>{"Suspend customer"}</Tr>
        )}{" "}
        ↗
      </button>
      <ConfirmDialog
        open={action !== null}
        onOpenChange={(open) => {
          if (!open) setAction(null);
        }}
        title={action === "suspend" ? "Suspend customer" : "Reactivate customer"}
        description={
          action === "suspend"
            ? "Revoke all active application keys? This interrupts customer API access. Failed revocations leave a visible pending suspension."
            : "Reactivate access? Previously revoked keys remain revoked and must be replaced."
        }
        onConfirm={() => void apply()}
      />
    </section>
  );
}
