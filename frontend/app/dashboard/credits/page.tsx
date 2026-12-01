"use client";
import { Suspense, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { ResourceTable } from "@/components/console/resource-table";
import { Metric, PortalHeading, useResource } from "@/components/portal-ui";
import { Tr, useT } from "@/components/tr";
import { post } from "@/lib/api";
import { euro } from "@/lib/compute";
import { useLanguage } from "@/lib/i18n";
import type { CreditAccount } from "@/lib/types";

const KIND_LABELS: Record<string, string> = {
  topup: "Top-up",
  usage: "GPU usage",
  adjustment: "Adjustment",
  refund: "Refund",
};
const AMOUNTS = [25, 50, 100, 250, 500];

export default function Page() {
  // useSearchParams needs a boundary for static rendering.
  return (
    <Suspense>
      <Credits />
    </Suspense>
  );
}

function Credits() {
  const tr = useT();
  const { language } = useLanguage();
  const result = useSearchParams().get("topup");
  const accounts = useResource<CreditAccount[]>("/customer/credits");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function topUp(organizationId: string, amount: number) {
    setError("");
    setBusy(true);
    try {
      const { url } = await post<{ url: string }>("/customer/credits/checkout", {
        organization_id: organizationId,
        amount_eur: amount,
      });
      window.location.assign(url);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : tr("Could not start the payment"));
      setBusy(false);
    }
  }

  return (
    <>
      <PortalHeading
        kicker="CUSTOMER / CREDITS"
        title="Prepaid credit"
        description="GPU compute is paid from prepaid credit. Every top-up, charge and adjustment is listed here."
      />
      {result === "success" && (
        <p className="form-message" role="status">
          <Tr>
            Payment received by Stripe. Your credit appears here as soon as Stripe confirms it, usually within
            a minute.
          </Tr>
        </p>
      )}
      {result === "cancelled" && (
        <p className="form-message" role="status">
          <Tr>Payment cancelled; nothing was charged.</Tr>
        </p>
      )}
      {(error || accounts.error) && (
        <p className="form-message form-error" role="alert">
          {error || accounts.error}
        </p>
      )}
      {accounts.data?.map((account) => (
        <section key={account.organization_id}>
          <div className="metric-grid">
            <Metric label="Organization" value={account.organization} />
            <Metric label="Balance (EUR)" value={euro(account.balance_eur)} />
            <Metric
              label="Self-service compute"
              value={account.compute_enabled ? tr("Enabled") : tr("Awaiting review")}
            />
          </div>
          <section className="create-section" style={{ marginTop: 20 }}>
            <h2>
              <Tr>Add credit</Tr>
            </h2>
            {account.card_topup ? (
              <>
                <p>
                  <Tr>Pay by card through Stripe. Credit is added after Stripe confirms the payment.</Tr>
                </p>
                <div className="page-actions" style={{ margin: 0 }}>
                  {AMOUNTS.map((amount) => (
                    <button
                      type="button"
                      key={amount}
                      className="button button-outline"
                      disabled={busy}
                      onClick={() => topUp(account.organization_id, amount)}
                    >
                      {euro(amount, 0)}
                    </button>
                  ))}
                </div>
              </>
            ) : (
              <p>
                <Tr>
                  Online card top-up is being activated. Until then our team records credit after payment by
                  bank transfer.
                </Tr>{" "}
                <Link href="/dashboard/support">
                  <Tr>Request a top-up ↗</Tr>
                </Link>
              </p>
            )}
          </section>
          <ResourceTable
            title="Credit history"
            rows={account.entries}
            rowKey={(entry) => entry.id}
            empty="No credit entries yet."
            search={(entry) => `${entry.kind} ${entry.description}`}
            columns={[
              {
                key: "date",
                header: "Date",
                sort: (entry) => entry.created_at,
                render: (entry) => new Date(entry.created_at).toLocaleString(language),
              },
              {
                key: "type",
                header: "Type",
                sort: (entry) => entry.kind,
                render: (entry) => tr(KIND_LABELS[entry.kind] ?? entry.kind),
              },
              { key: "description", header: "Description", render: (entry) => entry.description },
              {
                key: "amount",
                header: "Amount",
                align: "end",
                sort: (entry) => Number(entry.amount_eur),
                render: (entry) =>
                  `${Number(entry.amount_eur) >= 0 ? "+" : "−"}${euro(Math.abs(Number(entry.amount_eur)), 4)}`,
              },
            ]}
          />
        </section>
      ))}
    </>
  );
}
