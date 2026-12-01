"use client";

import { useHydrated } from "@/lib/use-hydrated";
import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { useResource } from "@/components/portal-ui";
import type { ServicePackage } from "@/lib/types";
import { post } from "@/lib/api";
import { useLanguage, t } from "@/lib/i18n";

const quoteSchema = (language: "en" | "de") => {
  const required = t(language, "Enter at least two characters.", "Bitte mindestens zwei Zeichen eingeben.");
  const text = (max: number) => z.string().trim().min(2, required).max(max);
  return z
    .object({
      workload_type: z.enum(["inference", "fine_tuning", "training", "image_generation", "batch"]),
      deployment_target: z.enum(["provider_cloud", "customer_cloud", "on_premise", "hybrid"]),
      requested_runtime: z.enum(["vllm", "ollama", "openwebui", "comfyui", "custom"]),
      existing_infrastructure: z.string().trim().max(5000),
      service_package_id: z.uuid().nullable(),
      company_name: text(180),
      business_email: z.email(
        t(language, "Enter a valid email address.", "Bitte eine gültige E-Mail-Adresse eingeben."),
      ),
      country: z
        .string()
        .trim()
        .regex(
          /^[A-Z]{2}$/,
          t(
            language,
            "Use a two-letter uppercase country code.",
            "Bitte einen zweibuchstabigen Ländercode in Großbuchstaben eingeben.",
          ),
        ),
      model_name: text(180),
      gpu_requirements: text(2000),
      concurrent_users: z.number().int().min(1).max(1000000).nullable(),
      context_length: z.number().int().min(128).max(10000000).nullable(),
      monthly_usage: text(180),
      residency: text(180),
      requirements: z.string().trim().max(5000),
    })
    .superRefine((value, context) => {
      if (value.deployment_target !== "provider_cloud" && value.existing_infrastructure.length < 10)
        context.addIssue({
          code: "custom",
          path: ["existing_infrastructure"],
          message: t(
            language,
            "Describe your existing infrastructure (at least 10 characters).",
            "Beschreiben Sie Ihre Infrastruktur (mindestens 10 Zeichen).",
          ),
        });
    });
};

type QuoteValues = z.infer<ReturnType<typeof quoteSchema>>;
const optionalNumber = (value: unknown) => (value === "" || value == null ? null : Number(value));

export function QuoteForm() {
  const hydrated = useHydrated();
  const { language } = useLanguage();
  const [error, setError] = useState("");
  const [success, setSuccess] = useState(false);
  const packages = useResource<ServicePackage[]>("/public/service-packages");
  const {
    register,
    handleSubmit,
    reset,
    setValue,
    formState: { errors, isSubmitting },
  } = useForm<QuoteValues>({
    resolver: zodResolver(quoteSchema(language)),
    defaultValues: {
      workload_type: "inference",
      deployment_target: "provider_cloud",
      requested_runtime: "vllm",
      existing_infrastructure: "",
      service_package_id: null,
      company_name: "",
      business_email: "",
      country: "",
      model_name: "",
      gpu_requirements: "",
      concurrent_users: null,
      context_length: null,
      monthly_usage: "",
      residency: "",
      requirements: "",
    },
  });

  useEffect(() => {
    const id = new URLSearchParams(window.location.search).get("package");
    if (id && packages.data?.some((item) => item.id === id)) setValue("service_package_id", id);
  }, [packages.data, setValue]);

  async function submit(values: QuoteValues) {
    setError("");
    setSuccess(false);
    try {
      await post("/public/leads", values);
      reset();
      setSuccess(true);
    } catch (cause) {
      setError(
        cause instanceof Error
          ? cause.message
          : t(language, "Request failed.", "Die Anfrage ist fehlgeschlagen."),
      );
    }
  }

  const fieldError = (name: keyof QuoteValues) =>
    errors[name]?.message && (
      <small role="alert" className="field-error">
        {errors[name]?.message}
      </small>
    );
  return (
    <form className="form-card" onSubmit={handleSubmit(submit)} noValidate method="post">
      {success && (
        <div className="form-message" role="status">
          {t(
            language,
            "Your request was received. We will review it and contact you by email.",
            "Ihre Anfrage ist eingegangen. Wir prüfen sie und melden uns per E-Mail.",
          )}
        </div>
      )}
      {error && (
        <div className="form-message form-error" role="alert">
          {error}
        </div>
      )}
      <p>
        {t(
          language,
          "Inference uses the vLLM deployment workflow. Other workloads, runtimes and existing-site operations require an engineering assessment before a proposal. Do not include passwords or private keys.",
          "Inferenz nutzt den vLLM-Bereitstellungsablauf. Andere Workloads, Laufzeiten und bestehende Standorte benötigen vor einem Angebot eine technische Prüfung. Keine Passwörter oder privaten Schlüssel eintragen.",
        )}
      </p>
      {packages.error && (
        <p className="form-message form-error" role="alert">
          {packages.error}
        </p>
      )}
      <div className="form-grid">
        <div className="field full">
          <label htmlFor="service_package_id">{t(language, "Service package", "Servicepaket")}</label>
          <select
            id="service_package_id"
            {...register("service_package_id", { setValueAs: (value) => value || null })}
          >
            <option value="">{t(language, "Custom proposal", "Individuelles Angebot")}</option>
            {packages.data?.map((item) => (
              <option key={item.id} value={item.id}>
                {language === "de" ? item.name_de : item.name}
              </option>
            ))}
          </select>
          {fieldError("service_package_id")}
        </div>
        <div className="field">
          <label htmlFor="workload_type">{t(language, "Workload", "Workload")}</label>
          <select id="workload_type" {...register("workload_type")}>
            <option value="inference">Inference / API</option>
            <option value="fine_tuning">Fine-tuning — assessment</option>
            <option value="training">Training — assessment</option>
            <option value="image_generation">Image generation — assessment</option>
            <option value="batch">Batch jobs — assessment</option>
          </select>
        </div>
        <div className="field">
          <label htmlFor="deployment_target">
            {t(language, "Infrastructure location", "Infrastrukturstandort")}
          </label>
          <select id="deployment_target" {...register("deployment_target")}>
            <option value="provider_cloud">
              {t(language, "Source a GPU provider", "GPU-Anbieter auswählen")}
            </option>
            <option value="customer_cloud">
              {t(language, "My existing cloud GPU", "Meine bestehende Cloud-GPU")}
            </option>
            <option value="on_premise">On-premise</option>
            <option value="hybrid">Hybrid</option>
          </select>
        </div>
        <div className="field">
          <label htmlFor="requested_runtime">
            {t(language, "Preferred runtime / interface", "Gewünschte Laufzeit / Oberfläche")}
          </label>
          <select id="requested_runtime" {...register("requested_runtime")}>
            <option value="vllm">vLLM + LiteLLM</option>
            <option value="ollama">Ollama — assessment</option>
            <option value="openwebui">Open WebUI — assessment</option>
            <option value="comfyui">ComfyUI — assessment</option>
            <option value="custom">Custom — assessment</option>
          </select>
        </div>
        <div className="field full">
          <label htmlFor="existing_infrastructure">
            {t(
              language,
              "Existing hardware, provider and private connectivity",
              "Bestehende Hardware, Anbieter und private Verbindung",
            )}
          </label>
          <textarea id="existing_infrastructure" {...register("existing_infrastructure")} />
          {fieldError("existing_infrastructure")}
        </div>
        <div className="field">
          <label htmlFor="company_name">{t(language, "Company name", "Firmenname")}</label>
          <input
            id="company_name"
            autoComplete="organization"
            aria-invalid={!!errors.company_name}
            {...register("company_name")}
          />
          {fieldError("company_name")}
        </div>
        <div className="field">
          <label htmlFor="business_email">{t(language, "Business email", "Geschäftliche E-Mail")}</label>
          <input
            id="business_email"
            type="email"
            autoComplete="email"
            aria-invalid={!!errors.business_email}
            {...register("business_email")}
          />
          {fieldError("business_email")}
        </div>
        <div className="field">
          <label htmlFor="country">
            {t(language, "Country code (ISO 3166-1)", "Ländercode (ISO 3166-1)")}
          </label>
          <input
            id="country"
            placeholder="DE"
            maxLength={2}
            autoComplete="country"
            aria-invalid={!!errors.country}
            {...register("country")}
          />
          {fieldError("country")}
        </div>
        <div className="field">
          <label htmlFor="model_name">{t(language, "AI model", "KI-Modell")}</label>
          <input
            id="model_name"
            placeholder="e.g. Qwen, Llama, or undecided"
            aria-invalid={!!errors.model_name}
            {...register("model_name")}
          />
          {fieldError("model_name")}
        </div>
        <div className="field full">
          <label htmlFor="gpu_requirements">{t(language, "GPU requirements", "GPU-Anforderungen")}</label>
          <input
            id="gpu_requirements"
            placeholder="GPU type, VRAM, or tell us if you need guidance"
            aria-invalid={!!errors.gpu_requirements}
            {...register("gpu_requirements")}
          />
          {fieldError("gpu_requirements")}
        </div>
        <div className="field">
          <label htmlFor="concurrent_users">
            {t(language, "Expected concurrent users", "Erwartete gleichzeitige Nutzer")}
          </label>
          <input
            id="concurrent_users"
            type="number"
            min={1}
            aria-invalid={!!errors.concurrent_users}
            {...register("concurrent_users", { setValueAs: optionalNumber })}
          />
          {fieldError("concurrent_users")}
        </div>
        <div className="field">
          <label htmlFor="context_length">
            {t(language, "Required context length (tokens)", "Benötigte Kontextlänge (Token)")}
          </label>
          <input
            id="context_length"
            type="number"
            min={128}
            max={10000000}
            placeholder="8192"
            aria-invalid={!!errors.context_length}
            {...register("context_length", { setValueAs: optionalNumber })}
          />
          {fieldError("context_length")}
        </div>
        <div className="field">
          <label htmlFor="monthly_usage">
            {t(language, "Estimated monthly usage", "Geschätzte monatliche Nutzung")}
          </label>
          <input
            id="monthly_usage"
            placeholder="Requests, tokens, or workload description"
            aria-invalid={!!errors.monthly_usage}
            {...register("monthly_usage")}
          />
          {fieldError("monthly_usage")}
        </div>
        <div className="field full">
          <label htmlFor="residency">
            {t(language, "Data residency requirements", "Anforderungen an Datenstandort")}
          </label>
          <input
            id="residency"
            placeholder="e.g. processing and storage in the EU"
            aria-invalid={!!errors.residency}
            {...register("residency")}
          />
          {fieldError("residency")}
        </div>
        <div className="field full">
          <label htmlFor="requirements">
            {t(language, "Additional requirements", "Weitere Anforderungen")}
          </label>
          <textarea id="requirements" aria-invalid={!!errors.requirements} {...register("requirements")} />
          {fieldError("requirements")}
        </div>
      </div>
      <button className="button button-primary" disabled={isSubmitting || !hydrated}>
        {isSubmitting
          ? t(language, "Sending...", "Wird gesendet...")
          : t(language, "Send request", "Anfrage senden")}{" "}
        ↗
      </button>
    </form>
  );
}
