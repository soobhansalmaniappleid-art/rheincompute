from datetime import timedelta

import httpx
from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.compute import credits, instances
from app.core.models import ComputeInstance, CreditEntry, GpuOffer, Provider, User, now
from app.main import app
from tests.helpers import patch, post, seed_node


def offer(database, cost="1.00"):
    with Session(bind=database, join_transaction_mode="create_savepoint") as db:
        provider = Provider(name="Scaleway test " + now().isoformat(), region="FR")
        db.add(provider)
        db.flush()
        item = GpuOffer(provider_id=provider.id, name="L4 1x", region="fr-par-2", gpu_model="NVIDIA L4",
                        gpu_count=1, vram_gb=24, cpu_cores=8, ram_gb=48, storage_gb=100,
                        hourly_cost_eur=Decimal(cost), source_reference="https://example.org/pricing")
        db.add(item)
        db.commit()
        return item.id


KEY = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIPQcHaFvOo2LMPcBFaJKOjZXG4BAjC/74qHEP088U01z test@laptop"


def add_key(client, organization_id):
    response = post(client, "/customer/ssh-keys", {"organization_id": str(organization_id), "name": "laptop", "public_key": KEY})
    assert response.status_code == 201, response.text
    return response.json()["id"]


def session(database):
    return sessionmaker(bind=database, join_transaction_mode="create_savepoint", expire_on_commit=False)()


def test_self_service_order_requires_review_credit_and_published_offer(database, administrator):
    admin, _ = administrator
    with TestClient(app, base_url="https://testserver") as owner, TestClient(app, base_url="https://testserver") as other:
        organization_id, _, _ = seed_node(database, owner)
        seed_node(database, other)
        offer_id = offer(database)
        order = {"organization_id": str(organization_id), "offer_id": str(offer_id), "name": "gpu-test", "runtime": "vllm",
                 "ssh_key_ids": [add_key(owner, organization_id)]}

        assert post(owner, "/customer/compute/instances", order).status_code == 403
        assert patch(admin, f"/admin/organizations/{organization_id}/compute", {"enabled": True}).status_code == 200
        assert post(owner, "/customer/compute/instances", order).status_code == 404  # not published
        below_cost = {"self_service": True, "customer_hourly_eur": "0.50"}
        assert patch(admin, f"/admin/offers/{offer_id}/publication", below_cost).status_code == 422
        assert patch(admin, f"/admin/offers/{offer_id}/publication", {"self_service": True, "customer_hourly_eur": "1.2000"}).status_code == 200
        assert owner.get("/api/v1/customer/compute/offers").json()[0]["hourly_price_eur"] == "1.2000"
        assert post(owner, "/customer/compute/instances", order).status_code == 402  # no credit

        assert post(admin, f"/admin/organizations/{organization_id}/credits", {"kind": "adjustment", "amount_eur": "10.00", "description": "Trial credit"}).status_code == 201
        created = post(owner, "/customer/compute/instances", order)
        assert created.status_code == 201, created.text
        instance_id = created.json()["id"]
        assert "provider_server_id" not in created.json()

        # Another tenant can neither see nor terminate it.
        assert other.get("/api/v1/customer/compute/instances").json() == []
        assert post(other, f"/customer/compute/instances/{instance_id}/terminate", {"confirm": True}).status_code == 404
        # The order needs a matching organization membership.
        foreign = {**order, "organization_id": str(seed_node(database, TestClient(app))[0])}
        assert post(owner, "/customer/compute/instances", foreign).status_code == 404

        # Cancelling before an operator provisions it charges nothing.
        assert post(owner, f"/customer/compute/instances/{instance_id}/terminate", {"confirm": True}).json()["status"] == "cancelled"
        assert owner.get("/api/v1/customer/credits").json()[0]["balance_eur"] == "10.0000"


def test_billing_runs_only_while_running_and_stops_when_credit_runs_out(database, administrator):
    admin, _ = administrator
    with TestClient(app, base_url="https://testserver") as owner:
        organization_id, _, _ = seed_node(database, owner)
        offer_id = offer(database)
        patch(admin, f"/admin/organizations/{organization_id}/compute", {"enabled": True})
        patch(admin, f"/admin/offers/{offer_id}/publication", {"self_service": True, "customer_hourly_eur": "6.0000"})
        post(admin, f"/admin/organizations/{organization_id}/credits", {"kind": "topup", "amount_eur": "12.00", "description": "Bank transfer", "reference": "SEPA-0001"})
        duplicate = {"kind": "topup", "amount_eur": "12.00", "description": "Bank transfer", "reference": "SEPA-0001"}
        assert post(admin, f"/admin/organizations/{organization_id}/credits", duplicate).status_code == 409
        key_id = add_key(owner, organization_id)
        instance_id = post(owner, "/customer/compute/instances", {"organization_id": str(organization_id), "ssh_key_ids": [key_id],
            "offer_id": str(offer_id), "name": "billing-test", "runtime": "ollama"}).json()["id"]

        db = session(database)
        instances.route_requests(db)
        item = db.get(ComputeInstance, instance_id)
        assert item.status == "awaiting_operator" and item.billed_until is None
        assert post(admin, f"/admin/compute/instances/{instance_id}/fulfill", {"provider_server_id": "srv-1", "public_address": "203.0.113.7", "ssh_user": "ubuntu"}).status_code == 200
        listed = owner.get("/api/v1/customer/compute/instances").json()[0]
        assert listed["ssh_command"] == "ssh ubuntu@203.0.113.7" and "authorized_keys" not in listed

        # 30 minutes at €6/hour = €3.00, charged once even if metering repeats.
        db.refresh(item)
        item.billed_until = item.started_at = now() - timedelta(minutes=30)
        db.commit()
        at = item.billed_until + timedelta(minutes=30)
        instances.meter(db, at)
        instances.meter(db, at)
        assert credits.balance(db, organization_id) == Decimal("9.0000")
        assert db.scalar(select(func.count(CreditEntry.id)).where(CreditEntry.kind == "usage",
                                                                  CreditEntry.organization_id == organization_id)) == 1

        # 89 more minutes drains the credit below the next 5-minute reserve, so the instance stops.
        instances.meter(db, at + timedelta(minutes=89))
        db.refresh(item)
        assert item.status == "terminating" and item.status_detail == "Prepaid credit exhausted"
        assert credits.balance(db, organization_id) == Decimal("0.1000")
        instances.meter(db, at + timedelta(hours=5))
        assert credits.balance(db, organization_id) == Decimal("0.1000")

        assert post(admin, f"/admin/compute/instances/{instance_id}/confirm-terminated", {"confirm": True}).json()["status"] == "terminated"
        db.close()


def signed(payload: bytes, secret: str, timestamp: int):
    import hashlib, hmac
    digest = hmac.new(secret.encode(), str(timestamp).encode() + b"." + payload, hashlib.sha256).hexdigest()
    return f"t={timestamp},v1={digest}"


def test_stripe_webhook_books_signed_paid_sessions_once(database, monkeypatch):
    import json, time
    from app.billing import stripe
    from app.core.config import settings
    with TestClient(app, base_url="https://testserver") as owner:
        organization_id, _, _ = seed_node(database, owner)
        hook = "/api/v1/billing/stripe/webhook"
        body = json.dumps({"type": "checkout.session.completed", "data": {"object": {
            "id": "cs_test_1", "payment_status": "paid", "currency": "eur", "amount_total": 5000,
            "metadata": {"organization_id": str(organization_id)}}}}).encode()
        headers = lambda signature: {"content-type": "application/json", "stripe-signature": signature}

        assert owner.post(hook, content=body, headers=headers("t=1,v1=x")).status_code == 503  # not configured
        monkeypatch.setattr(settings, "stripe_secret_key", "sk_test_local")
        monkeypatch.setattr(settings, "stripe_webhook_secret", "whsec_local")
        assert owner.get("/api/v1/customer/credits").json()[0]["card_topup"] is True

        now = int(time.time())
        assert owner.post(hook, content=body, headers=headers(signed(body, "whsec_wrong", now))).status_code == 400
        assert owner.post(hook, content=body, headers=headers(signed(body, "whsec_local", now - 3600))).status_code == 400
        for _ in range(2):
            assert owner.post(hook, content=body, headers=headers(signed(body, "whsec_local", now))).status_code == 200
        assert owner.get("/api/v1/customer/credits").json()[0]["balance_eur"] == "50.0000"

        unpaid = json.loads(body); unpaid["data"]["object"].update(id="cs_test_2", payment_status="unpaid")
        raw = json.dumps(unpaid).encode()
        owner.post(hook, content=raw, headers=headers(signed(raw, "whsec_local", now)))
        assert owner.get("/api/v1/customer/credits").json()[0]["balance_eur"] == "50.0000"

        sent = {}
        def fake_post(url, data, **kwargs):
            sent.update(data)
            return httpx.Response(200, json={"url": "https://checkout.stripe.com/c/pay/cs_test_3"})
        monkeypatch.setattr(stripe.httpx, "post", fake_post)
        checkout = post(owner, "/customer/credits/checkout", {"organization_id": str(organization_id), "amount_eur": 33})
        assert checkout.status_code == 422
        checkout = post(owner, "/customer/credits/checkout", {"organization_id": str(organization_id), "amount_eur": 50})
        assert checkout.json()["url"].startswith("https://checkout.stripe.com/")
        assert sent["line_items[0][price_data][unit_amount]"] == "5000" and sent["metadata[organization_id]"] == str(organization_id)


def test_ssh_keys_are_validated_scoped_and_snapshotted(database, administrator):
    admin, _ = administrator
    with TestClient(app, base_url="https://testserver") as owner, TestClient(app, base_url="https://testserver") as other:
        organization_id, _, _ = seed_node(database, owner)
        other_organization, _, _ = seed_node(database, other)
        base = {"organization_id": str(organization_id), "name": "laptop"}
        rejected = ["-----BEGIN OPENSSH PRIVATE KEY-----\nabc\n-----END OPENSSH PRIVATE KEY-----",
                    "ssh-ed25519 not-base64!", "ssh-dss AAAAB3NzaC1kc3MAAACBAP", "ssh-ed25519 AAAAB3NzaC1yc2EAAAADAQAB"]
        for value in rejected:
            assert post(owner, "/customer/ssh-keys", {**base, "public_key": value}).status_code == 422, value
        import base64
        weak_rsa = base64.b64encode(b"\0\0\0\x07ssh-rsa" + b"\0\0\0\x03\x01\0\x01" + b"\0\0\0\x80" + b"\x01" * 128).decode()
        assert post(owner, "/customer/ssh-keys", {**base, "public_key": f"ssh-rsa {weak_rsa}"}).status_code == 422
        key_id = add_key(owner, organization_id)
        assert post(owner, "/customer/ssh-keys", {**base, "public_key": KEY}).status_code == 409
        assert owner.get("/api/v1/customer/ssh-keys").json()[0]["fingerprint"].startswith("SHA256:")
        assert other.get("/api/v1/customer/ssh-keys").json() == []
        headers = {"x-rhein-request": "web", "content-type": "application/json"}
        assert other.delete(f"/api/v1/customer/ssh-keys/{key_id}", headers=headers).status_code == 404

        offer_id = offer(database)
        patch(admin, f"/admin/organizations/{organization_id}/compute", {"enabled": True})
        patch(admin, f"/admin/offers/{offer_id}/publication", {"self_service": True, "customer_hourly_eur": "1.0000"})
        post(admin, f"/admin/organizations/{organization_id}/credits", {"kind": "adjustment", "amount_eur": "20.00", "description": "Trial"})
        order = {"organization_id": str(organization_id), "offer_id": str(offer_id), "name": "keys-test", "runtime": "none"}
        assert post(owner, "/customer/compute/instances", {**order, "ssh_key_ids": []}).status_code == 422
        other_key = add_key(other, other_organization)
        assert post(owner, "/customer/compute/instances", {**order, "ssh_key_ids": [other_key]}).status_code == 422
        created = post(owner, "/customer/compute/instances", {**order, "ssh_key_ids": [key_id]})
        assert created.status_code == 201, created.text
        # Deleting the key later does not change what the operator installs.
        assert owner.delete(f"/api/v1/customer/ssh-keys/{key_id}", headers=headers).status_code == 200
        queued = admin.get("/api/v1/admin/compute/instances?status=requested").json()[0]
        assert queued["authorized_keys"] == KEY.rsplit(" ", 1)[0] + " rheincompute:laptop"


def test_credit_emails_warn_once_report_stops_and_confirm_topups(database, administrator):
    from app.core.models import EmailOutbox, Organization
    admin, _ = administrator
    with TestClient(app, base_url="https://testserver") as owner:
        organization_id, _, _ = seed_node(database, owner)
        email = owner.get("/api/v1/auth/me").json()["email"]
        offer_id = offer(database)
        patch(admin, f"/admin/organizations/{organization_id}/compute", {"enabled": True})
        patch(admin, f"/admin/offers/{offer_id}/publication", {"self_service": True, "customer_hourly_eur": "6.0000"})
        topup = {"kind": "topup", "amount_eur": "30.00", "description": "Bank transfer", "reference": "SEPA-77"}
        assert post(admin, f"/admin/organizations/{organization_id}/credits", topup).status_code == 201
        instance_id = post(owner, "/customer/compute/instances", {"organization_id": str(organization_id),
            "offer_id": str(offer_id), "name": "notice-test", "runtime": "vllm",
            "ssh_key_ids": [add_key(owner, organization_id)]}).json()["id"]
        db = session(database)
        instances.route_requests(db)
        post(admin, f"/admin/compute/instances/{instance_id}/fulfill", {"provider_server_id": "srv-9", "public_address": "203.0.113.9"})
        subjects = lambda: [row for row in db.scalars(select(EmailOutbox.subject).where(EmailOutbox.recipient == email))]
        assert any("credit added" in subject for subject in subjects())

        item = db.get(ComputeInstance, instance_id)
        item.billed_until = now() - timedelta(minutes=10)
        db.commit()
        instances.meter(db)  # €30 at €6/h is below one day of spend
        instances.meter(db)
        assert sum("running low" in subject for subject in subjects()) == 1
        assert db.get(Organization, organization_id).low_credit_notified_at is not None

        instances.meter(db, now() + timedelta(hours=6))  # credit runs out
        db.refresh(item)
        assert item.status == "terminating" and any("stopped" in subject for subject in subjects())
        db.close()


def running_instance(database, admin, owner, runtime="vllm", model_id=None, price="6.0000"):
    organization_id, node_id, _ = seed_node(database, owner)
    offer_id = offer(database)
    patch(admin, f"/admin/organizations/{organization_id}/compute", {"enabled": True})
    patch(admin, f"/admin/offers/{offer_id}/publication", {"self_service": True, "customer_hourly_eur": price})
    post(admin, f"/admin/organizations/{organization_id}/credits", {"kind": "adjustment", "amount_eur": "50.00", "description": "Trial"})
    body = {"organization_id": str(organization_id), "offer_id": str(offer_id), "name": "detail-test", "runtime": runtime,
            "ssh_key_ids": [add_key(owner, organization_id)]}
    if model_id:
        body["model_id"] = model_id
    created = post(owner, "/customer/compute/instances", body)
    assert created.status_code == 201, created.text
    instance_id = created.json()["id"]
    db = session(database)
    instances.route_requests(db)
    assert post(admin, f"/admin/compute/instances/{instance_id}/fulfill",
                {"provider_server_id": "srv-d", "public_address": "203.0.113.20"}).status_code == 200
    return organization_id, node_id, instance_id, db


def test_instance_detail_shows_real_charges_history_and_is_tenant_scoped(database, administrator):
    admin, _ = administrator
    with TestClient(app, base_url="https://testserver") as owner, TestClient(app, base_url="https://testserver") as other:
        organization_id, node_id, instance_id, db = running_instance(database, admin, owner)
        seed_node(database, other)
        item = db.get(ComputeInstance, instance_id)
        item.billed_until = now() - timedelta(minutes=30)
        db.commit()
        instances.meter(db, item.billed_until + timedelta(minutes=30))
        detail = owner.get(f"/api/v1/customer/compute/instances/{instance_id}").json()
        assert detail["specs"]["vram_gb"] == 24 and detail["specs"]["provider"].startswith("Scaleway test")
        assert detail["charges"]["total_eur"] == "3.0000" and len(detail["charges"]["entries"]) == 1
        assert [event["kind"] for event in reversed(detail["events"])][:3] == ["ordered", "queued", "running"]
        assert other.get(f"/api/v1/customer/compute/instances/{instance_id}").status_code == 404

        # Stats only come from a node of the same organization.
        foreign_node = seed_node(database, TestClient(app))[1]
        assert patch(admin, f"/admin/compute/instances/{instance_id}/node", {"node_id": str(foreign_node)}).status_code == 422
        linked = patch(admin, f"/admin/compute/instances/{instance_id}/node", {"node_id": str(node_id)})
        assert linked.status_code == 200 and linked.json()["node_id"] == str(node_id)
        assert owner.get(f"/api/v1/customer/compute/instances/{instance_id}").json()["node_id"] == str(node_id)
        db.close()


def test_snapshots_are_requested_by_customers_and_recorded_by_operators(database, administrator):
    from app.core.models import EmailOutbox
    admin, admin_id = administrator
    with TestClient(app, base_url="https://testserver") as owner, TestClient(app, base_url="https://testserver") as other:
        organization_id, _, instance_id, db = running_instance(database, admin, owner)
        seed_node(database, other)
        path = f"/customer/compute/instances/{instance_id}/snapshots"
        assert post(owner, path, {"name": "before-upgrade", "confirm": False}).status_code == 422
        assert post(other, path, {"name": "x", "confirm": True}).status_code == 404
        first = post(owner, path, {"name": "before-upgrade", "confirm": True})
        assert first.status_code == 201 and first.json()["status"] == "requested"
        assert post(owner, path, {"name": "second", "confirm": True}).status_code == 201
        assert post(owner, path, {"name": "third", "confirm": True}).status_code == 409  # limit of two
        queue = admin.get("/api/v1/admin/compute/snapshots").json()
        assert {row["name"] for row in queue} == {"before-upgrade", "second"}
        assert post(owner, f"/admin/compute/snapshots/{first.json()['id']}/complete", {"provider_reference": "snap-1"}).status_code == 403
        assert post(admin, f"/admin/compute/snapshots/{first.json()['id']}/complete", {}).status_code == 422
        done = post(admin, f"/admin/compute/snapshots/{first.json()['id']}/complete", {"provider_reference": "snap-1"})
        assert done.json()["status"] == "completed"
        assert post(admin, f"/admin/compute/snapshots/{first.json()['id']}/complete", {"provider_reference": "again"}).status_code == 409
        declined = post(admin, f"/admin/compute/snapshots/{queue[1]['id']}/decline", {"reason": "Provider storage cost needs your approval"})
        assert declined.json()["status"] == "failed"
        detail = owner.get(f"/api/v1/customer/compute/instances/{instance_id}").json()
        kinds = [event["kind"] for event in detail["events"]]
        assert "snapshot_completed" in kinds and "snapshot_declined" in kinds
        assert {row["status"] for row in detail["snapshots"]} == {"completed", "failed"}
        admin_email = db.scalar(select(User.email).where(User.id == admin_id))
        assert any("Snapshot requested" in subject for subject in db.scalars(
            select(EmailOutbox.subject).where(EmailOutbox.recipient == admin_email)))
        db.close()


def test_managed_runtime_needs_a_model_and_is_flagged(database, administrator):
    admin, _ = administrator
    with TestClient(app, base_url="https://testserver") as owner:
        organization_id, _, _ = seed_node(database, owner)
        offer_id = offer(database)
        patch(admin, f"/admin/organizations/{organization_id}/compute", {"enabled": True})
        patch(admin, f"/admin/offers/{offer_id}/publication", {"self_service": True, "customer_hourly_eur": "1.0000"})
        post(admin, f"/admin/organizations/{organization_id}/credits", {"kind": "adjustment", "amount_eur": "20.00", "description": "Trial"})
        order = {"organization_id": str(organization_id), "offer_id": str(offer_id), "name": "managed-test", "runtime": "managed",
                 "ssh_key_ids": [add_key(owner, organization_id)]}
        assert post(owner, "/customer/compute/instances", order).status_code == 422
        created = post(owner, "/customer/compute/instances", {**order, "model_id": "Qwen/Qwen3-8B"})
        assert created.status_code == 201 and created.json()["managed"] is True


def test_public_pricing_shows_a_breakdown_only_for_offers_published_on_purpose(database, administrator):
    admin, _ = administrator
    with TestClient(app, base_url="https://testserver") as visitor:
        offer_id = offer(database, cost="1.00")
        assert visitor.get("/api/v1/public/gpu-pricing").json() == []
        patch(admin, f"/admin/offers/{offer_id}/publication", {"self_service": True, "customer_hourly_eur": "1.3000"})
        assert visitor.get("/api/v1/public/gpu-pricing").json() == []  # on sale, but the breakdown stays private
        shown = patch(admin, f"/admin/offers/{offer_id}/publication",
                      {"self_service": True, "customer_hourly_eur": "1.3000", "show_breakdown": True})
        assert shown.status_code == 200
        row = visitor.get("/api/v1/public/gpu-pricing").json()[0]
        assert (row["provider_cost_eur_hour"], row["rheincompute_fee_eur_hour"], row["price_eur_hour"]) == ("1.00", "0.3000", "1.3000")
        assert "provider_id" not in row and "source_reference" not in row
        patch(admin, f"/admin/offers/{offer_id}/publication", {"self_service": False, "show_breakdown": True, "customer_hourly_eur": "1.3000"})
        assert visitor.get("/api/v1/public/gpu-pricing").json() == []  # taken off sale, breakdown withdrawn
