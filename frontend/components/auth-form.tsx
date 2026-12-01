"use client";

import { useHydrated } from "@/lib/use-hydrated";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";
import { post } from "@/lib/api";
import { useLanguage, t } from "@/lib/i18n";
import { useQueryClient } from "@tanstack/react-query";

export function AuthForm({ mode }: { mode: "login" | "register" }) {
  const hydrated = useHydrated();
  const router = useRouter();
  const queryClient = useQueryClient();
  const { language } = useLanguage();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setBusy(true);
    const data = Object.fromEntries(new FormData(event.currentTarget));
    try {
      const result = await post<{ is_admin: boolean }>(`/auth/${mode}`, data);
      queryClient.clear();
      router.replace(result.is_admin ? "/admin" : "/dashboard");
      router.refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Request failed");
    } finally {
      setBusy(false);
    }
  }
  return (
    <form onSubmit={submit} className="form-card" method="post">
      {error && (
        <div className="form-message form-error" role="alert">
          {error}
        </div>
      )}
      {mode === "register" && (
        <>
          <div className="field">
            <label htmlFor="full_name">{t(language, "Full name", "Vollständiger Name")}</label>
            <input id="full_name" name="full_name" autoComplete="name" minLength={2} required />
          </div>
          <div className="field">
            <label htmlFor="company_name">{t(language, "Company name", "Firmenname")}</label>
            <input id="company_name" name="company_name" autoComplete="organization" minLength={2} required />
          </div>
          <div className="field">
            <label htmlFor="country">
              {t(language, "Country code (ISO 3166-1)", "Ländercode (ISO 3166-1)")}
            </label>
            <input
              id="country"
              name="country"
              placeholder="DE"
              minLength={2}
              maxLength={2}
              pattern="[A-Z]{2}"
              required
            />
          </div>
        </>
      )}
      <div className="field">
        <label htmlFor="email">{t(language, "Business email", "Geschäftliche E-Mail")}</label>
        <input id="email" name="email" type="email" autoComplete="email" required />
      </div>
      <div className="field">
        <label htmlFor="password">{t(language, "Password", "Passwort")}</label>
        <input
          id="password"
          name="password"
          type="password"
          minLength={mode === "register" ? 12 : undefined}
          autoComplete={mode === "login" ? "current-password" : "new-password"}
          required
        />
      </div>
      <button className="button button-primary" disabled={busy || !hydrated}>
        {mode === "login"
          ? t(language, "Sign in", "Anmelden")
          : t(language, "Create account", "Konto erstellen")}{" "}
        ↗
      </button>
      <div className="form-links">
        {mode === "login" ? (
          <>
            <span>{t(language, "New to RheinCompute?", "Neu bei RheinCompute?")}</span>
            <Link href="/register">{t(language, "Create an account", "Konto erstellen")}</Link>
            <Link href="/forgot-password">{t(language, "Forgot password?", "Passwort vergessen?")}</Link>
          </>
        ) : (
          <>
            <span>{t(language, "Already have an account?", "Bereits ein Konto?")}</span>
            <Link href="/login">{t(language, "Sign in", "Anmelden")}</Link>
          </>
        )}
      </div>
    </form>
  );
}
