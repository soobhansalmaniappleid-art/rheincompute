"use client";
import { useHydrated } from "@/lib/use-hydrated";
import { FormEvent, useState } from "react";
import { post } from "@/lib/api";
import { useLanguage, t } from "@/lib/i18n";

/** Shown in the customer portal until the account's email address is confirmed. */
export function EmailVerification({ email, onVerified }: { email: string; onVerified: () => void }) {
  const hydrated = useHydrated();
  const { language } = useLanguage();
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function run(action: () => Promise<unknown>, success?: string) {
    setError("");
    setMessage("");
    setBusy(true);
    try {
      await action();
      if (success) setMessage(success);
    } catch (cause) {
      setError(
        cause instanceof Error ? cause.message : t(language, "Request failed", "Anfrage fehlgeschlagen"),
      );
    } finally {
      setBusy(false);
    }
  }

  function verify(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const code = String(new FormData(event.currentTarget).get("code"));
    run(async () => {
      await post("/auth/verify-email", { code });
      onVerified();
    });
  }

  return (
    <form className="form-message verify-banner" onSubmit={verify} method="post">
      <span>
        {t(
          language,
          `Confirm your email address. Enter the six-digit code we sent to ${email}. Ordering GPUs and card top-ups need a confirmed address.`,
          `Bestätigen Sie Ihre E-Mail-Adresse. Geben Sie den sechsstelligen Code ein, den wir an ${email} gesendet haben. GPU-Bestellungen und Kartenaufladungen erfordern eine bestätigte Adresse.`,
        )}
      </span>
      <input
        name="code"
        aria-label={t(language, "Six-digit code", "Sechsstelliger Code")}
        inputMode="numeric"
        autoComplete="one-time-code"
        pattern="[0-9]{6}"
        maxLength={6}
        placeholder="000000"
        required
      />
      <button className="button button-primary" disabled={busy || !hydrated}>
        {t(language, "Confirm", "Bestätigen")}
      </button>
      <button
        type="button"
        className="action-link"
        disabled={busy}
        onClick={() =>
          run(
            () => post("/auth/verify-email/send", {}),
            t(language, "A new code is on its way.", "Ein neuer Code ist unterwegs."),
          )
        }
      >
        {t(language, "Send a new code", "Neuen Code senden")}
      </button>
      {message && <span role="status">{message}</span>}
      {error && (
        <span role="alert" className="field-error">
          {error}
        </span>
      )}
    </form>
  );
}
