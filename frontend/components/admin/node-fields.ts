import type { RecordField } from "@/components/admin/record-form";
import type { GpuOffer, Organization, Provider } from "@/lib/types";

export function nodeFields(
  customers: Organization[],
  providers: Provider[],
  offers: GpuOffer[],
): RecordField[] {
  return [
    {
      name: "organization_id",
      label: "Customer",
      required: true,
      options: customers.map((x) => ({ value: x.id, label: x.name })),
    },
    {
      name: "provider_id",
      label: "Provider (optional for customer hardware)",
      options: providers.map((x) => ({ value: x.id, label: x.name })),
    },
    {
      name: "ownership_type",
      label: "Ownership",
      required: true,
      options: [
        { value: "external_provider", label: "External provider" },
        { value: "rheincompute_managed", label: "RheinCompute managed" },
        { value: "customer_owned", label: "Customer owned" },
        { value: "customer_provided", label: "Customer provided" },
      ],
    },
    { name: "provider_server_id", label: "Provider server ID" },
    { name: "availability_zone", label: "Availability zone" },
    {
      name: "offer_id",
      label: "Recorded offer",
      options: offers.map((x) => ({ value: x.id, label: x.name })),
    },
    { name: "name", label: "Node name", required: true },
    { name: "region", label: "Region", required: true },
    { name: "gpu_model", label: "GPU model", required: true },
    { name: "gpu_count", label: "GPU count", type: "number", required: true },
    { name: "vram_gb", label: "VRAM (GB)", type: "number" },
    { name: "cpu_cores", label: "CPU cores", type: "number" },
    { name: "ram_gb", label: "RAM (GB)", type: "number" },
    { name: "storage_gb", label: "Storage (GB)", type: "number" },
    { name: "hourly_cost_eur", label: "Provider hourly estimate (EUR)", type: "number" },
    { name: "provider_monthly_eur", label: "Provider monthly estimate (EUR)", type: "number" },
    { name: "private_address", label: "Private WireGuard IPv4" },
    { name: "api_domain", label: "Customer API domain" },
    { name: "ssh_user", label: "Private SSH user" },
    { name: "key_rpm_limit", label: "Future key RPM limit", type: "number" },
    { name: "key_tpm_limit", label: "Future key TPM limit", type: "number" },
    { name: "key_max_budget_usd", label: "Future key budget (USD)", type: "number" },
  ];
}
