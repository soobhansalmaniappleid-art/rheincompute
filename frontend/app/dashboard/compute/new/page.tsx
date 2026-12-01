"use client";
import { FormEvent, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { toast } from "sonner";
import { PortalHeading, useResource } from "@/components/portal-ui";
import { Tr, useT } from "@/components/tr";
import { Button } from "@/components/ui/button";
import { post } from "@/lib/api";
import { RUNTIMES, euro } from "@/lib/compute";
import type { ComputeInstance, ComputeOffer, CreditAccount, SshKey } from "@/lib/types";

// Average hours per month used for the estimate; billing itself is per second.
const HOURS_PER_MONTH = 730;

export default function Page() {
  const tr = useT();
  const router = useRouter();
  const offers = useResource<ComputeOffer[]>("/customer/compute/offers");
  const accounts = useResource<CreditAccount[]>("/customer/credits");
  const keys = useResource<SshKey[]>("/customer/ssh-keys");
  const [keyIds, setKeyIds] = useState<string[] | null>(null);
  const enabledAccounts = accounts.data?.filter((item) => item.compute_enabled) ?? [];
  const [offerId, setOfferId] = useState("");
  const [organizationId, setOrganizationId] = useState("");
  const [runtime, setRuntime] = useState<ComputeInstance["runtime"]>("vllm");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const offer = offers.data?.find((item) => item.id === offerId) ?? offers.data?.[0];
  const account =
    enabledAccounts.find((item) => item.organization_id === organizationId) ?? enabledAccounts[0];
  const hourly = offer ? Number(offer.hourly_price_eur) : 0;
  const required = Math.max(5, hourly * 2);
  const balance = account ? Number(account.balance_eur) : 0;
  const accountKeys = keys.data?.filter((item) => item.organization_id === account?.organization_id) ?? [];
  // Every key of the organization is preselected until the customer changes the choice.
  const chosenKeys = (keyIds ?? accountKeys.map((item) => item.id)).filter((id) =>
    accountKeys.some((item) => item.id === id),
  );

  async function create(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!offer || !account) return;
    setError("");
    setBusy(true);
    const values = Object.fromEntries(new FormData(event.currentTarget)) as Record<string, string>;
    try {
      await post("/customer/compute/instances", {
        organization_id: account.organization_id,
        offer_id: offer.id,
        name: values.name,
        runtime,
        model_id: values.model_id || null,
        ssh_key_ids: chosenKeys,
      });
      toast.success(tr("GPU instance ordered"));
      router.push("/dashboard/compute");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : tr("Could not order the GPU instance"));
      setBusy(false);
    }
  }

  return (
    <>
      <PortalHeading
        kicker="CUSTOMER / COMPUTE / CREATE"
        title="Create a GPU instance"
        description="Choose a GPU, software and name. Billing starts when the server is running."
      />
      <p>
        <Link href="/dashboard/compute">
          <Tr>← GPU instances</Tr>
        </Link>
      </p>
      {error && (
        <p className="form-message form-error" role="alert">
          {error}
        </p>
      )}
      {accounts.data && enabledAccounts.length === 0 ? (
        <p className="form-message" role="status">
          <Tr>
            Self-service compute is reviewed before activation. Ask support to enable it for your
            organization.
          </Tr>
        </p>
      ) : (
        <form className="create-grid" onSubmit={create}>
          <div>
            <section className="create-section">
              <h2>
                <Tr>Name</Tr>
              </h2>
              <p>
                <Tr>3–40 lowercase letters, digits or hyphens</Tr>
              </p>
              <div className="field">
                <label htmlFor="name">
                  <Tr>Instance name</Tr>
                </label>
                <input
                  id="name"
                  name="name"
                  required
                  pattern="[a-z0-9][a-z0-9-]{1,38}[a-z0-9]"
                  placeholder="inference-01"
                />
              </div>
              {enabledAccounts.length > 1 && (
                <div className="field">
                  <label htmlFor="organization">
                    <Tr>Organization</Tr>
                  </label>
                  <select
                    id="organization"
                    value={account?.organization_id}
                    onChange={(event) => setOrganizationId(event.target.value)}
                  >
                    {enabledAccounts.map((item) => (
                      <option value={item.organization_id} key={item.organization_id}>
                        {item.organization}
                      </option>
                    ))}
                  </select>
                </div>
              )}
            </section>
            <fieldset className="create-section">
              <legend>
                <h2>
                  <Tr>Machine configuration</Tr>
                </h2>
              </legend>
              <p>
                <Tr>Published GPU servers with their region and provider.</Tr>
              </p>
              {offers.data?.length === 0 && (
                <p>
                  <Tr>No GPU offers are published yet.</Tr>
                </p>
              )}
              <div className="choice-list">
                {offers.data?.map((item) => (
                  <label className="choice" key={item.id}>
                    <input
                      type="radio"
                      name="offer"
                      value={item.id}
                      checked={item.id === offer?.id}
                      onChange={() => setOfferId(item.id)}
                    />
                    <span>
                      <strong>
                        {item.gpu_count}× {item.gpu_model}
                      </strong>
                      <small>
                        {item.vram_gb} GB VRAM · {item.cpu_cores} vCPU · {item.ram_gb} GB RAM ·{" "}
                        {item.storage_gb} GB · {item.region} · {item.provider}
                      </small>
                    </span>
                    <span>
                      <strong>{euro(item.hourly_price_eur)}</strong>
                      <small>
                        {item.automatic ? tr("Starts automatically") : tr("Provisioned by our team")}
                      </small>
                    </span>
                  </label>
                ))}
              </div>
            </fieldset>
            <fieldset className="create-section">
              <legend>
                <h2>
                  <Tr>Software</Tr>
                </h2>
              </legend>
              <p>
                <Tr>Installed on the server once it is running.</Tr>
              </p>
              <div className="choice-list">
                {RUNTIMES.map(([value, label, description]) => (
                  <label className="choice" key={value}>
                    <input
                      type="radio"
                      name="runtime"
                      value={value}
                      checked={value === runtime}
                      onChange={() => setRuntime(value)}
                    />
                    <span>
                      <strong>{tr(label)}</strong>
                      <small>{tr(description)}</small>
                    </span>
                    <span />
                  </label>
                ))}
              </div>
              {runtime !== "none" && (
                <div className="field" style={{ marginTop: 16 }}>
                  <label htmlFor="model_id">
                    {runtime === "managed" ? (
                      <Tr>Model we should operate (required, e.g. Qwen/Qwen3-8B)</Tr>
                    ) : (
                      <Tr>Model (optional, e.g. Qwen/Qwen3-8B or llama3.1:8b)</Tr>
                    )}
                  </label>
                  <input id="model_id" name="model_id" maxLength={220} required={runtime === "managed"} />
                </div>
              )}
            </fieldset>
            <fieldset className="create-section">
              <legend>
                <h2>
                  <Tr>Access</Tr>
                </h2>
              </legend>
              <p>
                <Tr>
                  SSH keys installed on the server. You connect with the command shown once it is running.
                </Tr>
              </p>
              {keys.data && accountKeys.length === 0 ? (
                <p className="form-message form-error">
                  <Tr>Add an SSH key first.</Tr>{" "}
                  <Link href="/dashboard/compute/ssh-keys">
                    <Tr>Manage SSH keys ↗</Tr>
                  </Link>
                </p>
              ) : (
                <div className="choice-list">
                  {accountKeys.map((item) => (
                    <label className="choice" key={item.id}>
                      <input
                        type="checkbox"
                        checked={chosenKeys.includes(item.id)}
                        onChange={(event) =>
                          setKeyIds(
                            event.target.checked
                              ? [...chosenKeys, item.id]
                              : chosenKeys.filter((id) => id !== item.id),
                          )
                        }
                      />
                      <span>
                        <strong>{item.name}</strong>
                        <small>
                          {item.key_type} · {item.fingerprint}
                        </small>
                      </span>
                      <span />
                    </label>
                  ))}
                </div>
              )}
            </fieldset>
          </div>
          <aside className="summary" aria-label={tr("Cost estimate")}>
            <h2>
              <Tr>Cost estimate</Tr>
            </h2>
            <dl>
              <div>
                <dt>
                  <Tr>Per hour</Tr>
                </dt>
                <dd>{offer ? euro(hourly) : "—"}</dd>
              </div>
              <div>
                <dt>
                  <Tr>Per day (24 h)</Tr>
                </dt>
                <dd>{offer ? euro(hourly * 24) : "—"}</dd>
              </div>
              <div className="summary-total">
                <dt>
                  <Tr>Per month (730 h)</Tr>
                </dt>
                <dd>{offer ? euro(hourly * HOURS_PER_MONTH) : "—"}</dd>
              </div>
              <div>
                <dt>
                  <Tr>Your credit</Tr>
                </dt>
                <dd>{account ? euro(balance) : "—"}</dd>
              </div>
              <div>
                <dt>
                  <Tr>Credit lasts about</Tr>
                </dt>
                <dd>{offer && hourly > 0 ? `${Math.floor(balance / hourly)} ${tr("hours")}` : "—"}</dd>
              </div>
            </dl>
            <p>
              <Tr>
                Billed per second while running; nothing is charged while the server is being prepared. The
                server stops automatically when credit runs out.
              </Tr>
            </p>
            {offer && balance < required && (
              <p className="form-message form-error">
                {tr("At least {amount} credit is required to start this GPU.", { amount: euro(required) })}{" "}
                <Link href="/dashboard/credits">
                  <Tr>Add credit ↗</Tr>
                </Link>
              </p>
            )}
            <Button
              disabled={busy || !offer || balance < required || chosenKeys.length === 0}
              style={{ width: "100%" }}
            >
              {busy ? tr("Ordering…") : tr("Create instance ↗")}
            </Button>
          </aside>
        </form>
      )}
    </>
  );
}
