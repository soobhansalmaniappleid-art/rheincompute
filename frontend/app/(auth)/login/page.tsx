"use client";
import { AuthForm } from "@/components/auth-form";
import { useLanguage, t } from "@/lib/i18n";
export default function Page() {
  const { language } = useLanguage();
  return (
    <div className="wrap form-shell" style={{ maxWidth: 530 }}>
      <span className="section-kicker">ACCOUNT / ACCESS</span>
      <h1>{t(language, "Welcome back.", "Willkommen zurück.")}</h1>
      <p>
        {t(
          language,
          "Sign in to access your RheinCompute portal.",
          "Melden Sie sich für Ihr RheinCompute-Portal an.",
        )}
      </p>
      <AuthForm mode="login" />
    </div>
  );
}
