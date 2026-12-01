"use client";
import { Tr, useT } from "@/components/tr";

import { useState } from "react";
import { AdminCreateForm, DataPanel, PortalHeading, useResource } from "@/components/portal-ui";
import { CustomerLifecycle } from "@/components/admin/customer-lifecycle";
import { CollectionControls, useAdminCollection } from "@/components/admin/collection";
import { api, post } from "@/lib/api";
import type { CustomerDetail, Organization } from "@/lib/types";

function CustomerDetails({ customer, onUpdated }: { customer: Organization; onUpdated: () => void }) {
  const tr = useT();
  const { data, error, reload } = useResource<CustomerDetail>(`/admin/customers/${customer.id}`);
  const [name, setName] = useState(customer.name);
  const [country, setCountry] = useState(customer.country || "");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  async function save(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setMessage("");
    setBusy(true);
    try {
      const updated = await api<Organization>(`/admin/customers/${customer.id}`, {
        method: "PATCH",
        body: JSON.stringify({ name, country }),
      });
      await reload();
      onUpdated();
      setMessage(tr("Customer details updated."));
    } catch (cause) {
      setMessage(cause instanceof Error ? cause.message : tr("Unable to update customer"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="panel">
      <h2>
        {data?.name || customer.name} <Tr>· Customer details</Tr>
      </h2>
      {error && (
        <p className="form-message form-error" role="alert">
          {error}
        </p>
      )}
      {data === null ? (
        <p className="empty">
          <Tr>Loading…</Tr>
        </p>
      ) : (
        <>
          <p>
            <strong>
              <Tr>Members:</Tr>
            </strong>{" "}
            {data.members.length ? (
              data.members.map((x) => `${x.email} (${x.role})`).join(", ")
            ) : (
              <Tr>{"None assigned"}</Tr>
            )}
          </p>
          <p>
            <strong>
              <Tr>GPU nodes:</Tr>
            </strong>{" "}
            {data.nodes.length ? (
              data.nodes.map((x) => `${x.name} (${x.status})`).join(", ")
            ) : (
              <Tr>{"None registered"}</Tr>
            )}
          </p>
          <p>
            <strong>
              <Tr>Deployments:</Tr>
            </strong>{" "}
            {data.deployments.length ? (
              data.deployments.map((x) => `${x.served_name} (${x.status})`).join(", ")
            ) : (
              <Tr>{"None planned"}</Tr>
            )}
          </p>
          <p>
            <strong>
              <Tr>Financial records:</Tr>
            </strong>{" "}
            {data.invoices.length ? (
              data.invoices.map((x) => `${x.period}: €${x.total_eur} (${x.status})`).join(", ")
            ) : (
              <Tr>{"No invoices"}</Tr>
            )}
          </p>
          <form className="portal-form" onSubmit={save}>
            <div className="field">
              <label htmlFor="customer_name">
                <Tr>Organization name</Tr>
              </label>
              <input
                id="customer_name"
                value={name}
                onChange={(event) => setName(event.target.value)}
                minLength={2}
                maxLength={180}
                required
              />
            </div>
            <div className="field">
              <label htmlFor="customer_country">
                <Tr>Country code</Tr>
              </label>
              <input
                id="customer_country"
                value={country}
                onChange={(event) => setCountry(event.target.value.toUpperCase())}
                minLength={2}
                maxLength={2}
                pattern="[A-Z]{2}"
                required
              />
            </div>
            {message && (
              <p className="form-message" role="status">
                {message}
              </p>
            )}
            <button className="button button-primary" disabled={busy}>
              <Tr>Save customer ↗</Tr>
            </button>
          </form>
          <CustomerLifecycle
            customer={data}
            onChanged={async () => {
              await reload();
              onUpdated();
            }}
          />
        </>
      )}
    </section>
  );
}

export default function Page() {
  const tr = useT();
  const { data, error, reload, controls } = useAdminCollection<Organization>("/admin/customers");
  const [selected, setSelected] = useState("");
  const [detailCustomer, setDetailCustomer] = useState<Organization | null>(null);
  const [email, setEmail] = useState("");
  const [message, setMessage] = useState("");

  async function assign(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setMessage("");
    try {
      await post(`/admin/customers/${selected}/members`, { email, role: "member" });
      setEmail("");
      setMessage(tr("Registered account assigned to customer."));
    } catch (cause) {
      setMessage(cause instanceof Error ? cause.message : tr("Unable to assign member"));
    }
  }

  return (
    <>
      <PortalHeading
        kicker="CONTROL PLANE / CUSTOMERS"
        title="Customers"
        description="Organizations with access to RheinCompute infrastructure."
      />
      {error && <p className="form-message form-error">{error}</p>}
      <CollectionControls controls={controls} statuses={["active", "suspending", "suspended"]} />
      <DataPanel
        title="Organizations"
        items={data}
        empty="No organizations registered yet."
        render={(item) => (
          <div className="data-row" key={item.id}>
            <strong>{item.name}</strong>
            <span>
              {item.country} · {item.status}
            </span>
            <button className="button button-outline" onClick={() => setDetailCustomer(item)}>
              <Tr>View details ↗</Tr>
            </button>
          </div>
        )}
      />
      {detailCustomer && (
        <CustomerDetails key={detailCustomer.id} customer={detailCustomer} onUpdated={() => void reload()} />
      )}
      <AdminCreateForm
        endpoint="/admin/customers"
        fields={[
          { name: "name", label: "Organization name", required: true },
          { name: "country", label: "Two-letter country code", required: true },
          { name: "owner_email", label: "Registered account owner email", type: "email", required: true },
        ]}
        onCreated={reload}
      />
      <form className="panel portal-form" onSubmit={assign}>
        <h2>
          <Tr>Assign registered member</Tr>
        </h2>
        <div className="field">
          <label htmlFor="member_customer">
            <Tr>Customer</Tr>
          </label>
          <select
            id="member_customer"
            value={selected}
            onChange={(event) => setSelected(event.target.value)}
            required
          >
            <option value="" disabled>
              <Tr>Select…</Tr>
            </option>
            {data?.map((item) => (
              <option value={item.id} key={item.id}>
                {item.name}
              </option>
            ))}
          </select>
        </div>
        <div className="field">
          <label htmlFor="member_email">
            <Tr>Registered account email</Tr>
          </label>
          <input
            id="member_email"
            type="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            required
          />
        </div>
        {message && (
          <p className="form-message" role="status">
            {message}
          </p>
        )}
        <button className="button button-primary" type="submit">
          <Tr>Assign member ↗</Tr>
        </button>
      </form>
    </>
  );
}
