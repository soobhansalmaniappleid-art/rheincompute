"use client";
import { Tr, useT } from "@/components/tr";
import { useRef, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { PortalHeading, useResource } from "@/components/portal-ui";
import { post } from "@/lib/api";
import { useLanguage, t } from "@/lib/i18n";
import type { Deployment } from "@/lib/types";

type Message = { role: "user" | "assistant"; content: string };

export default function Page() {
  const tr = useT();
  const { language } = useLanguage();
  const deployments = useResource<Deployment[]>("/customer/deployments");
  const [selected, setSelected] = useState("");
  const [messages, setMessages] = useState<Message[]>([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const formRef = useRef<HTMLFormElement>(null);
  const query = useQueryClient();
  async function send(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    const form = event.currentTarget,
      values = new FormData(form);
    const message: Message = { role: "user", content: String(values.get("prompt")) };
    const conversation = [...messages, message];
    if (conversation.length > 23 || conversation.reduce((n, item) => n + item.content.length, 0) > 24000) {
      setError(
        t(
          language,
          "Clear this conversation before continuing.",
          "Löschen Sie die Unterhaltung, bevor Sie fortfahren.",
        ),
      );
      return;
    }
    setBusy(true);
    try {
      const result = await post<{ content: string }>("/customer/playground", {
        deployment_id: selected,
        api_key: String(values.get("api_key")),
        messages: conversation,
        max_tokens: 128,
      });
      setMessages([...conversation, { role: "assistant", content: result.content }]);
      (form.elements.namedItem("prompt") as HTMLTextAreaElement).value = "";
      void query.invalidateQueries({ queryKey: ["resource", "/customer/usage"] });
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : tr("Inference request failed"));
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <PortalHeading
        kicker="CUSTOMER / LIVE INFERENCE"
        title={t(language, "Playground", "Modell testen")}
        description={t(
          language,
          "Use your active virtual key to send a real request. Gateway budgets and limits apply. Conversations stay in this page's memory until cleared or closed.",
          "Senden Sie mit Ihrem aktiven virtuellen Schlüssel eine echte Anfrage. Gateway-Budgets und Limits gelten. Unterhaltungen bleiben bis zum Löschen oder Schließen im Seitenspeicher.",
        )}
      />
      {(error || deployments.error) && (
        <p role="alert" className="form-message form-error">
          {error || deployments.error}
        </p>
      )}
      {deployments.data?.filter((item) => item.status === "running").length === 0 && (
        <p>
          {t(
            language,
            "No running deployment is available yet.",
            "Es ist noch keine laufende Bereitstellung verfügbar.",
          )}
        </p>
      )}
      <form ref={formRef} className="panel portal-form" onSubmit={send}>
        <div className="field">
          <label htmlFor="chat_deployment">{t(language, "Deployment", "Bereitstellung")}</label>
          <select
            id="chat_deployment"
            value={selected}
            required
            disabled={busy}
            onChange={(event) => {
              setSelected(event.target.value);
              setMessages([]);
              formRef.current?.reset();
              setError("");
            }}
          >
            <option value="">
              <Tr>Select…</Tr>
            </option>
            {deployments.data
              ?.filter((item) => item.status === "running")
              .map((item) => (
                <option key={item.id} value={item.id}>
                  {item.model_id} · {item.id.slice(0, 8)}
                </option>
              ))}
          </select>
        </div>
        <div className="field">
          <label htmlFor="chat_key">
            {t(language, "Deployment API key", "API-Schlüssel der Bereitstellung")}
          </label>
          <input
            id="chat_key"
            name="api_key"
            type="password"
            autoComplete="off"
            minLength={12}
            maxLength={512}
            required
            disabled={busy}
          />
        </div>
        <div className="field">
          <label htmlFor="chat_prompt">{t(language, "Message", "Nachricht")}</label>
          <textarea id="chat_prompt" name="prompt" minLength={1} maxLength={12000} required disabled={busy} />
        </div>
        <button className="button button-primary" disabled={busy || !selected}>
          {busy
            ? t(language, "Generating…", "Wird generiert…")
            : t(language, "Send to model", "An Modell senden")}
        </button>
        <button
          type="button"
          className="button button-outline"
          disabled={busy}
          onClick={() => {
            setMessages([]);
            setError("");
            formRef.current?.reset();
          }}
        >
          {t(language, "Clear conversation and key", "Unterhaltung und Schlüssel löschen")}
        </button>
      </form>
      <section className="panel" aria-live="polite">
        {messages.map((message, index) => (
          <article key={index}>
            <strong>{message.role}</strong>
            <p style={{ whiteSpace: "pre-wrap", overflowWrap: "anywhere" }}>{message.content}</p>
          </article>
        ))}
      </section>
    </>
  );
}
