from uuid import UUID
import httpx
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.models import GatewayKey, Lead, Organization
from app.inference import service
from app.main import app
from tests.helpers import fake_gateway, patch, post, seed_node


PACKAGE = {"name":"Reviewed Operations","name_de":"Geprüfter Betrieb",
    "summary":"Dedicated model deployment and agreed maintenance.",
    "summary_de":"Dedizierte Modellbereitstellung und vereinbarte Wartung.",
    "scope":"One model, reviewed updates and business-hours support. No hardware charge included.",
    "scope_de":"Ein Modell, geprüfte Updates und Support zu Geschäftszeiten. Hardware separat.",
    "monthly_fee_eur":"120.00", "setup_fee_eur":None}


def test_catalog_publication_and_quote_scope_are_authoritative(database, administrator):
    admin,_=administrator
    with TestClient(app,base_url="https://testserver") as visitor:
        assert visitor.get("/api/v1/public/service-packages").json()==[]
        assert post(visitor,"/admin/service-packages",PACKAGE).status_code==401
        created=post(admin,"/admin/service-packages",PACKAGE)
        assert created.status_code==201,created.text
        package_id=created.json()["id"]
        assert visitor.get("/api/v1/public/service-packages").json()==[]
        quote={"company_name":"Existing GPU Customer","business_email":"byogpu@example.org","country":"DE",
            "model_name":"Qwen","gpu_requirements":"Existing GPU review","monthly_usage":"Undecided","residency":"EU",
            "deployment_target":"on_premise","workload_type":"inference","requested_runtime":"openwebui",
            "existing_infrastructure":"Private site GPU; WireGuard readiness requires review.","service_package_id":package_id}
        assert post(visitor,"/public/leads",quote).status_code==409
        published=patch(admin,f"/admin/service-packages/{package_id}",{**PACKAGE,"status":"published","confirm":True})
        assert published.status_code==200
        assert visitor.get("/api/v1/public/service-packages").json()[0]["monthly_fee_eur"]=="120.00"
        accepted=post(visitor,"/public/leads",quote)
        assert accepted.status_code==201,accepted.text
        assert post(visitor,"/public/leads",quote).json()["id"]==accepted.json()["id"]
        changed=post(visitor,"/public/leads",{**quote,"workload_type":"fine_tuning"})
        assert changed.json()["id"]!=accepted.json()["id"]
        assert post(visitor,"/public/leads",{**quote,"existing_infrastructure":""}).status_code==422
        revised=patch(admin,f"/admin/service-packages/{package_id}",{**PACKAGE,"monthly_fee_eur":"150.00","status":"archived","confirm":True})
        assert revised.status_code==200 and visitor.get("/api/v1/public/service-packages").json()==[]
        assert post(visitor,"/public/leads",quote).status_code==409
        with Session(bind=database,join_transaction_mode="create_savepoint") as db:
            lead=db.get(Lead,UUID(accepted.json()["id"]))
            assert lead.package_snapshot["monthly_fee_eur"]=="120.00"
            assert lead.deployment_target=="on_premise" and lead.requested_runtime=="openwebui"
        records=admin.get("/api/v1/admin/leads").json()
        assert all(row["existing_infrastructure"]==quote["existing_infrastructure"] for row in records)


def test_live_playground_uses_customer_key_and_enforces_ownership(database, monkeypatch):
    fake_gateway(monkeypatch)
    calls=[]
    def completion(node,secret,payload):
        calls.append((secret,payload))
        return {"choices":[{"message":{"content":"Controlled model response"}}]}
    monkeypatch.setattr(service,"gateway_completion",completion)
    with TestClient(app,base_url="https://testserver") as owner,TestClient(app,base_url="https://testserver") as outsider:
        organization_id,_,deployment_id=seed_node(database,owner)
        seed_node(database,outsider)
        key=post(owner,"/customer/api-keys",{"deployment_id":str(deployment_id),"label":"Playground"}).json()
        payload={"deployment_id":str(deployment_id),"api_key":key["secret"],"messages":[{"role":"user","content":"Private test prompt"}]}
        assert post(outsider,"/customer/playground",payload).status_code==404
        assert post(owner,"/customer/playground",{**payload,"api_key":"sk-not-the-owned-key"}).status_code==403
        result=post(owner,"/customer/playground",payload)
        assert result.status_code==200,result.text
        assert result.json()=={"content":"Controlled model response","model":"customer-model"}
        assert calls==[(key["secret"],{"model":"customer-model","messages":payload["messages"],"max_tokens":128,"stream":False})]
        assert post(owner,"/customer/playground",{**payload,"max_tokens":513}).status_code==422
        assert post(owner,"/customer/playground",{**payload,"messages":[{"role":"user","content":"x"*12001}]}).status_code==422
        with Session(bind=database,join_transaction_mode="create_savepoint") as db:
            db.get(Organization,organization_id).status="suspended";db.commit()
        assert post(owner,"/customer/playground",payload).status_code==409
        with Session(bind=database,join_transaction_mode="create_savepoint") as db:
            db.get(Organization,organization_id).status="active"
            db.get(GatewayKey,UUID(key["id"])).rotation_pending=True;db.commit()
        assert post(owner,"/customer/playground",payload).status_code==403
        assert len(calls)==1


def test_playground_gateway_failures_do_not_echo_secrets(database,monkeypatch):
    from types import SimpleNamespace
    node=SimpleNamespace(private_address="10.0.0.8")
    for code in (401,429,500):
        transport=httpx.MockTransport(lambda request:httpx.Response(code,json={"secret":"sk-private-fake","prompt":"private"}))
        original=httpx.Client
        monkeypatch.setattr(service.httpx,"Client",lambda **kwargs:original(transport=transport,**kwargs))
        try:
            service.gateway_completion(node,"sk-private-fake",{"messages":[]})
            assert False,"Expected a bounded gateway failure"
        except HTTPException as error:
            assert error.status_code in (409,429,502)
            assert "sk-private-fake" not in str(error.detail) and "prompt" not in str(error.detail)
        monkeypatch.setattr(service.httpx,"Client",original)


def test_gpu_classes_count_only_verified_deployment_jobs(database):
    from app.core.models import Deployment, DeploymentJob, DeploymentTransition, GpuNode, Membership
    from app.infrastructure.gpu_classes import class_of, verified_classes
    assert [class_of(name) for name in ("NVIDIA L4 24GB", "nvidia l40s", "A100-SXM4-80GB", "H200 NVL", "RTX 4090")] == \
        ["l4", "l40s", "a100", "h200", None]
    with TestClient(app, base_url="https://testserver") as client:
        organization_id, node_id, deployment_id = seed_node(database, client)
        with Session(bind=database, join_transaction_mode="create_savepoint") as db:
            db.get(GpuNode, node_id).gpu_model = "NVIDIA L40S"
            # A manually recorded running state is not evidence.
            db.add(DeploymentTransition(organization_id=organization_id, deployment_id=deployment_id,
                                        state="running", detail="manual"))
            db.flush()
            assert "l40s" not in [row["key"] for row in verified_classes(db)]
            user_id = db.scalar(select(Membership.user_id).where(Membership.organization_id == organization_id))
            job = DeploymentJob(deployment_id=deployment_id, requested_by=user_id, status="succeeded")
            db.add(job)
            db.flush()
            db.add(DeploymentTransition(organization_id=organization_id, deployment_id=deployment_id, job_id=job.id,
                                        state="running", detail="Live inference and HTTPS checks passed"))
            db.commit()
        verified = client.get("/api/v1/public/gpu-classes").json()["verified"]
        assert {"key", "verified_since"} == set(verified[0]) and "l40s" in [row["key"] for row in verified]
        assert str(organization_id) not in str(verified) and str(node_id) not in str(verified)
