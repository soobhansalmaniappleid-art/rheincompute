"use client";
import { useHydrated } from "@/lib/use-hydrated";
import Link from "next/link";
import { FormEvent, useState } from "react";
import { post } from "@/lib/api";
import { useLanguage, t } from "@/lib/i18n";

export default function Page() {
  const hydrated = useHydrated();
  const { language } = useLanguage();
  const [email, setEmail] = useState("");
  const [step, setStep] = useState<"request" | "confirm" | "done">("request");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setBusy(true);
    const data = Object.fromEntries(new FormData(event.currentTarget)) as Record<string, string>;
    try {
      if (step === "request") {
        await post("/auth/password-reset/request", { email: data.email });
        setEmail(data.email);
        setStep("confirm");
      } else {
        await post("/auth/password-reset/confirm", {
          email,
          code: data.code,
          new_password: data.new_password,
        });
        setStep("done");
      }
    } catch (cause) {
      setError(
        cause instanceof Error ? cause.message : t(language, "Request failed", "Anfrage fehlgeschlagen"),
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="wrap form-shell" style={{ maxWidth: 530 }}>
      <span className="section-kicker">ACCOUNT / PASSWORD</span>
      <h1>{t(language, "Reset your password.", "Passwort zurücksetzen.")}</h1>
      {step === "done" ? (
        <div className="form-card">
          <p className="form-message" role="status">
            {t(
              language,
              "Your password was changed and every existing session was signed out.",
              "Ihr Passwort wurde geändert und alle bestehenden Sitzungen wurden abgemeldet.",
            )}
          </p>
          <Link href="/login" className="button button-primary">
            {t(language, "Sign in", "Anmelden")} ↗
          </Link>
        </div>
      ) : (
        <form onSubmit={submit} className="form-card" method="post">
          <p>
            {step === "request"
              ? t(
                  language,
                  "Enter your account email. If an account exists, we send a six-digit code that is valid for 15 minutes.",
                  "Geben Sie die E-Mail Ihres Kontos ein. Falls ein Konto existiert, senden wir einen sechsstelligen Code, der 15 Minuten gültig ist.",
                )
              : t(
                  language,
                  `Enter the code sent to ${email} and choose a new password.`,
                  `Geben Sie den an ${email} gesendeten Code ein und wählen Sie ein neues Passwort.`,
                )}
          </p>
          {error && (
            <div className="form-message form-error" role="alert">
              {error}
            </div>
          )}
          {step === "request" ? (
            <div className="field">
              <label htmlFor="email">{t(language, "Business email", "Geschäftliche E-Mail")}</label>
              <input id="email" name="email" type="email" autoComplete="email" required />
            </div>
          ) : (
            <>
              <div className="field">
                <label htmlFor="code">{t(language, "Six-digit code", "Sechsstelliger Code")}</label>
                <input
                  id="code"
                  name="code"
                  inputMode="numeric"
                  autoComplete="one-time-code"
                  pattern="[0-9]{6}"
                  maxLength={6}
                  required
                />
              </div>
              <div className="field">
                <label htmlFor="new_password">{t(language, "New password", "Neues Passwort")}</label>
                <input
                  id="new_password"
                  name="new_password"
                  type="password"
                  minLength={12}
                  autoComplete="new-password"
                  required
                />
              </div>
            </>
          )}
          <button className="button button-primary" disabled={busy || !hydrated}>
            {step === "request"
              ? t(language, "Send code", "Code senden")
              : t(language, "Set new password", "Neues Passwort festlegen")}{" "}
            ↗
          </button>
          <div className="form-links">
            <Link href="/login">{t(language, "Back to sign in", "Zurück zur Anmeldung")}</Link>
          </div>
        </form>
      )}
    </div>
  );
}
