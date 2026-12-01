"use client";
import Link from "next/link";
import { useResource } from "@/components/portal-ui";
import { useLanguage, t } from "@/lib/i18n";
import type { ServicePackage } from "@/lib/types";

export function ServiceCatalog() {
  const { language } = useLanguage();
  const { data, error } = useResource<ServicePackage[]>("/public/service-packages");
  return (
    <section className="section wrap">
      <h2>{t(language, "Managed service packages", "Pakete für betreute Infrastruktur")}</h2>
      <p>
        {t(
          language,
          "Published service fees are separate from GPU, storage and network costs. Capacity and support coverage are confirmed in your proposal.",
          "Veröffentlichte Servicegebühren sind von GPU-, Speicher- und Netzwerkkosten getrennt. Kapazität und Supportumfang werden im Angebot bestätigt.",
        )}
      </p>
      {error && (
        <p className="form-message form-error" role="alert">
          {error}
        </p>
      )}
      {!data && !error && <p role="status">{t(language, "Loading packages…", "Pakete werden geladen…")}</p>}
      {data?.length === 0 && (
        <p>
          {t(
            language,
            "Every deployment starts with a workload review. Request a tailored proposal while packages are being prepared.",
            "Jede Bereitstellung beginnt mit einer Anforderungsprüfung. Fordern Sie während der Paketvorbereitung ein individuelles Angebot an.",
          )}
        </p>
      )}
      <div className="content-grid">
        {data?.map((item) => (
          <article className="content-card" key={item.id}>
            <h3>{language === "de" ? item.name_de : item.name}</h3>
            <p>{language === "de" ? item.summary_de : item.summary}</p>
            <p>
              {t(language, "Management / month", "Betreuung / Monat")}:{" "}
              {item.monthly_fee_eur === null
                ? t(language, "Quoted individually", "Individuelles Angebot")
                : `€${item.monthly_fee_eur}`}
            </p>
            <p>
              {t(language, "One-time setup", "Einmalige Einrichtung")}:{" "}
              {item.setup_fee_eur === null
                ? t(language, "Quoted individually", "Individuelles Angebot")
                : `€${item.setup_fee_eur}`}
            </p>
            <p style={{ whiteSpace: "pre-wrap" }}>{language === "de" ? item.scope_de : item.scope}</p>
            <Link className="button button-outline" href={`/request-quote?package=${item.id}`}>
              {t(language, "Request this scope", "Diesen Umfang anfragen")} ↗
            </Link>
          </article>
        ))}
      </div>
    </section>
  );
}
