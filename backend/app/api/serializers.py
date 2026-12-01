from app.core.models import Contract, Deployment, DeploymentJob, GatewayKey, GpuNode, GpuOffer, Incident, InfrastructureMetric, Invoice, Lead, NodeActionJob, Organization, Provider, ProviderCharge, SupportTicket, UsageRecord


def organization(value: Organization):
    return {"id": str(value.id), "name": value.name, "country": value.country,
            "status": value.status, "suspension_reason": value.suspension_reason,
            "compute_enabled": value.compute_enabled, "max_active_keys": value.max_active_keys,
            "billing_street": value.billing_street, "billing_postal_code": value.billing_postal_code,
            "billing_city": value.billing_city, "vat_id": value.vat_id}


def lead(value: Lead):
    return {"id": str(value.id), "organization_id": str(value.organization_id) if value.organization_id else None,
            "company_name": value.company_name, "business_email": value.business_email,
            "country": value.country, "model_name": value.model_name, "gpu_requirements": value.gpu_requirements,
            "concurrent_users": value.concurrent_users, "context_length": value.context_length,
            "monthly_usage": value.monthly_usage,
            "residency": value.residency, "requirements": value.requirements, "status": value.status,
            "workload_type": value.workload_type, "deployment_target": value.deployment_target,
            "requested_runtime": value.requested_runtime, "existing_infrastructure": value.existing_infrastructure,
            "service_package_id": str(value.service_package_id) if value.service_package_id else None,
            "package_snapshot": value.package_snapshot,
            "created_at": value.created_at.isoformat()}


def provider(value: Provider):
    return {"id": str(value.id), "name": value.name, "region": value.region, "notes": value.notes,
            "enabled": value.enabled, "regions": value.regions or [value.region]}


def gpu_offer(value: GpuOffer):
    return {"id": str(value.id), "provider_id": str(value.provider_id), "name": value.name,
            "region": value.region, "gpu_model": value.gpu_model, "gpu_count": value.gpu_count,
            "vram_gb": value.vram_gb, "cpu_cores": value.cpu_cores, "ram_gb": value.ram_gb,
            "storage_gb": value.storage_gb, "hourly_cost_eur": str(value.hourly_cost_eur),
            "source_reference": value.source_reference, "recorded_at": value.recorded_at.isoformat(),
            "provider_sku": value.provider_sku, "self_service": value.self_service, "show_breakdown": value.show_breakdown,
            "customer_hourly_eur": str(value.customer_hourly_eur) if value.customer_hourly_eur is not None else None}


def node(value: GpuNode):
    from app.infrastructure.lifecycle import state
    return {"id": str(value.id), "organization_id": str(value.organization_id), "provider_id": str(value.provider_id) if value.provider_id else None,
            "ownership_type":value.ownership_type,"availability_zone":value.availability_zone,"currency":value.currency,
            "lifecycle_status":state(value),"stored_lifecycle_status":value.lifecycle_status,
            "last_agent_seen_at":value.last_agent_seen_at.isoformat() if value.last_agent_seen_at else None,
            "last_health_check_at":value.last_seen_at.isoformat() if value.last_seen_at else None,
            "offer_id": str(value.offer_id) if value.offer_id else None,
            "name": value.name, "region": value.region, "gpu_model": value.gpu_model, "gpu_count": value.gpu_count,
            "vram_gb": value.vram_gb, "cpu_cores": value.cpu_cores,
            "ram_gb": value.ram_gb, "storage_gb": value.storage_gb,
            "status": value.status, "api_base_url": value.api_base_url,
            "hourly_cost_eur": str(value.hourly_cost_eur) if value.hourly_cost_eur is not None else None,
            "provider_monthly_eur": str(value.provider_monthly_eur) if value.provider_monthly_eur is not None else None}


def admin_node(value: GpuNode):
    return {**node(value), "private_address": value.private_address, "api_domain": value.api_domain,
            "provider_server_id":value.provider_server_id,
            "ssh_user": value.ssh_user, "key_rpm_limit": value.key_rpm_limit,
            "key_tpm_limit": value.key_tpm_limit,
            "key_max_budget_usd": str(value.key_max_budget_usd) if value.key_max_budget_usd is not None else None,
            "last_seen_at": value.last_seen_at.isoformat() if value.last_seen_at else None,
            "last_usage_sync_at": value.last_usage_sync_at.isoformat() if value.last_usage_sync_at else None}


def deployment(value: Deployment):
    return {"id": str(value.id), "organization_id": str(value.organization_id), "node_id": str(value.node_id),
            "model_id": value.model_id, "served_name": value.served_name, "status": value.status,
            "created_at": value.created_at.isoformat(), "updated_at": value.updated_at.isoformat(),
            "model_spec_id": str(value.model_spec_id) if value.model_spec_id else None,
            "max_model_len": value.max_model_len, "tensor_parallel_size": value.tensor_parallel_size,
            "gpu_device_count": value.gpu_device_count, "gpu_memory_utilization": str(value.gpu_memory_utilization),
            "model_revision": value.model_revision}


def deployment_job(value: DeploymentJob):
    return {"id": str(value.id), "deployment_id": str(value.deployment_id), "status": value.status,
            "phase": value.phase, "error": value.error, "created_at": value.created_at.isoformat(),
            "started_at": value.started_at.isoformat() if value.started_at else None,
            "finished_at": value.finished_at.isoformat() if value.finished_at else None,
            "attempt": value.attempt, "retry_of_id": str(value.retry_of_id) if value.retry_of_id else None,
            "kind": "deploy"}


def node_action_job(value: NodeActionJob):
    return {"id": str(value.id), "node_id": str(value.node_id), "action": value.action,
            "status": value.status, "error": value.error, "created_at": value.created_at.isoformat(),
            "finished_at": value.finished_at.isoformat() if value.finished_at else None,
            "started_at": value.started_at.isoformat() if value.started_at else None, "kind": value.action, "attempt": value.attempt, "retry_of_id": str(value.retry_of_id) if value.retry_of_id else None}


def gateway_key(value: GatewayKey, last_used_at=None):
    return {"id": str(value.id), "deployment_id": str(value.deployment_id), "label": value.label,
            "rpm_limit": value.rpm_limit, "tpm_limit": value.tpm_limit,
            "max_budget_usd": str(value.max_budget_usd), "created_at": value.created_at.isoformat(),
            "revoked_at": value.revoked_at.isoformat() if value.revoked_at else None,
            "last_used_at": last_used_at.isoformat() if last_used_at else None,
            "rotation_pending": value.rotation_pending,
            "replaces_key_id": str(value.replaces_key_id) if value.replaces_key_id else None}


def metric(value: InfrastructureMetric):
    return {"node_id": str(value.node_id), "gpu_utilization_pct": str(value.gpu_utilization_pct) if value.gpu_utilization_pct is not None else None,
            "vram_used_mib": str(value.vram_used_mib) if value.vram_used_mib is not None else None,
            "vllm_up": value.vllm_up, "dcgm_up": value.dcgm_up, "recorded_at": value.recorded_at.isoformat(),
            "details": value.details or {}}


def invoice(value: Invoice):
    from app.billing.service import provider_breakdown
    total = (value.provider_cost_eur + value.managed_service_eur + value.storage_eur +
             value.network_eur + value.setup_eur + value.additional_eur)
    return {"id": str(value.id), "organization_id": str(value.organization_id),
            "contract_id": str(value.contract_id) if value.contract_id else None, "period": value.period,
            "provider_cost_eur": str(value.provider_cost_eur), "managed_service_eur": str(value.managed_service_eur),
            "provider_lines": value.provider_lines or [], "provider_breakdown_eur": provider_breakdown(value.provider_lines),
            "storage_eur": str(value.storage_eur), "network_eur": str(value.network_eur),
            "setup_eur": str(value.setup_eur), "additional_eur": str(value.additional_eur),
            "additional_description": value.additional_description, "total_eur": str(total),
            "status": value.status, **invoice_tax(value)}


def invoice_tax(value: Invoice):
    from app.billing.invoices import totals
    net, vat, gross = totals(value)
    return {"invoice_number": value.invoice_number,
            "issued_at": value.issued_at.isoformat() if value.issued_at else None,
            "vat_rate": str(value.vat_rate) if value.vat_rate is not None else None,
            "net_eur": str(net), "vat_eur": str(vat), "gross_eur": str(gross), "recipient": value.recipient}


def contract(value: Contract):
    return {"id": str(value.id), "organization_id": str(value.organization_id),
            "managed_monthly_eur": str(value.managed_monthly_eur),
            "starts_on": value.starts_on.isoformat(), "ends_on": value.ends_on.isoformat() if value.ends_on else None,
            "support_scope": value.support_scope, "status": value.status}


def provider_charge(value: ProviderCharge):
    return {"id": str(value.id), "organization_id": str(value.organization_id),
            "node_id": str(value.node_id), "provider_id": str(value.provider_id), "period": value.period,
            "external_reference": value.external_reference, "description": value.description,
            "amount_eur": str(value.amount_eur), "category": value.category, "source": value.source}


def incident(value: Incident):
    return {"id": str(value.id), "organization_id": str(value.organization_id), "node_id": str(value.node_id) if value.node_id else None,
            "title": value.title, "details": value.details, "status": value.status,
            "created_at": value.created_at.isoformat()}


def support_ticket(value: SupportTicket):
    return {"id": str(value.id), "organization_id": str(value.organization_id), "subject": value.subject,
            "message": value.message, "status": value.status, "created_at": value.created_at.isoformat()}
