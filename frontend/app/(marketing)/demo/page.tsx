"use client";
import Link from "next/link";
import { HowItWorks } from "@/components/marketing/how-it-works";
import { ProductDemo } from "@/components/marketing/product-demo";
import { useLanguage, t } from "@/lib/i18n";

export default function DemoPage() {
  const { language } = useLanguage();
  return (
    <>
      <section className="demo-section">
        <div className="wrap">
          <div className="section-heading">
            <div>
              <span className="section-kicker">DEMO</span>
              <h2>
                {t(
                  language,
                  "Click through the portal your team would use.",
                  "Klicken Sie sich durch das Portal, das Ihr Team nutzen würde.",
                )}
              </h2>
            </div>
            <p>
              {t(
                language,
                "All names and numbers below are invented sample data. The real portal shows your own projects.",
                "Alle Namen und Zahlen unten sind erfundene Beispieldaten. Im echten Portal sehen Sie Ihre eigenen Projekte.",
              )}
            </p>
          </div>
          <ProductDemo />
        </div>
      </section>
      <HowItWorks />
      <section className="section wrap cta-section">
        <h2>{t(language, "Want a live walkthrough?", "Lieber eine Live-Vorführung?")}</h2>
        <p>
          {t(
            language,
            "We walk you through the portal in 20 minutes and answer your questions.",
            "Wir führen Sie in 20 Minuten durch das Portal und beantworten Ihre Fragen.",
          )}
        </p>
        <Link href="/request-quote" className="button button-primary">
          {t(language, "Request a demo", "Demo anfragen")} ↗
        </Link>
      </section>
    </>
  );
}
