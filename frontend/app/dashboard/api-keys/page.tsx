"use client";
import { Tr, useT } from "@/components/tr";
import { FormEvent, useState } from "react";
import { DataPanel, PortalHeading, useResource } from "@/components/portal-ui";
import { ConfirmDialog } from "@/components/confirm-dialog";
import { Button } from "@/components/ui/button";
import { toast } from "sonner";
import { api, post } from "@/lib/api";
import { useLanguage, t } from "@/lib/i18n";
import type { Deployment, GatewayKey, Node } from "@/lib/types";
import { usePortalUser } from "@/lib/portal-session";

type IssuedKey = GatewayKey & { secret: string; api_base_url: string };

export default function Page() {
  const tr = useT();
  const { language } = useLanguage();
  const user = usePortalUser();
  const keys = useResource<GatewayKey[]>("/api-keys");
  const deployments = useResource<Deployment[]>("/deployments");
  const nodes = useResource<Node[]>("/infrastructure");
  const [newKey, setNewKey] = useState<IssuedKey | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [copied, setCopied] = useState(false);
  const [pending, setPending] = useState<{ item: GatewayKey; action: "rotate" | "revoke" } | null>(null);

  async function create(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setNewKey(null);
    setBusy(true);
    setCopied(false);
    const form = event.currentTarget;
    try {
      setNewKey(await post<IssuedKey>("/api-keys", Object.fromEntries(new FormData(form))));
      form.reset();
      await keys.reload();
      toast.success(t(language, "API key created", "API-Schlüssel erstellt"));
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : tr("Could not create key"));
    } finally {
      setBusy(false);
    }
  }

  async function change(item: GatewayKey, action: "rotate" | "revoke") {
    setError("");
    setBusy(true);
    setNewKey(null);
    setCopied(false);
    try {
      if (action === "rotate")
        setNewKey(await post<IssuedKey>(`/api-keys/${item.id}/rotate`, { confirm: true }));
      else await api(`/api-keys/${item.id}`, { method: "DELETE" });
      toast.success(
        action === "rotate"
          ? t(language, "API key replaced", "API-Schlüssel ersetzt")
          : t(language, "API key revoked", "API-Schlüssel widerrufen"),
      );
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : tr("Could not update key"));
    } finally {
      await keys.reload();
      setBusy(false);
    }
  }

  async function copy() {
    if (!newKey) return;
    try {
      await navigator.clipboard.writeText(newKey.secret);
      setCopied(true);
    } catch {
      setError(
        t(
          language,
          "Clipboard unavailable. Select and copy the secret manually.",
          "Zwischenablage nicht verfügbar. Markieren und kopieren Sie den Schlüssel manuell.",
        ),
      );
    }
  }

  const active = (deployments.data || []).filter(
    (item) =>
      item.status === "running" &&
      (!user ||
        user.organizations.some((org) => org.id === item.organization_id && org.status === "active")) &&
      nodes.data?.some((node) => node.id === item.node_id && node.status === "running"),
  );
  return (
    <>
      <PortalHeading
        kicker="CUSTOMER / ACCESS"
        title="API access"
        description="Create scoped gateway credentials for a verified, running deployment."
      />
      {(error || keys.error || deployments.error || nodes.error) && (
        <div className="form-message form-error" role="alert">
          {error || keys.error || deployments.error || nodes.error}
        </div>
      )}
      {newKey && (
        <section className="panel" role="status">
          <h2>{t(language, "New key — copy it now", "Neuer Schlüssel — jetzt kopieren")}</h2>
          <p>
            {t(
              language,
              "This secret is shown only once. Store it securely before closing this panel.",
              "Dieser Schlüssel wird nur einmal angezeigt. Speichern Sie ihn sicher, bevor Sie das Fenster schließen.",
            )}
          </p>
          <code className="secret-display">{newKey.secret}</code>
          <p>
            <Tr>API:</Tr> <code>{newKey.api_base_url}</code>
          </p>
          <div className="form-links">
            <button className="button button-outline" onClick={() => void copy()}>
              {copied ? t(language, "Copied", "Kopiert") : t(language, "Copy key", "Schlüssel kopieren")}
            </button>
            <button className="button button-outline" onClick={() => setNewKey(null)}>
              {t(language, "I saved the key", "Schlüssel gespeichert")}
            </button>
          </div>
        </section>
      )}
      <DataPanel
        title="Gateway credentials"
        items={keys.data}
        empty="No gateway keys have been created yet."
        render={(item) => (
          <div className="data-row" key={item.id}>
            <div>
              <strong>{item.label}</strong>
              <small>
                {item.rpm_limit} <Tr>RPM ·</Tr> {item.tpm_limit} <Tr>TPM · $</Tr>
                {item.max_budget_usd} / 30 days
              </small>
              <small>
                {t(language, "Created", "Erstellt")}: {new Date(item.created_at).toLocaleString(language)}
              </small>
              <small>
                {t(language, "Last observed use", "Zuletzt beobachtete Nutzung")}:{" "}
                {item.last_used_at
                  ? new Date(item.last_used_at).toLocaleString(language)
                  : t(language, "Not available yet", "Noch nicht verfügbar")}
              </small>
            </div>
            <span>
              {item.revoked_at
                ? t(language, "Revoked", "Widerrufen")
                : item.rotation_pending
                  ? t(
                      language,
                      "Replacement incomplete — revoke or contact support",
                      "Ersetzung unvollständig — widerrufen oder Support kontaktieren",
                    )
                  : t(language, "Active", "Aktiv")}
            </span>
            {!item.revoked_at && (
              <div>
                {!item.rotation_pending &&
                  (!user ||
                    deployments.data?.some(
                      (dep) =>
                        dep.id === item.deployment_id &&
                        user.organizations.some(
                          (org) => org.id === dep.organization_id && org.status === "active",
                        ),
                    )) && (
                    <button
                      className="action-link"
                      disabled={busy}
                      onClick={() => setPending({ item, action: "rotate" })}
                    >
                      {t(language, "Rotate", "Ersetzen")} ↗
                    </button>
                  )}
                <button
                  className="action-link"
                  disabled={busy}
                  onClick={() => setPending({ item, action: "revoke" })}
                >
                  {t(language, "Revoke", "Widerrufen")} ↗
                </button>
              </div>
            )}
          </div>
        )}
      />
      {active.length > 0 && (
        <form className="panel portal-form" onSubmit={create}>
          <div className="field">
            <label htmlFor="deployment_id">{t(language, "Deployment", "Bereitstellung")}</label>
            <select id="deployment_id" name="deployment_id" required defaultValue="">
              <option value="" disabled>
                {t(language, "Select…", "Auswählen…")}
              </option>
              {active.map((item) => (
                <option value={item.id} key={item.id}>
                  {item.served_name}
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="key_label">{t(language, "Application label", "Anwendungsname")}</label>
            <input id="key_label" name="label" minLength={2} maxLength={120} required />
          </div>
          <Button disabled={busy}>{t(language, "Create API key", "API-Schlüssel erstellen")} ↗</Button>
        </form>
      )}
      {!deployments.loading && !nodes.loading && active.length === 0 && (
        <section className="panel">
          <p className="empty">
            {t(
              language,
              "API key creation becomes available after a GPU deployment has passed live inference verification.",
              "API-Schlüssel können nach erfolgreicher Inferenzprüfung Ihrer GPU-Bereitstellung erstellt werden.",
            )}
          </p>
        </section>
      )}
      <ConfirmDialog
        open={pending !== null}
        onOpenChange={(open) => {
          if (!open) setPending(null);
        }}
        title={
          pending?.action === "rotate"
            ? t(language, "Rotate API key", "API-Schlüssel ersetzen")
            : t(language, "Revoke API key", "API-Schlüssel widerrufen")
        }
        description={
          pending?.action === "rotate"
            ? t(
                language,
                "The old key will stop working immediately after replacement. Update your applications with the new secret. The replacement starts a new 30-day key budget.",
                "Der alte Schlüssel wird nach der Ersetzung sofort ungültig. Aktualisieren Sie Ihre Anwendungen. Der neue Schlüssel beginnt ein neues 30-Tage-Budget.",
              )
            : t(
                language,
                "Applications using this key will stop working.",
                "Anwendungen mit diesem Schlüssel funktionieren dann nicht mehr.",
              )
        }
        onConfirm={() => {
          if (pending) void change(pending.item, pending.action);
        }}
      />
    </>
  );
}
