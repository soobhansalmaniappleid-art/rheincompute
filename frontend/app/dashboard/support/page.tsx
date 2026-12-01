"use client";
import { Tr, useT } from "@/components/tr";
import { FormEvent, useState } from "react";
import { DataPanel, PortalHeading, Status, useResource } from "@/components/portal-ui";
import { post } from "@/lib/api";
import type { SupportTicket, User } from "@/lib/types";
export default function Page() {
  const tr = useT();
  const { data, error, reload } = useResource<SupportTicket[]>("/support");
  const { data: user } = useResource<User>("/auth/me");
  const [message, setMessage] = useState("");
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setMessage("");
    const form = event.currentTarget;
    const values = Object.fromEntries(new FormData(form));
    try {
      await post("/support", values);
      form.reset();
      setMessage(tr("Your support request was saved."));
      await reload();
    } catch (cause) {
      setMessage(cause instanceof Error ? cause.message : tr("Unable to send request"));
    }
  }
  return (
    <>
      <PortalHeading
        kicker="CUSTOMER / SUPPORT"
        title="Support"
        description="Send an infrastructure or operations request from your portal."
      />
      {error && <p className="form-message form-error">{error}</p>}
      <DataPanel
        title="Your requests"
        items={data}
        empty="No support requests yet."
        render={(item) => (
          <div className="data-row" key={item.id}>
            <div>
              <strong>{item.subject}</strong>
              <small>{item.message}</small>
            </div>
            <span>{new Date(item.created_at).toLocaleDateString()}</span>
            <Status value={item.status} />
          </div>
        )}
      />
      <form className="panel portal-form" onSubmit={submit}>
        <div className="field">
          <label htmlFor="organization_id">
            <Tr>Organization</Tr>
          </label>
          <select id="organization_id" name="organization_id" required defaultValue="">
            <option value="" disabled>
              <Tr>Select…</Tr>
            </option>
            {user?.organizations.map((x) => (
              <option value={x.id} key={x.id}>
                {x.name}
              </option>
            ))}
          </select>
        </div>
        <div className="field">
          <label htmlFor="subject">
            <Tr>Subject</Tr>
          </label>
          <input id="subject" name="subject" minLength={3} required />
        </div>
        <div className="field full">
          <label htmlFor="message">
            <Tr>How can we help?</Tr>
          </label>
          <textarea id="message" name="message" minLength={10} required />
        </div>
        {message && <p className="form-message">{message}</p>}
        <button className="button button-primary">
          <Tr>Send request ↗</Tr>
        </button>
      </form>
    </>
  );
}
