"use client";
import { FormEvent, useState } from "react";
import { toast } from "sonner";
import { ConfirmDialog } from "@/components/confirm-dialog";
import { ResourceTable } from "@/components/console/resource-table";
import { PortalHeading, useResource } from "@/components/portal-ui";
import { Tr, useT } from "@/components/tr";
import { Button } from "@/components/ui/button";
import { api, post } from "@/lib/api";
import { useLanguage } from "@/lib/i18n";
import type { CreditAccount, SshKey } from "@/lib/types";

export default function Page() {
  const tr = useT();
  const { language } = useLanguage();
  const keys = useResource<SshKey[]>("/customer/ssh-keys");
  const accounts = useResource<CreditAccount[]>("/customer/credits");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [removing, setRemoving] = useState<SshKey | null>(null);

  async function add(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setBusy(true);
    const form = event.currentTarget;
    const values = Object.fromEntries(new FormData(form)) as Record<string, string>;
    try {
      await post("/customer/ssh-keys", {
        organization_id: values.organization_id || accounts.data?.[0]?.organization_id,
        name: values.name,
        public_key: values.public_key,
      });
      form.reset();
      await keys.reload();
      toast.success(tr("SSH key added"));
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : tr("Could not add the key"));
    } finally {
      setBusy(false);
    }
  }

  async function remove(item: SshKey) {
    setBusy(true);
    try {
      await api(`/customer/ssh-keys/${item.id}`, { method: "DELETE" });
      await keys.reload();
      toast.success(tr("SSH key removed"));
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : tr("Could not remove the key"));
    } finally {
      setBusy(false);
      setRemoving(null);
    }
  }

  return (
    <>
      <PortalHeading
        kicker="CUSTOMER / COMPUTE / ACCESS"
        title="SSH keys"
        description="Public keys installed on new GPU instances so you can log in. Removing a key does not change servers that are already running."
      />
      {error && (
        <p className="form-message form-error" role="alert">
          {error}
        </p>
      )}
      <ResourceTable
        title="Keys"
        rows={keys.data}
        rowKey={(item) => item.id}
        empty="No SSH keys yet. Add one before creating an instance."
        search={(item) => `${item.name} ${item.fingerprint}`}
        columns={[
          {
            key: "name",
            header: "Name",
            sort: (item) => item.name,
            render: (item) => <strong>{item.name}</strong>,
          },
          { key: "type", header: "Type", render: (item) => item.key_type },
          { key: "fingerprint", header: "Fingerprint", render: (item) => <code>{item.fingerprint}</code> },
          {
            key: "created",
            header: "Created",
            sort: (item) => item.created_at,
            render: (item) => new Date(item.created_at).toLocaleString(language),
          },
          {
            key: "actions",
            header: "",
            align: "end",
            render: (item) => (
              <button
                className="action-link mutation-control"
                disabled={busy}
                onClick={() => setRemoving(item)}
              >
                <Tr>Remove</Tr>
              </button>
            ),
          },
        ]}
      />
      <form className="create-section" style={{ marginTop: 20 }} onSubmit={add}>
        <h2>
          <Tr>Add a public key</Tr>
        </h2>
        <p>
          <Tr>
            Paste the contents of your .pub file, for example ~/.ssh/id_ed25519.pub. Never paste a private
            key.
          </Tr>
        </p>
        {accounts.data && accounts.data.length > 1 && (
          <div className="field">
            <label htmlFor="organization_id">
              <Tr>Organization</Tr>
            </label>
            <select id="organization_id" name="organization_id">
              {accounts.data.map((item) => (
                <option value={item.organization_id} key={item.organization_id}>
                  {item.organization}
                </option>
              ))}
            </select>
          </div>
        )}
        <div className="field">
          <label htmlFor="name">
            <Tr>Key name</Tr>
          </label>
          <input id="name" name="name" required pattern="[A-Za-z0-9._-]{1,80}" placeholder="laptop" />
        </div>
        <div className="field">
          <label htmlFor="public_key">
            <Tr>Public key</Tr>
          </label>
          <textarea id="public_key" name="public_key" required placeholder="ssh-ed25519 AAAA… you@laptop" />
        </div>
        <Button disabled={busy}>{tr("Add key ↗")}</Button>
      </form>
      <ConfirmDialog
        open={removing !== null}
        onOpenChange={(open) => !open && setRemoving(null)}
        title="Remove SSH key?"
        description="New instances can no longer use this key. Servers that are already running keep their installed keys."
        onConfirm={() => removing && remove(removing)}
      />
    </>
  );
}
