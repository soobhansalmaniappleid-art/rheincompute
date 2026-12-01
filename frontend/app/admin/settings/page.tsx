"use client";
import { Tr, useT } from "@/components/tr";

import { useState } from "react";
import { DataPanel, PortalHeading, useResource } from "@/components/portal-ui";
import { CollectionControls, useAdminCollection } from "@/components/admin/collection";
import { api, post } from "@/lib/api";
import type { User } from "@/lib/types";

type Staff = Pick<User, "id" | "email" | "full_name" | "system_role">;

function StaffSettings() {
  const tr = useT();
  const staff = useResource<Staff[]>("/admin/staff");
  const [email, setEmail] = useState("");
  const [role, setRole] = useState<"admin" | "operator">("operator");
  const [message, setMessage] = useState("");

  async function assign(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setMessage("");
    try {
      await post("/admin/staff", { email, system_role: role });
      setEmail("");
      await staff.reload();
      setMessage(tr("Staff role assigned."));
    } catch (cause) {
      setMessage(cause instanceof Error ? cause.message : tr("Unable to assign role"));
    }
  }

  async function change(item: Staff, system_role: User["system_role"]) {
    if (!window.confirm(tr("Change {email} to {role}?", { email: item.email, role: system_role }))) return;
    setMessage("");
    try {
      await api(`/admin/staff/${item.id}`, { method: "PATCH", body: JSON.stringify({ system_role }) });
      await staff.reload();
      setMessage(tr("Staff role updated."));
    } catch (cause) {
      setMessage(cause instanceof Error ? cause.message : tr("Unable to change role"));
    }
  }

  return (
    <>
      {message && (
        <p className="form-message" role="status">
          {message}
        </p>
      )}
      {staff.error && (
        <p className="form-message form-error" role="alert">
          {staff.error}
        </p>
      )}
      <DataPanel
        title="Staff access"
        items={staff.data}
        empty="No staff accounts found."
        render={(item) => (
          <div className="data-row" key={item.id}>
            <div>
              <strong>{item.full_name}</strong>
              <small>{item.email}</small>
            </div>
            <select
              aria-label={tr("Role for {email}", { email: item.email })}
              value={item.system_role}
              onChange={(event) => void change(item, event.target.value as User["system_role"])}
            >
              <option value="super_admin">
                <Tr>Super administrator</Tr>
              </option>
              <option value="admin">
                <Tr>Administrator</Tr>
              </option>
              <option value="operator">
                <Tr>Read-only operator</Tr>
              </option>
              <option value="customer">
                <Tr>Customer</Tr>
              </option>
            </select>
          </div>
        )}
      />
      <form className="panel portal-form" onSubmit={assign}>
        <h2>
          <Tr>Assign staff access</Tr>
        </h2>
        <p>
          <Tr>The account must be registered before you can give it a staff role.</Tr>
        </p>
        <div className="field">
          <label htmlFor="staff_email">
            <Tr>Account email</Tr>
          </label>
          <input
            id="staff_email"
            type="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            required
          />
        </div>
        <div className="field">
          <label htmlFor="staff_role">
            <Tr>Role</Tr>
          </label>
          <select
            id="staff_role"
            value={role}
            onChange={(event) => setRole(event.target.value as "admin" | "operator")}
          >
            <option value="operator">
              <Tr>Read-only operator</Tr>
            </option>
            <option value="admin">
              <Tr>Administrator</Tr>
            </option>
          </select>
        </div>
        <button className="button button-primary">
          <Tr>Assign role ↗</Tr>
        </button>
      </form>
    </>
  );
}

function AuditHistory() {
  const history = useAdminCollection<{
    id: string;
    actor_id: string;
    action: string;
    subject_type: string;
    subject_id: string;
    created_at: string;
  }>("/admin/audit-logs");
  return (
    <>
      {history.error && <p role="alert">{history.error}</p>}
      <CollectionControls controls={history.controls} sorts={["created_at"]} />
      <DataPanel
        title="Audit history"
        items={history.data}
        empty="No audit entries match this view."
        render={(item) => (
          <div className="data-row" key={item.id}>
            <div>
              <strong>{item.action}</strong>
              <small>
                {item.subject_type} · {item.subject_id}
              </small>
            </div>
            <small>
              <Tr>Actor</Tr> {item.actor_id}
            </small>
            <time>{new Date(item.created_at).toLocaleString()}</time>
          </div>
        )}
      />
    </>
  );
}

export default function Page() {
  const { data, error } = useResource<User>("/auth/me");
  return (
    <>
      <PortalHeading
        kicker="CONTROL PLANE / SETTINGS"
        title="Settings"
        description="Staff identity and deployment boundaries."
      />
      {error && <p className="form-message form-error">{error}</p>}
      <section className="panel">
        <h2>
          <Tr>Signed-in account</Tr>
        </h2>
        <p>
          <strong>
            <Tr>Name:</Tr>
          </strong>{" "}
          {data?.full_name || <Tr>{"Loading…"}</Tr>}
        </p>
        <p>
          <strong>
            <Tr>Email:</Tr>
          </strong>{" "}
          {data?.email || <Tr>{"Loading…"}</Tr>}
        </p>
        <p>
          <strong>
            <Tr>Role:</Tr>
          </strong>{" "}
          {data?.system_role || <Tr>{"Loading…"}</Tr>}
        </p>
        <p>
          <Tr>
            GPU jobs require a registered private node, matching secrets, reviewed images, and an active
            worker. Check Deployments for each job's actual state.
          </Tr>
        </p>
      </section>
      {data?.system_role === "super_admin" && <StaffSettings />}
      <AuditHistory />
    </>
  );
}
