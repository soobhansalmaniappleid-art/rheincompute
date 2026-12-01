"use client";
import { AuthForm } from "@/components/auth-form";
import { useLanguage, t } from "@/lib/i18n";
export default function Page() {
  const { language } = useLanguage();
  return (
    <div className="wrap form-shell" style={{ maxWidth: 590 }}>
      <span className="section-kicker">ACCOUNT / CREATE</span>
      <h1>{t(language, "Start with your team.", "Starten Sie mit Ihrem Team.")}</h1>
      <p>
        {t(
          language,
          "Create a company account to follow your infrastructure and proposals.",
          "Erstellen Sie ein Firmenkonto, um Infrastruktur und Angebote zu verfolgen.",
        )}
      </p>
      <AuthForm mode="register" />
    </div>
  );
}
