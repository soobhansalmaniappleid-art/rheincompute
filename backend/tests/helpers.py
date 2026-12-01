from decimal import Decimal
from uuid import uuid4
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.models import Deployment, GpuNode, Membership, Organization, Provider, User, now
from app.infrastructure import keys


def post(client, path, payload):
    return client.post("/api/v1" + path, json=payload, headers={"x-rhein-request": "web"})


def seed_node(database, client):
    company = "Gateway " + uuid4().hex[:8]
    registered = post(client, "/auth/register", {
        "full_name": "Gateway Customer", "email": f"{uuid4().hex}@example.org",
        "password": "local-gateway-password-123", "company_name": company, "country": "DE"})
    assert registered.status_code == 201, registered.text
    with Session(bind=database, join_transaction_mode="create_savepoint") as db:
        organization = db.scalar(select(Organization).where(Organization.name == company))
        owner = db.scalar(select(User).join(Membership).where(Membership.organization_id == organization.id))
        owner.email_verified_at = now()
        organization.billing_street, organization.billing_postal_code, organization.billing_city = (
            "Musterstraße 1", "10115", "Berlin")
        provider = Provider(name="Provider " + uuid4().hex, region="DE")
        db.add(provider)
        db.flush()
        node = GpuNode(organization_id=organization.id, provider_id=provider.id, name="Dedicated GPU",
                       region="DE", gpu_model="NVIDIA GPU", gpu_count=1, status="running",
                       api_domain="gpu.example.org", key_rpm_limit=60, key_tpm_limit=10000,
                       key_max_budget_usd=Decimal("25"))
        db.add(node)
        db.flush()
        deployment = Deployment(organization_id=organization.id, node_id=node.id, model_id="Qwen/Qwen3-8B",
                                served_name="customer-model", status="running")
        db.add(deployment)
        db.commit()
        return organization.id, node.id, deployment.id


def fake_gateway(monkeypatch):
    calls = []
    def request(node, method, path, payload=None, **kwargs):
        calls.append((path, payload))
        if path == "/key/generate":
            return {"key": "sk-test-" + uuid4().hex}
        assert path == "/key/delete"
        assert list(payload) == ["keys"] and len(payload["keys"]) == 1
        return {"deleted_keys": payload["keys"]}
    monkeypatch.setattr(keys, "gateway_request", request)
    return calls


def patch(client, path, data):
    return client.patch("/api/v1" + path, json=data, headers={"x-rhein-request": "web"})


def reviewed_secrets(node):
    return {"MODEL_ID": "Qwen/Qwen3-8B", "GPU_NODE_DOMAIN": "gpu.example.org", "WIREGUARD_IP": "10.0.0.8",
            **{name: "repository/image@sha256:" + "a" * 64 for name in ("VLLM_IMAGE","LITELLM_IMAGE","DCGM_IMAGE","NODE_EXPORTER_IMAGE")},
            **{name: "sk-controlled-test-value" for name in ("LITELLM_MASTER_KEY","LITELLM_SALT_KEY","VLLM_INTERNAL_KEY","GRAFANA_ADMIN_PASSWORD")}}


def register_node(admin, organization_id, supplier_id):
    response = post(admin, "/admin/nodes", {"organization_id":str(organization_id), "provider_id":supplier_id,
        "name":"Customer GPU", "region":"DE", "gpu_model":"NVIDIA GPU", "gpu_count":2,
        "vram_gb":80, "cpu_cores":32, "ram_gb":128, "storage_gb":1000, "hourly_cost_eur":"2.125",
        "private_address":"10.0.0.8", "api_domain":"gpu.example.org", "ssh_user":"operator"})
    assert response.status_code == 201, response.text
    return response.json()
