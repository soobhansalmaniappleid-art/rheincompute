from datetime import timedelta
from decimal import Decimal
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.models import EmailOutbox, GatewayKey, Organization, UsageRecord, User, now
from app.main import app
from tests.helpers import patch, post, seed_node
from tests.test_billing_workflows import contract


def record_charge(admin, node_id, period):
    response = post(admin, "/admin/provider-charges", {"node_id": str(node_id), "period": period, "category": "gpu",
                                                       "amount_eur": "100.00", "external_reference": f"supplier-{period}-{uuid4().hex[:6]}",
                                                       "description": "Recorded supplier gpu line"})
    assert response.status_code == 201, response.text


def test_usage_is_reported_per_key_for_the_month_and_only_to_its_tenant(database):
    with TestClient(app, base_url="https://testserver") as owner, TestClient(app, base_url="https://testserver") as other:
        organization_id, node_id, deployment_id = seed_node(database, owner)
        seed_node(database, other)
        with Session(bind=database, join_transaction_mode="create_savepoint") as db:
            key = GatewayKey(organization_id=organization_id, deployment_id=deployment_id, label="Kunde Müller GmbH",
                             key_hash="a" * 64, rpm_limit=60, tpm_limit=1000,
                             max_budget_usd=Decimal("10"))
            db.add(key)
            db.add(GatewayKey(organization_id=organization_id, deployment_id=deployment_id, label="Kunde Leise",
                              key_hash="c" * 64, rpm_limit=30, tpm_limit=500, max_budget_usd=Decimal("5")))
            db.add(GatewayKey(organization_id=organization_id, deployment_id=deployment_id, label="Kunde Alt",
                              key_hash="d" * 64, rpm_limit=30, tpm_limit=500, max_budget_usd=Decimal("5"),
                              created_at=now() - timedelta(days=200), revoked_at=now() - timedelta(days=100)))
            this_month = now().replace(day=2)
            db.add_all([
                UsageRecord(organization_id=organization_id, node_id=node_id, request_id=f"r-{index}", api_key_hash="a" * 64,
                            prompt_tokens=100, completion_tokens=50, estimated_spend_usd=Decimal("0.01"),
                            succeeded=index != 2, created_at=this_month) for index in range(3)] + [
                UsageRecord(organization_id=organization_id, node_id=node_id, request_id="r-old", api_key_hash="a" * 64,
                            prompt_tokens=999, created_at=this_month - timedelta(days=40)),
                UsageRecord(organization_id=organization_id, node_id=node_id, request_id="r-unknown", api_key_hash="b" * 64,
                            prompt_tokens=7, created_at=this_month)])
            db.commit()
        period = now().strftime("%Y-%m")
        rows = owner.get(f"/api/v1/customer/usage/keys?period={period}").json()
        named = next(row for row in rows if row["label"] == "Kunde Müller GmbH")
        assert (named["requests"], named["prompt_tokens"], named["completion_tokens"], named["errors"]) == (3, 300, 150, 1)
        assert any(row["label"] == "Unattributed requests" and row["prompt_tokens"] == 7 for row in rows)
        quiet = next(row for row in rows if row["label"] == "Kunde Leise")
        assert (quiet["requests"], quiet["avg_latency_ms"], quiet["rpm_limit"], quiet["revoked"]) == (0, None, 30, False)
        assert named["max_budget_usd"] == "10.00" and named["avg_latency_ms"] is None
        assert all(row["label"] != "Kunde Alt" for row in rows)  # revoked before the month began
        csv_text = owner.get(f"/api/v1/customer/usage/keys.csv?period={period}").text
        assert csv_text.splitlines()[0].startswith("period,key,requests") and "Kunde Müller GmbH,3,300,150" in csv_text
        assert other.get(f"/api/v1/customer/usage/keys?period={period}").json() == []
        assert owner.get("/api/v1/customer/usage/keys?period=2026-13").status_code == 422


def test_invoices_get_gap_free_numbers_frozen_recipient_and_vat(database, administrator):
    admin, _ = administrator
    with TestClient(app, base_url="https://testserver") as customer:
        organization_id, node_id, _ = seed_node(database, customer)
        contract(admin, organization_id)
        numbers = []
        for period in ("2026-09", "2026-10"):
            record_charge(admin, node_id, period)
            draft = post(admin, "/admin/billing", {"organization_id": str(organization_id), "period": period})
            assert draft.status_code == 201, draft.text
            issued = patch(admin, f"/admin/billing/{draft.json()['id']}", {"status": "issued", "confirm": True}).json()
            numbers.append(issued["invoice_number"])
        year = now().year
        first, second = (int(number.rsplit("-", 1)[1]) for number in numbers)
        assert numbers[0].startswith(f"RC-{year}-") and second == first + 1
        assert issued["vat_rate"] == "19.00"
        assert Decimal(issued["vat_eur"]) == (Decimal(issued["net_eur"]) * Decimal("0.19")).quantize(Decimal("0.01"))
        assert issued["recipient"]["street"] == "Musterstraße 1"
        # Changing the address later does not rewrite issued invoices.
        changed = patch(customer, f"/customer/organizations/{organization_id}/billing-details",
                        {"billing_street": "Neue Straße 9", "billing_postal_code": "20095", "billing_city": "Hamburg",
                         "vat_id": "DE123456789"})
        assert changed.status_code == 200 and changed.json()["vat_id"] == "DE123456789"
        assert customer.get("/api/v1/customer/billing").json()[0]["recipient"]["street"] == "Musterstraße 1"


def test_issuing_requires_a_billing_address_and_only_owners_edit_it(database, administrator):
    admin, _ = administrator
    with TestClient(app, base_url="https://testserver") as customer, TestClient(app, base_url="https://testserver") as other:
        organization_id, node_id, _ = seed_node(database, customer)
        seed_node(database, other)
        with Session(bind=database, join_transaction_mode="create_savepoint") as db:
            db.execute(update(Organization).where(Organization.id == organization_id).values(billing_street=None))
            db.commit()
        contract(admin, organization_id)
        record_charge(admin, node_id, "2026-08")
        draft = post(admin, "/admin/billing", {"organization_id": str(organization_id), "period": "2026-08"}).json()
        blocked = patch(admin, f"/admin/billing/{draft['id']}", {"status": "issued", "confirm": True})
        assert blocked.status_code == 409 and "street" in blocked.json()["detail"]
        details = {"billing_street": "Musterweg 2", "billing_postal_code": "80331", "billing_city": "München"}
        assert patch(other, f"/customer/organizations/{organization_id}/billing-details", details).status_code == 404
        assert patch(customer, f"/customer/organizations/{organization_id}/billing-details", {**details, "vat_id": "123"}).status_code == 422


def test_key_cap_is_set_per_organization_by_admins(database, administrator):
    admin, _ = administrator
    with TestClient(app, base_url="https://testserver") as customer:
        organization_id, _, _ = seed_node(database, customer)
        assert patch(customer, f"/admin/organizations/{organization_id}/key-limit", {"max_active_keys": 50}).status_code == 403
        assert patch(admin, f"/admin/organizations/{organization_id}/key-limit", {"max_active_keys": 501}).status_code == 422
        raised = patch(admin, f"/admin/organizations/{organization_id}/key-limit", {"max_active_keys": 50})
        assert raised.status_code == 200 and raised.json()["max_active_keys"] == 50


def test_new_orders_alert_administrators(database, administrator):
    from app.compute import instances
    from tests.test_compute import add_key, offer, session
    admin, admin_id = administrator
    with TestClient(app, base_url="https://testserver") as owner:
        organization_id, _, _ = seed_node(database, owner)
        offer_id = offer(database)
        patch(admin, f"/admin/organizations/{organization_id}/compute", {"enabled": True})
        patch(admin, f"/admin/offers/{offer_id}/publication", {"self_service": True, "customer_hourly_eur": "1.0000"})
        post(admin, f"/admin/organizations/{organization_id}/credits", {"kind": "adjustment", "amount_eur": "20.00", "description": "Trial"})
        assert post(owner, "/customer/compute/instances", {"organization_id": str(organization_id), "offer_id": str(offer_id),
            "name": "alert-test", "runtime": "vllm", "ssh_key_ids": [add_key(owner, organization_id)]}).status_code == 201
        db = session(database)
        instances.route_requests(db)
        admin_email = db.scalar(select(User.email).where(User.id == admin_id))
        subjects = list(db.scalars(select(EmailOutbox.subject).where(EmailOutbox.recipient == admin_email)))
        assert any(subject == "[RheinCompute alert] New GPU order: alert-test" for subject in subjects)
        db.close()
