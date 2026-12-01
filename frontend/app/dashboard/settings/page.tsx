"use client";
import { Tr } from "@/components/tr";
import { PortalHeading, useResource } from "@/components/portal-ui";
import { BillingDetailsForm } from "@/components/billing-details-form";
import type { User } from "@/lib/types";
export default function Page() {
  const { data, reload } = useResource<User>("/auth/me");
  return (
    <>
      <PortalHeading
        kicker="CUSTOMER / ACCOUNT"
        title="Settings"
        description="Your account and organization details."
      />
      <section className="panel">
        <h2>
          <Tr>Account</Tr>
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
            <Tr>Organizations:</Tr>
          </strong>{" "}
          {data?.organizations.map((x) => x.name).join(", ") || <Tr>{"None"}</Tr>}
        </p>
      </section>
      {data?.organizations.map((organization) => (
        <BillingDetailsForm key={organization.id} organization={organization} onSaved={reload} />
      ))}
    </>
  );
}
