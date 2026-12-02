"use client";

import { QuoteForm } from "@/components/quote-form";
import { StaticContact } from "@/components/static-contact";
import { STATIC_SITE } from "@/lib/site";
import { useLanguage, t } from "@/lib/i18n";

export default function Page() {
  const { language } = useLanguage();
  return (
    <div className="wrap form-shell">
      <span className="section-kicker">REQUEST / INFRASTRUCTURE</span>
      <h1>{t(language, "Tell us what you need.", "Sagen Sie uns, was Sie brauchen.")}</h1>
      <p>
        {t(
          language,
          "Share your workload and requirements. We review each request before proposing GPU capacity and managed services.",
          "Beschreiben Sie Ihre Anwendung und Anforderungen. Wir prüfen jede Anfrage, bevor wir GPU-Kapazität und Services anbieten.",
        )}
      </p>
      {STATIC_SITE ? <StaticContact /> : <QuoteForm />}
    </div>
  );
}
