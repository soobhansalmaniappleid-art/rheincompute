from datetime import timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.core.models import Deployment, GatewayKey, GpuNode, Invoice, Organization, Provider, UsageRecord, now
from app.infrastructure import keys
from app.infrastructure.gateway import hash_key
from app.main import app
from worker import telemetry


from tests.helpers import post, seed_node, fake_gateway


def test_key_secret_once_rotation_at_cap_and_tenant_permissions(database, monkeypatch):
    calls = fake_gateway(monkeypatch)
    with TestClient(app, base_url="https://testserver") as owner, TestClient(app, base_url="https://testserver") as other:
        organization_id, _, deployment_id = seed_node(database, owner)
        seed_node(database, other)
        created = post(owner, "/customer/api-keys", {"deployment_id": str(deployment_id), "label": "Production"})
        assert created.status_code == 201, created.text
        first = created.json()
        listed = owner.get("/api/v1/customer/api-keys")
        assert first["secret"] not in listed.text and "key_hash" not in listed.text
        assert listed.json()[0]["created_at"] and listed.json()[0]["last_used_at"] is None
        for index in range(4):
            assert post(owner, "/customer/api-keys", {"deployment_id": str(deployment_id), "label": f"App {index}"}).status_code == 201
        assert post(owner, "/customer/api-keys", {"deployment_id": str(deployment_id), "label": "Over limit"}).status_code == 409
        count_before = len(calls)
        assert post(other, f"/customer/api-keys/{first['id']}/rotate", {"confirm": True}).status_code == 404
        assert other.delete(f"/api/v1/customer/api-keys/{first['id']}", headers={"x-rhein-request": "web", "content-type": "application/json"}).status_code == 404
        assert other.get("/api/v1/customer/api-keys").json() == []
        assert len(calls) == count_before
        assert post(owner, f"/customer/api-keys/{first['id']}/rotate", {"confirm": False}).status_code == 422
        rotated = post(owner, f"/customer/api-keys/{first['id']}/rotate", {"confirm": True})
        assert rotated.status_code == 201, rotated.text
        assert rotated.json()["replaces_key_id"] == first["id"]
        assert rotated.json()["secret"] != first["secret"]
        assert rotated.json()["rotation_pending"] is False
        assert calls[-1] == ("/key/delete", {"keys": [hash_key(first["secret"])]})
        assert post(owner, f"/customer/api-keys/{first['id']}/rotate", {"confirm": True}).status_code == 409
        with Session(bind=database, join_transaction_mode="create_savepoint") as db:
            assert db.scalar(select(func.count(GatewayKey.id)).where(
                GatewayKey.organization_id == organization_id, GatewayKey.revoked_at.is_(None))) == 5


def test_rotation_failure_cleans_replacement_without_claiming_success(database, monkeypatch):
    fake_gateway(monkeypatch)
    with TestClient(app, base_url="https://testserver") as owner:
        _, _, deployment_id = seed_node(database, owner)
        original = post(owner, "/customer/api-keys", {"deployment_id": str(deployment_id), "label": "App"}).json()
        def fail_old_revoke(node, method, path, payload=None, **kwargs):
            if path == "/key/generate":
                return {"key": "sk-new-replacement-secret"}
            if payload == {"keys": [hash_key(original["secret"])]}:
                raise HTTPException(502, "Simulated gateway outage")
            return {"deleted_keys": payload["keys"]}
        monkeypatch.setattr(keys, "gateway_request", fail_old_revoke)
        failed = post(owner, f"/customer/api-keys/{original['id']}/rotate", {"confirm": True})
        assert failed.status_code == 502 and "sk-new-replacement-secret" not in failed.text
        listing = owner.get("/api/v1/customer/api-keys").json()
        replacement = next(row for row in listing if row["replaces_key_id"] == original["id"])
        assert replacement["revoked_at"] and not replacement["rotation_pending"]
        assert next(row for row in listing if row["id"] == original["id"])["revoked_at"] is None


def test_revocation_requires_explicit_gateway_acknowledgement(database, monkeypatch):
    fake_gateway(monkeypatch)
    with TestClient(app, base_url="https://testserver") as owner:
        _, _, deployment_id = seed_node(database, owner)
        original = post(owner, "/customer/api-keys", {"deployment_id": str(deployment_id), "label": "App"}).json()
        monkeypatch.setattr(keys, "gateway_request", lambda *args, **kwargs: {"deleted_keys": []})
        result = owner.delete(f"/api/v1/customer/api-keys/{original['id']}",
                              headers={"x-rhein-request": "web", "content-type": "application/json"})
        assert result.status_code == 502
        assert owner.get("/api/v1/customer/api-keys").json()[0]["revoked_at"] is None


def test_incomplete_rotation_is_visible_and_can_be_revoked(database, monkeypatch):
    fake_gateway(monkeypatch)
    with TestClient(app, base_url="https://testserver") as owner:
        _, _, deployment_id = seed_node(database, owner)
        original = post(owner, "/customer/api-keys", {"deployment_id": str(deployment_id), "label": "App"}).json()
        def unavailable(node, method, path, payload=None, **kwargs):
            if path == "/key/generate":
                return {"key": "sk-pending-replacement-secret"}
            raise HTTPException(502, "Simulated gateway outage")
        monkeypatch.setattr(keys, "gateway_request", unavailable)
        assert post(owner, f"/customer/api-keys/{original['id']}/rotate", {"confirm": True}).status_code == 502
        listing = owner.get("/api/v1/customer/api-keys").json()
        pending = next(row for row in listing if row["rotation_pending"])
        assert post(owner, f"/customer/api-keys/{original['id']}/rotate", {"confirm": True}).status_code == 409
        fake_gateway(monkeypatch)
        revoked = owner.delete(f"/api/v1/customer/api-keys/{pending['id']}",
                               headers={"x-rhein-request": "web", "content-type": "application/json"})
        assert revoked.status_code == 200 and revoked.json()["revoked_at"]


def test_usage_sync_records_observations_deduplicates_and_isolates_tenants(database, monkeypatch):
    fake_gateway(monkeypatch)
    with TestClient(app, base_url="https://testserver") as owner, TestClient(app, base_url="https://testserver") as other:
        organization_id, node_id, deployment_id = seed_node(database, owner)
        seed_node(database, other)
        created = post(owner, "/customer/api-keys", {"deployment_id": str(deployment_id), "label": "App"}).json()
        assert owner.get("/api/v1/customer/usage").json()["requests"] is None
        at = now() - timedelta(seconds=10)
        rows = [
            {"request_id": "request-success", "user": str(organization_id), "api_key": created["secret"],
             "startTime": at.isoformat(), "endTime": (at + timedelta(milliseconds=250)).isoformat(),
             "prompt_tokens": 10, "completion_tokens": 5, "spend": "0.002", "status": "success"},
            {"request_id": "request-failure", "user": str(organization_id), "api_key": hash_key(created["secret"]),
             "startTime": at.isoformat(), "status": "failure"},
            {"request_id": "wrong-tenant", "user": str(uuid4()), "startTime": at.isoformat(), "prompt_tokens": 500},
        ]
        monkeypatch.setattr(telemetry, "SessionLocal", sessionmaker(
            bind=database, join_transaction_mode="create_savepoint", expire_on_commit=False))
        monkeypatch.setattr(telemetry, "gateway_request", lambda *args, **kwargs: {"data": rows})
        telemetry.sync_usage(node_id)
        telemetry.sync_usage(node_id)
        usage = owner.get("/api/v1/customer/usage").json()
        assert usage["requests"] == 2 and usage["prompt_tokens"] == 10
        assert Decimal(usage["average_latency_ms"]) == 250
        assert usage["error_count"] == 1 and usage["status_sample_count"] == 2
        assert usage["latency_sample_count"] == 1 and usage["gpu_hours"] is None
        assert usage["synced_nodes"] == 1 and not usage["stale"]
        assert other.get("/api/v1/customer/usage").json()["requests"] is None
        assert other.get("/api/v1/customer/usage").json()["recent"] == []
        listed = owner.get("/api/v1/customer/api-keys")
        assert listed.json()[0]["last_used_at"] is not None
        assert created["secret"] not in listed.text
        with Session(bind=database, join_transaction_mode="create_savepoint") as db:
            records = list(db.scalars(select(UsageRecord).where(UsageRecord.node_id == node_id)))
            assert len(records) == 2 and all(row.api_key_hash == hash_key(created["secret"]) for row in records)


def test_empty_successful_sync_is_zero_but_malformed_sync_is_unavailable(database, monkeypatch):
    with TestClient(app, base_url="https://testserver") as owner:
        _, node_id, _ = seed_node(database, owner)
        monkeypatch.setattr(telemetry, "SessionLocal", sessionmaker(
            bind=database, join_transaction_mode="create_savepoint", expire_on_commit=False))
        monkeypatch.setattr(telemetry, "gateway_request", lambda *args, **kwargs: {"unexpected": []})
        with pytest.raises(ValueError):
            telemetry.sync_usage(node_id)
        assert owner.get("/api/v1/customer/usage").json()["available"] is False
        monkeypatch.setattr(telemetry, "gateway_request", lambda *args, **kwargs: {"data": []})
        telemetry.sync_usage(node_id)
        result = owner.get("/api/v1/customer/usage").json()
        assert result["available"] is True and result["requests"] == 0
        assert result["error_count"] is None and result["average_latency_ms"] is None


def test_support_and_issued_invoice_history_stay_with_their_organization(database):
    with TestClient(app, base_url="https://testserver") as owner, TestClient(app, base_url="https://testserver") as other:
        organization_id, _, _ = seed_node(database, owner)
        seed_node(database, other)
        ticket = post(owner, "/customer/support", {
            "organization_id": str(organization_id), "subject": "Private endpoint question",
            "message": "Please review our private deployment configuration"})
        assert ticket.status_code == 201, ticket.text
        assert len(owner.get("/api/v1/customer/support").json()) == 1
        assert other.get("/api/v1/customer/support").json() == []
        assert post(other, "/customer/support", {
            "organization_id": str(organization_id), "subject": "Unauthorized support request",
            "message": "This request must not reach another customer"}).status_code == 404
        with Session(bind=database, join_transaction_mode="create_savepoint") as db:
            db.add(Invoice(organization_id=organization_id, period="2026-11",
                           provider_cost_eur=Decimal("200"), managed_service_eur=Decimal("500"),
                           status="issued"))
            db.commit()
        assert len(owner.get("/api/v1/customer/billing").json()) == 1
        assert other.get("/api/v1/customer/billing").json() == []


def test_gpu_hours_count_only_recorded_serving_intervals(database):
    from app.core.models import DeploymentTransition
    from app.monitoring.usage import gpu_hours
    with TestClient(app, base_url="https://testserver") as owner:
        organization_id, _, deployment_id = seed_node(database, owner)
        with Session(bind=database, join_transaction_mode="create_savepoint") as db:
            assert gpu_hours(db, [organization_id], now() - timedelta(days=1), now()) is None
            deployment = db.get(Deployment, deployment_id)
            deployment.gpu_device_count = 2
            start = now() - timedelta(hours=10)
            for offset, state in [(0, "deploying"), (1, "running"), (4, "degraded"), (5, "stopped"), (8, "running")]:
                db.add(DeploymentTransition(organization_id=organization_id, deployment_id=deployment_id,
                                            state=state, detail=state, created_at=start + timedelta(hours=offset)))
            db.flush()
            # running 1h-4h, degraded 4h-5h, running again from 8h; window 2h-9h, two devices.
            hours = gpu_hours(db, [organization_id], start + timedelta(hours=2), start + timedelta(hours=9))
            assert Decimal(hours) == Decimal("8.00")
            assert gpu_hours(db, [uuid4()], start, now()) is None
            db.rollback()
