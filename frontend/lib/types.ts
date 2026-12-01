export type Organization = {
  id: string;
  name: string;
  country: string | null;
  status: "active" | "suspending" | "suspended";
  suspension_reason: string | null;
  compute_enabled?: boolean;
  max_active_keys?: number;
  billing_street?: string | null;
  billing_postal_code?: string | null;
  billing_city?: string | null;
  vat_id?: string | null;
};
export type ServicePackage = {
  id: string;
  name: string;
  name_de: string;
  summary: string;
  summary_de: string;
  scope: string;
  scope_de: string;
  setup_fee_eur: string | null;
  monthly_fee_eur: string | null;
  status: "draft" | "published" | "archived";
  updated_at: string;
};
export type CustomerDetail = Organization & {
  members: { id: string; email: string; role: string }[];
  nodes: Node[];
  deployments: Deployment[];
  invoices: Invoice[];
};
export type Node = {
  id: string;
  organization_id: string;
  provider_id: string | null;
  offer_id: string | null;
  name: string;
  region: string;
  gpu_model: string;
  gpu_count: number;
  vram_gb: number | null;
  cpu_cores: number | null;
  ram_gb: number | null;
  storage_gb: number | null;
  status: string;
  api_base_url: string | null;
  provider_monthly_eur: string | null;
  hourly_cost_eur: string | null;
  private_address?: string | null;
  api_domain?: string | null;
  ssh_user?: string | null;
  key_rpm_limit?: number | null;
  key_tpm_limit?: number | null;
  key_max_budget_usd?: string | null;
  last_seen_at?: string | null;
  last_usage_sync_at?: string | null;
  ownership_type?: string;
  provider_server_id?: string | null;
  availability_zone?: string | null;
  currency?: string;
  lifecycle_status?: string;
  stored_lifecycle_status?: string;
  last_agent_seen_at?: string | null;
  last_health_check_at?: string | null;
};
export type Deployment = {
  id: string;
  organization_id: string;
  node_id: string;
  model_id: string;
  served_name: string;
  status: string;
  created_at: string;
  updated_at: string;
  model_spec_id: string | null;
  max_model_len: number;
  tensor_parallel_size: number;
  gpu_device_count: number;
  gpu_memory_utilization: string;
  model_revision: string | null;
};
export type Lead = {
  id: string;
  organization_id: string | null;
  company_name: string;
  business_email: string;
  country: string;
  model_name: string;
  gpu_requirements: string;
  concurrent_users: number | null;
  context_length: number | null;
  monthly_usage: string;
  residency: string;
  requirements: string;
  status: string;
  created_at: string;
  workload_type: string;
  deployment_target: string;
  requested_runtime: string;
  existing_infrastructure: string;
  service_package_id: string | null;
  package_snapshot: Partial<ServicePackage>;
};
export type LeadActivity = {
  id: string;
  lead_id: string;
  kind: "note" | "email" | "phone" | "meeting";
  body: string;
  actor_email: string;
  created_at: string;
};
export type Provider = {
  id: string;
  name: string;
  region: string;
  notes: string;
  enabled: boolean;
  regions: string[];
};
export type ModelSpec = {
  id: string;
  name: string;
  repository_id: string;
  revision: string | null;
  license_reference: string;
  max_context_length: number;
  enabled: boolean;
};
export type GpuOffer = {
  id: string;
  provider_id: string;
  name: string;
  region: string;
  gpu_model: string;
  gpu_count: number;
  vram_gb: number;
  cpu_cores: number;
  ram_gb: number;
  storage_gb: number;
  hourly_cost_eur: string;
  source_reference: string;
  recorded_at: string;
  provider_sku: string | null;
  self_service: boolean;
  show_breakdown: boolean;
  customer_hourly_eur: string | null;
};
export type Invoice = {
  id: string;
  organization_id: string;
  contract_id: string | null;
  period: string;
  provider_cost_eur: string;
  managed_service_eur: string;
  storage_eur: string;
  network_eur: string;
  setup_eur: string;
  additional_eur: string;
  additional_description: string;
  total_eur: string;
  status: string;
  provider_lines: {
    charge_id?: string;
    category: string;
    amount_eur: string;
    external_reference: string | null;
    description: string;
  }[];
  provider_breakdown_eur: Record<"gpu" | "storage" | "network" | "other", string>;
  invoice_number: string | null;
  issued_at: string | null;
  vat_rate: string | null;
  net_eur: string;
  vat_eur: string;
  gross_eur: string;
  recipient: {
    name: string;
    street: string;
    postal_code: string;
    city: string;
    country: string | null;
    vat_id: string | null;
  } | null;
};
export type KeyUsage = {
  organization_id: string;
  key_id: string | null;
  label: string;
  requests: number;
  prompt_tokens: number;
  completion_tokens: number;
  estimated_gateway_spend_usd: string;
  errors: number;
  avg_latency_ms: number | null;
  rpm_limit: number | null;
  tpm_limit: number | null;
  max_budget_usd: string | null;
  revoked: boolean;
};
export type Contract = {
  id: string;
  organization_id: string;
  managed_monthly_eur: string;
  starts_on: string;
  ends_on: string | null;
  support_scope: string;
  status: string;
};
export type Incident = {
  id: string;
  organization_id: string;
  node_id: string | null;
  title: string;
  details: string;
  status: string;
  created_at: string;
};
export type SupportTicket = {
  id: string;
  organization_id: string;
  subject: string;
  message: string;
  status: string;
  created_at: string;
};
export type DeploymentJob = {
  id: string;
  deployment_id: string;
  status: string;
  phase: string;
  error: string | null;
  created_at: string;
  started_at: string | null;
  finished_at: string | null;
  kind: string;
  attempt: number;
  retry_of_id: string | null;
};
export type DeploymentEvent = {
  id: string;
  job_id: string;
  phase: string;
  message: string;
  created_at: string;
};
export type GatewayKey = {
  id: string;
  deployment_id: string;
  label: string;
  rpm_limit: number;
  tpm_limit: number;
  max_budget_usd: string;
  created_at: string;
  revoked_at: string | null;
  last_used_at: string | null;
  replaces_key_id: string | null;
  rotation_pending: boolean;
};
export type Metric = {
  node_id: string;
  gpu_utilization_pct: string | null;
  vram_used_mib: string | null;
  vllm_up: boolean | null;
  dcgm_up: boolean | null;
  recorded_at: string;
  details: Record<string, string | null>;
};
export type Usage = {
  available: boolean;
  requests: number | null;
  prompt_tokens: number | null;
  completion_tokens: number | null;
  estimated_gateway_spend_usd: string | null;
  average_latency_ms: string | null;
  error_count: number | null;
  latency_sample_count: number;
  status_sample_count: number;
  gpu_hours: string | null;
  gpu_hours_since: string;
  last_synced_at: string | null;
  synced_nodes: number;
  total_nodes: number;
  stale: boolean;
  recent: {
    request_id: string;
    model: string | null;
    prompt_tokens: number;
    completion_tokens: number;
    latency_ms: string | null;
    succeeded: boolean | null;
    created_at: string;
  }[];
};
export type ProviderCharge = {
  id: string;
  organization_id: string;
  node_id: string;
  provider_id: string;
  period: string;
  external_reference: string;
  description: string;
  amount_eur: string;
  category: string;
  source: string;
};
export type NodeActionJob = {
  id: string;
  node_id: string;
  action: string;
  status: string;
  error: string | null;
  created_at: string;
  finished_at: string | null;
  started_at: string | null;
  kind: string;
  attempt: number;
  retry_of_id: string | null;
};
export type AdminJob = (DeploymentJob | NodeActionJob) & { resource_type: "deployment" | "node_action" };
export type User = {
  id: string;
  email: string;
  full_name: string;
  is_admin: boolean;
  system_role: "super_admin" | "admin" | "operator" | "customer";
  email_verified?: boolean;
  organizations: Organization[];
};
export type ComputeOffer = {
  id: string;
  name: string;
  provider: string;
  region: string;
  gpu_model: string;
  gpu_count: number;
  vram_gb: number;
  cpu_cores: number;
  ram_gb: number;
  storage_gb: number;
  hourly_price_eur: string;
  automatic: boolean;
};
export type ComputeStatus =
  | "requested"
  | "awaiting_operator"
  | "provisioning"
  | "running"
  | "terminating"
  | "terminated"
  | "cancelled"
  | "failed";
export type ComputeInstance = {
  id: string;
  organization_id: string;
  name: string;
  runtime: "vllm" | "ollama" | "open_webui" | "none" | "managed";
  model_id: string | null;
  gpu: string | null;
  region: string | null;
  status: ComputeStatus;
  status_detail: string;
  hourly_price_eur: string;
  public_address: string | null;
  created_at: string;
  started_at: string | null;
  stopped_at: string | null;
  provider_id?: string;
  offer_id?: string;
  provider_server_id?: string | null;
  ssh_user: string | null;
  ssh_command: string | null;
  ssh_key_count: number;
  authorized_keys?: string;
  managed: boolean;
  node_id: string | null;
};
export type ComputeSnapshot = {
  id: string;
  instance_id: string;
  name: string;
  status: "requested" | "completed" | "failed";
  provider_reference: string | null;
  note: string;
  created_at: string;
  completed_at: string | null;
  instance_name?: string;
};
export type ComputeDetail = ComputeInstance & {
  specs: {
    gpu: string | null;
    vram_gb: number;
    cpu_cores: number;
    ram_gb: number;
    storage_gb: number;
    provider: string;
  };
  charges: {
    total_eur: string;
    entries: { id: string; amount_eur: string; description: string; created_at: string }[];
  };
  events: { id: string; kind: string; message: string; created_at: string }[];
  snapshots: ComputeSnapshot[];
};
export type SshKey = {
  id: string;
  organization_id: string;
  name: string;
  fingerprint: string;
  key_type: string;
  created_at: string;
};
export type CreditEntry = {
  id: string;
  amount_eur: string;
  kind: string;
  description: string;
  created_at: string;
};
export type CreditAccount = {
  organization_id: string;
  organization: string;
  compute_enabled: boolean;
  card_topup: boolean;
  balance_eur: string;
  entries: CreditEntry[];
};

// Hosted AI API (OpenAI-compatible gateway in front of EU inference providers).
export type AiModel = {
  id: string;
  alias: string;
  kind: "chat" | "embedding";
  enabled: boolean;
  streaming: boolean;
  price_input_eur_per_m: string;
  price_output_eur_per_m: string;
  provider?: string;
  country?: string;
  region?: string;
};
export type AiModelAdmin = AiModel & {
  provider_id: string;
  upstream_model: string;
  cost_input_eur_per_m: string;
  cost_output_eur_per_m: string;
  price_source_url: string;
  price_checked_on: string;
};
export type AiProvider = {
  id: string;
  name: string;
  base_url: string;
  country: string;
  region: string;
  dpa_url: string | null;
  privacy_url: string | null;
  enabled: boolean;
  api_key_stored: boolean;
  verified_at: string | null;
  updated_at: string;
};
export type AiOverview = {
  base_url: string;
  organizations: { id: string; name: string; enabled: boolean; available_credit_eur: string }[];
  models: AiModel[];
};
export type AiProject = {
  id: string;
  organization_id: string;
  name: string;
  monthly_budget_eur: string | null;
  rpm_limit: number;
  active_keys: number;
  month_spend_eur: string;
  created_at: string;
  archived_at: string | null;
};
export type AiKey = {
  id: string;
  project_id: string;
  label: string;
  prefix: string;
  created_at: string;
  last_used_at: string | null;
  revoked_at: string | null;
};
export type AiUsageRow = {
  label: string;
  requests: number;
  input_tokens: number;
  output_tokens: number;
  price_eur: string;
  errors: number;
};
export type AiProjectDetail = AiProject & {
  base_url: string;
  keys: AiKey[];
  usage: { period: string; total: AiUsageRow; by_model: AiUsageRow[]; by_key: AiUsageRow[] };
};
export type AiDataProcessing = {
  project: string;
  generated_at: string;
  control_plane: { location: string; country: string };
  providers: {
    name: string;
    country: string;
    region: string;
    dpa_url: string | null;
    privacy_url: string | null;
    used_last_90_days: boolean;
  }[];
  stored: string[];
  not_stored: string[];
  retention_days: number;
};
export type AiAdminUsage = {
  organization_id: string;
  organization: string;
  requests: number;
  input_tokens: number;
  output_tokens: number;
  cost_eur: string;
  price_eur: string;
  margin_eur: string;
  usage_missing: number;
};
