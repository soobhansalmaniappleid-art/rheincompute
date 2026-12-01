"use client";
import { Tr, useT } from "@/components/tr";

import { useState } from "react";
import { DataPanel, PortalHeading, useResource } from "@/components/portal-ui";
import { api, post } from "@/lib/api";
import type { Lead, LeadActivity } from "@/lib/types";

const pageSize = 20;

function ActivityPanel({ lead }: { lead: Lead }) {
  const tr = useT();
  const activity = useResource<LeadActivity[]>(`/admin/leads/${lead.id}/activity`);
  const [kind, setKind] = useState<LeadActivity["kind"]>("note");
  const [body, setBody] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  async function save(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setMessage("");
    try {
      await post(`/admin/leads/${lead.id}/activity`, { kind, body });
      setBody("");
      await activity.reload();
      setMessage(tr("Activity recorded."));
    } catch (cause) {
      setMessage(cause instanceof Error ? cause.message : tr("Unable to record activity"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="panel">
      <h2>
        <Tr>Contact history ·</Tr> {lead.company_name}
      </h2>
      {activity.error && (
        <p className="form-message form-error" role="alert">
          {activity.error}
        </p>
      )}
      {activity.data === null ? (
        <p className="empty">
          <Tr>Loading…</Tr>
        </p>
      ) : activity.data.length === 0 ? (
        <p className="empty">
          <Tr>No contact or internal note recorded yet.</Tr>
        </p>
      ) : (
        <div className="data-list">
          {activity.data.map((item) => (
            <div className="data-row" key={item.id}>
              <div>
                <strong>{item.kind}</strong>
                <small>
                  {item.actor_email} · {new Date(item.created_at).toLocaleString()}
                </small>
              </div>
              <p>{item.body}</p>
            </div>
          ))}
        </div>
      )}
      <form className="portal-form" onSubmit={save}>
        <div className="field">
          <label htmlFor="lead_activity_kind">
            <Tr>Activity type</Tr>
          </label>
          <select
            id="lead_activity_kind"
            value={kind}
            onChange={(event) => setKind(event.target.value as LeadActivity["kind"])}
          >
            <option value="note">
              <Tr>Internal note</Tr>
            </option>
            <option value="email">
              <Tr>Email contact</Tr>
            </option>
            <option value="phone">
              <Tr>Phone contact</Tr>
            </option>
            <option value="meeting">
              <Tr>Meeting</Tr>
            </option>
          </select>
        </div>
        <div className="field">
          <label htmlFor="lead_activity_body">
            <Tr>Details</Tr>
          </label>
          <textarea
            id="lead_activity_body"
            value={body}
            onChange={(event) => setBody(event.target.value)}
            minLength={3}
            maxLength={5000}
            required
          />
        </div>
        {message && (
          <p className="form-message" role="status">
            {message}
          </p>
        )}
        <button className="button button-primary" disabled={busy}>
          <Tr>Save activity ↗</Tr>
        </button>
      </form>
    </section>
  );
}

export default function Page() {
  const tr = useT();
  const [statusFilter, setStatusFilter] = useState("");
  const [offset, setOffset] = useState(0);
  const [selected, setSelected] = useState<Lead | null>(null);
  const path = `/admin/leads?limit=${pageSize}&offset=${offset}${statusFilter ? `&status_filter=${statusFilter}` : ""}`;
  const { data, error, reload } = useResource<Lead[]>(path);
  const [actionMessage, setActionMessage] = useState("");

  async function update(id: string, status: string) {
    setActionMessage("");
    try {
      await api(`/admin/leads/${id}`, { method: "PATCH", body: JSON.stringify({ status }) });
      await reload();
    } catch (cause) {
      setActionMessage(cause instanceof Error ? cause.message : tr("Unable to update request"));
    }
  }

  async function convert(item: Lead) {
    if (!window.confirm(tr("Create a customer organization for {company}?", { company: item.company_name })))
      return;
    setActionMessage("");
    try {
      const result = await post<{ owner_account_linked: boolean }>(`/admin/leads/${item.id}/convert`, {});
      await reload();
      setActionMessage(
        result.owner_account_linked
          ? tr("Customer created and registered owner linked.")
          : tr("Customer created. Assign a registered account in Customers to grant portal access."),
      );
    } catch (cause) {
      setActionMessage(cause instanceof Error ? cause.message : tr("Unable to convert request"));
    }
  }

  return (
    <>
      <PortalHeading
        kicker="CONTROL PLANE / REQUESTS"
        title="Infrastructure requests"
        description="Review, track contact and convert submitted infrastructure requests."
      />
      {(error || actionMessage) && (
        <p className="form-message" role="status">
          {error || actionMessage}
        </p>
      )}
      <div className="field">
        <label htmlFor="lead_status_filter">
          <Tr>Filter by status</Tr>
        </label>
        <select
          id="lead_status_filter"
          value={statusFilter}
          onChange={(event) => {
            setStatusFilter(event.target.value);
            setOffset(0);
            setSelected(null);
          }}
        >
          <option value="">
            <Tr>All requests</Tr>
          </option>
          <option value="new">
            <Tr>New</Tr>
          </option>
          <option value="reviewing">
            <Tr>Reviewing</Tr>
          </option>
          <option value="proposal">
            <Tr>Proposal</Tr>
          </option>
          <option value="closed">
            <Tr>Closed</Tr>
          </option>
        </select>
      </div>
      <DataPanel
        title="Requests"
        items={data}
        empty="No requests match this view."
        render={(item) => (
          <div className="data-row" key={item.id}>
            <div>
              <strong>{item.company_name}</strong>
              <small>
                {item.business_email} · {item.country} · {new Date(item.created_at).toLocaleDateString()}
              </small>
              <small>{item.requirements}</small>
              <small>
                {item.workload_type} · {item.deployment_target} · {item.requested_runtime}
              </small>
              <small>{item.existing_infrastructure}</small>
              {item.package_snapshot?.name && (
                <small>
                  <Tr>Requested scope:</Tr> {item.package_snapshot.name} <Tr>· Management €</Tr>
                  {item.package_snapshot.monthly_fee_eur ?? "custom"} <Tr>· Setup €</Tr>
                  {item.package_snapshot.setup_fee_eur ?? "custom"}
                </small>
              )}
            </div>
            <div>
              <strong>{item.model_name}</strong>
              <small>
                {item.gpu_requirements} · {item.concurrent_users || <Tr>{"Unspecified"}</Tr>}{" "}
                <Tr>concurrent users</Tr>
              </small>
              <small>
                {item.context_length ? (
                  tr("{count} context tokens", { count: item.context_length })
                ) : (
                  <Tr>{"Context undecided"}</Tr>
                )}{" "}
                · {item.monthly_usage} · {item.residency}
              </small>
            </div>
            <div>
              <select
                className="mutation-control"
                aria-label={tr("Status for {company}", { company: item.company_name })}
                value={item.status}
                onChange={(event) => void update(item.id, event.target.value)}
              >
                <option value="new">
                  <Tr>New</Tr>
                </option>
                <option value="reviewing">
                  <Tr>Reviewing</Tr>
                </option>
                <option value="proposal">
                  <Tr>Proposal</Tr>
                </option>
                <option value="closed">
                  <Tr>Closed</Tr>
                </option>
              </select>
              {item.organization_id ? (
                <small>
                  <Tr>Customer</Tr> {item.organization_id.slice(0, 8)}
                </small>
              ) : (
                <button className="action-link" onClick={() => void convert(item)}>
                  <Tr>Convert to customer ↗</Tr>
                </button>
              )}
              <button className="button button-outline" onClick={() => setSelected(item)}>
                <Tr>Contact history</Tr>
              </button>
            </div>
          </div>
        )}
      />
      <div className="form-links">
        <button
          className="button button-outline"
          disabled={offset === 0}
          onClick={() => {
            setOffset(Math.max(0, offset - pageSize));
            setSelected(null);
          }}
        >
          <Tr>Previous</Tr>
        </button>
        <span>
          <Tr>Page</Tr> {Math.floor(offset / pageSize) + 1}
        </span>
        <button
          className="button button-outline"
          disabled={!data || data.length < pageSize}
          onClick={() => {
            setOffset(offset + pageSize);
            setSelected(null);
          }}
        >
          <Tr>Next</Tr>
        </button>
      </div>
      {selected && <ActivityPanel key={selected.id} lead={selected} />}
    </>
  );
}
