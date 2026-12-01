import json
from datetime import timedelta
from decimal import Decimal
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
from cryptography.fernet import Fernet
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.auth.security import password_hash
from app.core.models import AuditLog, Deployment, DeploymentJob, GatewayKey, GpuNode, OperationAttempt, Organization, ProviderCredential, User, now
from app.deployments import queue
from app.infrastructure import keys, preparation
from app.main import app
from app.providers.vault import decrypt
from tests.helpers import fake_gateway, post, seed_node, patch, register_node, reviewed_secrets
from worker import actions, deploy, telemetry








def test_suspension_revokes_keys_and_reactivation_does_not_restore_them(database, administrator, monkeypatch):
    admin, _ = administrator
    calls = fake_gateway(monkeypatch)
    with TestClient(app, base_url="https://testserver") as customer:
        organization_id, _, deployment_id = seed_node(database, customer)
        key = post(customer, "/customer/api-keys", {"deployment_id": str(deployment_id), "label": "Production"}).json()
        assert post(admin, f"/admin/customers/{organization_id}/suspend", {"confirm": False, "reason": "Contract paused"}).status_code == 422
        suspended = post(admin, f"/admin/customers/{organization_id}/suspend", {"confirm": True, "reason": "Contract paused"})
        assert suspended.status_code == 200, suspended.text
        assert suspended.json()["status"] == "suspended"
        assert calls[-1][0] == "/key/delete"
        assert post(customer, "/customer/api-keys", {"deployment_id": str(deployment_id), "label": "Blocked"}).status_code == 409
        assert customer.get("/api/v1/customer/api-keys").json()[0]["revoked_at"]
        assert any(row["status"] == "suspended" for row in customer.get("/api/v1/auth/me").json()["organizations"])
        assert post(admin, f"/admin/customers/{organization_id}/resume", {"confirm": True}).status_code == 200
        listing = customer.get("/api/v1/customer/api-keys").json()
        assert listing[0]["id"] == key["id"] and listing[0]["revoked_at"]
    with Session(bind=database, join_transaction_mode="create_savepoint") as db:
        assert db.scalar(select(AuditLog.id).where(AuditLog.action == "customer.suspend"))


def test_suspension_failure_is_durable_and_retryable(database, administrator, monkeypatch):
    admin, _ = administrator
    fake_gateway(monkeypatch)
    with TestClient(app, base_url="https://testserver") as customer:
        organization_id, _, deployment_id = seed_node(database, customer)
        assert post(customer, "/customer/api-keys", {"deployment_id": str(deployment_id), "label": "App"}).status_code == 201
        def fail(*args, **kwargs):
            raise HTTPException(502, "Controlled gateway outage")
        monkeypatch.setattr(keys, "gateway_request", fail)
        failed = post(admin, f"/admin/customers/{organization_id}/suspend", {"confirm": True, "reason": "Review required"})
        assert failed.status_code == 502
        assert admin.get(f"/api/v1/admin/customers/{organization_id}").json()["status"] == "suspending"
        assert post(customer, "/customer/api-keys", {"deployment_id": str(deployment_id), "label": "Blocked"}).status_code == 409
        assert post(admin, f"/admin/customers/{organization_id}/resume", {"confirm": True}).status_code == 409
        fake_gateway(monkeypatch)
        assert post(admin, f"/admin/customers/{organization_id}/suspend", {"confirm": True, "reason": "Review required"}).json()["status"] == "suspended"


def test_provider_edit_disable_and_credential_privacy(database, administrator, monkeypatch):
    admin, _ = administrator
    monkeypatch.setenv("PROVIDER_CREDENTIAL_KEY", Fernet.generate_key().decode())
    provider = post(admin, "/admin/providers", {"name": "Actual Supplier", "region": "DE"}).json()
    provider_id = provider["id"]
    updated = patch(admin, f"/admin/providers/{provider_id}", {
        "name": "Reviewed Supplier", "region": "DE", "regions": ["DE","NL"], "notes": "Operator reviewed",
        "enabled": False, "confirm": True})
    assert updated.status_code == 200 and updated.json()["regions"] == ["DE","NL"]
    secret = "controlled-private-provider-token"
    credential = post(admin, f"/admin/providers/{provider_id}/credentials", {"name": "billing_token", "secret": secret})
    assert credential.status_code == 201 and secret not in credential.text
    listing = admin.get(f"/api/v1/admin/providers/{provider_id}/credentials")
    assert secret not in listing.text and "encrypted_value" not in listing.text
    invalid = post(admin, f"/admin/providers/{provider_id}/credentials", {"name": "bad", "secret": "private"})
    assert invalid.status_code == 422 and '"input"' not in invalid.text and '"private"' not in invalid.text
    with Session(bind=database, join_transaction_mode="create_savepoint") as db:
        stored = db.scalar(select(ProviderCredential).where(ProviderCredential.provider_id == UUID(provider_id)))
        assert stored.encrypted_value != secret.encode() and decrypt(stored.encrypted_value) == secret
    with TestClient(app, base_url="https://testserver") as customer:
        organization_id, _, _ = seed_node(database, customer)
        rejected = post(admin, "/admin/nodes", {"organization_id":str(organization_id), "provider_id":provider_id,
            "name":"New GPU", "region":"DE", "gpu_model":"NVIDIA GPU", "gpu_count":1})
        assert rejected.status_code == 409
        assert patch(customer, f"/admin/providers/{provider_id}", {"name":"Unauthorized","region":"DE","enabled":True,"confirm":True}).status_code == 403




def test_node_edit_and_ownership_history_guard(database, administrator):
    admin, _ = administrator
    with TestClient(app, base_url="https://testserver") as owner, TestClient(app, base_url="https://testserver") as other:
        organization_id, _, _ = seed_node(database, owner)
        other_id, _, _ = seed_node(database, other)
        provider = post(admin, "/admin/providers", {"name":"Transfer Supplier","region":"DE"}).json()
        node = register_node(admin, organization_id, provider["id"])
        payload = {**node, "confirm":True, "name":"Reviewed GPU", "organization_id":str(other_id)}
        moved = patch(admin, f"/admin/nodes/{node['id']}", payload)
        assert moved.status_code == 200, moved.text
        assert owner.get(f"/api/v1/customer/infrastructure/{node['id']}").status_code == 404
        assert other.get(f"/api/v1/customer/infrastructure/{node['id']}").status_code == 200
        assert patch(admin, f"/admin/nodes/{node['id']}", {**payload,"ssh_user":"operator -oProxyCommand=bad"}).status_code == 422
        plan = post(admin, "/admin/deployments", {"organization_id":str(other_id),"node_id":node["id"],
            "model_id":"Qwen/Qwen3-8B","served_name":"customer-model"})
        assert plan.status_code == 201, plan.text
        forbidden = patch(admin, f"/admin/nodes/{node['id']}", {**payload,"organization_id":str(organization_id)})
        assert forbidden.status_code == 409


def test_quote_to_deployment_then_stop_and_restart(database, administrator, monkeypatch, tmp_path):
    admin, _ = administrator
    email = f"buyer-{uuid4().hex}@example.org"
    with Session(bind=database, join_transaction_mode="create_savepoint") as db:
        db.add(User(email=email, full_name="Buyer", password_hash=password_hash.hash("local-buyer-password-123")))
        db.commit()
    with TestClient(app, base_url="https://testserver") as buyer:
        lead = post(buyer, "/public/leads", {"company_name":"GPU Buyer GmbH","business_email":email,"country":"DE",
            "model_name":"Qwen/Qwen3-8B","gpu_requirements":"Dedicated GPU","monthly_usage":"1M tokens","residency":"EU"})
        assert lead.status_code == 201
        converted = post(admin, f"/admin/leads/{lead.json()['id']}/convert", {})
        assert converted.status_code == 201 and converted.json()["owner_account_linked"]
        organization_id = converted.json()["organization"]["id"]
        provider = post(admin,"/admin/providers",{"name":"Reviewed Capacity Supplier","region":"DE"}).json()
        node = register_node(admin, organization_id, provider["id"])
        model = post(admin,"/admin/models",{"name":"Reviewed Qwen","repository_id":"Qwen/Qwen3-8B","revision":"reviewed-commit",
            "license_reference":"Controlled test model review","max_context_length":8192})
        assert model.status_code == 201
        parameters = {"organization_id":organization_id,"node_id":node["id"],"model_id":"Qwen/Qwen3-8B",
            "served_name":"customer-model","model_spec_id":model.json()["id"],"model_revision":"reviewed-commit",
            "max_model_len":4096,"tensor_parallel_size":2,"gpu_device_count":2,"gpu_memory_utilization":"0.85"}
        invalid = post(admin,"/admin/deployments",{**parameters,"gpu_device_count":1})
        assert invalid.status_code == 422
        plan = post(admin,"/admin/deployments",parameters)
        assert plan.status_code == 201, plan.text
        deployment_id = plan.json()["id"]
        monkeypatch.setattr(queue,"node_secrets",reviewed_secrets)
        request_id = str(uuid4())
        started = post(admin,f"/admin/deployments/{deployment_id}/deploy",{"confirm":True,"request_id":request_id})
        assert started.status_code == 202, started.text
        assert post(admin,f"/admin/deployments/{deployment_id}/deploy",{"confirm":True,"request_id":request_id}).json()["id"] == started.json()["id"]
        assert post(admin,f"/admin/customers/{organization_id}/suspend",{"confirm":True,"reason":"Cannot interrupt active job"}).status_code == 409
        factory = sessionmaker(bind=database,join_transaction_mode="create_savepoint",expire_on_commit=False)
        monkeypatch.setattr(deploy,"SessionLocal",factory)
        monkeypatch.setattr(actions,"SessionLocal",factory)
        for worker in (deploy,actions):
            for name in ("PLAYBOOK","SSH_KEY","KNOWN_HOSTS"):
                path = tmp_path / (worker.__name__.replace(".","-") + name)
                path.write_text("controlled test fixture")
                monkeypatch.setattr(worker,name,path)
        monkeypatch.setattr(deploy,"node_secrets",reviewed_secrets)
        commands=[]
        def execute(command, **kwargs):
            commands.append(command)
            event={"task":"Controlled reviewed deployment task","status":"ok","created_at":now().isoformat()}
            __import__("pathlib").Path(kwargs["env"]["RHEINCOMPUTE_JOB_EVENTS_FILE"]).write_text(json.dumps(event)+"\n")
            if "--extra-vars" in command:
                content=json.loads(__import__("pathlib").Path(command[-1][1:]).read_text())
                assert content["deployment_env_overrides"]["MAX_MODEL_LEN"] == "4096"
                assert content["deployment_env_overrides"]["GPU_DEVICE_COUNT"] == "2"
            return SimpleNamespace(returncode=0)
        monkeypatch.setattr(deploy.subprocess,"run",execute)
        monkeypatch.setattr(deploy,"gateway_request",lambda node,method,path,payload=None: {"data":[{"id":"customer-model"}]} if method=="GET" else {"choices":[{"message":{"content":"ready"}}]})
        monkeypatch.setattr(deploy.httpx,"get",lambda *args,**kwargs: SimpleNamespace(status_code=401))
        job_id=deploy.claim_job()
        assert str(job_id)==started.json()["id"]
        deploy.run_job(job_id)
        assert commands and "ansible-playbook" == commands[0][0]
        assert admin.get("/api/v1/admin/jobs").json()[0]["status"]=="succeeded"
        logs=admin.get(f"/api/v1/admin/jobs/{job_id}/events")
        assert "Controlled reviewed deployment task" in logs.text
        assert "sk-controlled-test-value" not in logs.text
        assert post(buyer,"/auth/login",{"email":email,"password":"local-buyer-password-123"}).status_code==200
        customer_view=buyer.get(f"/api/v1/customer/deployments/{deployment_id}")
        assert customer_view.status_code==200 and customer_view.json()["status"]=="running"
        assert buyer.get("/api/v1/customer/infrastructure").json()[0]["api_base_url"]=="https://gpu.example.org/v1"
        history=admin.get(f"/api/v1/admin/deployments/{deployment_id}/transitions").json()
        assert {"preparing","deploying","health_check","running"} <= {row["state"] for row in history}
        stopped=post(admin,f"/admin/deployments/{deployment_id}/stop",{"confirm":True})
        assert stopped.status_code==202, stopped.text
        assert post(admin,f"/admin/deployments/{deployment_id}/restart",{"confirm":True}).status_code==409
        action_id=actions.claim_action(); actions.run_action(action_id)
        assert buyer.get(f"/api/v1/customer/deployments/{deployment_id}").json()["status"]=="stopped"
        monkeypatch.setattr(actions,"verify_inference",lambda node: True)
        restarted=post(admin,f"/admin/deployments/{deployment_id}/restart",{"confirm":True})
        assert restarted.status_code==202, restarted.text
        action_id=actions.claim_action(); actions.run_action(action_id)
        assert buyer.get(f"/api/v1/customer/deployments/{deployment_id}").json()["status"]=="running"
        overview=admin.get("/api/v1/admin/overview").json()
        assert overview["active_nodes"]==1 and overview["active_deployments"]==1


def test_rate_limit_and_sort_validation(database, administrator):
    admin, actor_id = administrator
    with Session(bind=database, join_transaction_mode="create_savepoint") as db:
        db.add_all([OperationAttempt(actor_id=actor_id,scope="admin.mutation") for _ in range(30)])
        db.commit()
    assert post(admin,"/admin/providers",{"name":"Rate Limited Provider","region":"DE"}).status_code==429
    assert admin.get("/api/v1/admin/customers?sort_by=password_hash").status_code==422
    assert admin.get("/api/v1/admin/customers?offset=-1").status_code==422
    assert admin.get("/api/v1/admin/customers?limit=5000").status_code==422


def test_model_catalog_distinguishes_reviewed_revisions(administrator):
    admin,_=administrator
    model={"name":"Reviewed Qwen","repository_id":"Qwen/Qwen3-8B",
           "license_reference":"Controlled operator review","max_context_length":8192}
    first=post(admin,"/admin/models",model)
    assert first.status_code==201
    assert post(admin,"/admin/models",model).status_code==409
    next_revision=post(admin,"/admin/models",{**model,"revision":"reviewed-r2"})
    assert next_revision.status_code==201
    assert next_revision.json()["id"] != first.json()["id"]
    assert len(admin.get("/api/v1/admin/models?q=reviewed&sort_by=name").json())==2


def test_unexpected_errors_are_safe_and_correlated(administrator, monkeypatch, caplog):
    from app.api import admin_identity
    admin,_=administrator
    def fail(*args,**kwargs):
        raise RuntimeError("sk-controlled-secret-internal-error")
    monkeypatch.setattr(admin_identity,"rows",fail)
    response=admin.get("/api/v1/admin/customers")
    assert response.status_code==500
    assert response.json()["request_id"]==response.headers["x-request-id"]
    assert "sk-controlled-secret" not in response.text and "sk-controlled-secret" not in caplog.text


def test_health_probe_does_not_confuse_a_model_listing_with_inference(database, monkeypatch):
    with TestClient(app,base_url="https://testserver") as owner:
        _,node_id,deployment_id=seed_node(database,owner)
        with Session(bind=database,join_transaction_mode="create_savepoint") as db:
            node=db.get(GpuNode,node_id)
            node.private_address="10.0.0.8";node.last_seen_at=now()-timedelta(minutes=5)
            db.commit()
        monkeypatch.setattr(telemetry,"SessionLocal",sessionmaker(bind=database,join_transaction_mode="create_savepoint",expire_on_commit=False))
        monkeypatch.setattr(telemetry,"gateway_request",lambda node,method,path,payload=None: {"data":[{"id":"customer-model"}]} if method=="GET" else {})
        telemetry.refresh_node(node_id)
        with Session(bind=database,join_transaction_mode="create_savepoint") as db:
            assert db.get(GpuNode,node_id).status=="offline"
            assert db.get(Deployment,deployment_id).status=="degraded"
