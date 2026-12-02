"use client";

import Link from "next/link";
import { useLanguage, t } from "@/lib/i18n";
import { legalConfigured } from "@/lib/legal";
import { SOURCE_URL, STATIC_SITE } from "@/lib/site";

export function SiteFooter() {
  const { language } = useLanguage();
  return (
    <footer className="footer">
      <div className="wrap footer-grid">
        <div>
          <Link href="/" className="wordmark">
            RHEIN<span>COMPUTE</span>
          </Link>
          <p>
            {t(
              language,
              "Dedicated AI infrastructure for European teams.",
              "Dedizierte KI-Infrastruktur für europäische Teams.",
            )}
          </p>
          <span className="footer-micro">BUILT FOR CONTROL · DESIGNED FOR SCALE</span>
        </div>
        <div>
          <h4>{t(language, "Explore", "Entdecken")}</h4>
          <Link href="/services">Services</Link>
          <Link href="/gpu-infrastructure">GPU Infrastructure</Link>
          <Link href="/solutions">Solutions</Link>
          <Link href="/docs">Documentation</Link>
          <Link href="/models">Models</Link>
          <Link href="/pricing">Pricing</Link>
          <Link href="/open-source">Open source</Link>
        </div>
        <div>
          <h4>{t(language, "Company", "Unternehmen")}</h4>
          <Link href="/security">Security</Link>
          <Link href="/contact">Contact</Link>
          <Link href="/request-quote">Request a quote</Link>
        </div>
        {!STATIC_SITE && (
          <div>
            <h4>{t(language, "Account", "Konto")}</h4>
            <Link href="/login">Sign in</Link>
            <Link href="/register">Create account</Link>
            <Link href="/dashboard">Customer portal</Link>
          </div>
        )}
      </div>
      <div className="wrap footer-bottom">
        <span>© {new Date().getFullYear()} RheinCompute</span>
        {legalConfigured() && (
          <span className="footer-legal">
            <Link href="/impressum">Impressum</Link> ·{" "}
            <Link href="/datenschutz">{t(language, "Privacy", "Datenschutz")}</Link>
          </span>
        )}
        {SOURCE_URL ? (
          <a href={SOURCE_URL} rel="noreferrer" target="_blank">
            {t(language, "Source code (AGPL-3.0)", "Quellcode (AGPL-3.0)")}
          </a>
        ) : (
          <span>Infrastructure built around your workload.</span>
        )}
      </div>
    </footer>
  );
}
