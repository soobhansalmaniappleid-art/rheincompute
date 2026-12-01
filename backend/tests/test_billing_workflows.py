from uuid import UUID

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.models import AuditLog, Invoice
from app.main import app
from tests.helpers import patch, post, seed_node


def contract(admin, organization_id):
    response = post(admin, "/admin/contracts", {"organization_id": str(organization_id),
        "managed_monthly_eur": "100.00", "starts_on": "2026-01-01",
        "support_scope": "Managed dedicated inference operations"})
    assert response.status_code == 201, response.text


def charge(admin, node_id, category, amount, reference):
    return post(admin, "/admin/provider-charges", {"node_id": str(node_id), "period": "2026-11",
        "category": category, "amount_eur": amount, "external_reference": reference,
        "description": f"Recorded supplier {category} line"})


def test_billing_categories_snapshot_edits_permissions_and_visibility(database, administrator):
    admin, _ = administrator
    with TestClient(app, base_url="https://testserver") as customer, TestClient(app, base_url="https://testserver") as outsider:
        organization_id, node_id, _ = seed_node(database, customer)
        seed_node(database, outsider)
        contract(admin, organization_id)
        payload = {"organization_id": str(organization_id), "period": "2026-11"}
        assert post(admin, "/admin/billing", payload).status_code == 409
        for category, amount in (("gpu", "650.00"), ("storage", "30.00"), ("network", "10.00")):
            response = charge(admin, node_id, category, amount, f"supplier-nov-{category}")
            assert response.status_code == 201, response.text
            assert response.json()["category"] == category
        assert charge(admin, node_id, "gpu", "650.00", "supplier-nov-gpu").status_code == 409
        draft = post(admin, "/admin/billing", {**payload, "setup_eur": "20.00"})
        assert draft.status_code == 201, draft.text
        record = draft.json()
        assert record["provider_breakdown_eur"] == {"gpu": "650.00", "storage": "30.00", "network": "10.00", "other": "0.00"}
        assert record["provider_cost_eur"] == "690.00" and record["total_eur"] == "810.00"
        assert len(record["provider_lines"]) == 3
        assert post(admin, "/admin/billing", payload).status_code == 409
        invoice_id = record["id"]
        path = f"/admin/billing/{invoice_id}"
        assert customer.get("/api/v1/customer/billing").json() == []
        assert patch(customer, path, {"status": "issued", "confirm": True}).status_code == 403
        assert patch(outsider, path + "/draft", {"confirm": True}).status_code == 403
        assert outsider.get("/api/v1/admin/provider-charges").status_code == 403
        assert patch(admin, path, {"status": "paid", "confirm": True}).status_code == 422
        assert patch(admin, path, {"status": "issued", "confirm": False}).status_code == 422
        edited = patch(admin, path + "/draft", {"confirm": True, "setup_eur": "25.00",
            "additional_eur": "5.00", "additional_description": "Reviewed migration work"})
        assert edited.status_code == 200 and edited.json()["total_eur"] == "820.00"
        assert charge(admin, node_id, "other", "2.50", "supplier-nov-final").status_code == 201
        issued = patch(admin, path, {"status": "issued", "confirm": True})
        assert issued.status_code == 200 and issued.json()["total_eur"] == "822.50"
        assert issued.json()["provider_breakdown_eur"]["other"] == "2.50"
        assert customer.get("/api/v1/customer/billing").json() == [issued.json()]
        assert outsider.get("/api/v1/customer/billing").json() == []
        assert patch(admin, path + "/draft", {"confirm": True}).status_code == 409
        assert charge(admin, node_id, "gpu", "1.00", "supplier-nov-late").status_code == 409
        voided = patch(admin, path, {"status": "void", "confirm": True})
        assert voided.status_code == 200 and voided.json()["provider_lines"] == issued.json()["provider_lines"]
        assert charge(admin, node_id, "gpu", "1.00", "supplier-nov-late").status_code == 201
        # A voided historical invoice never changes when provider records change.
        stored = admin.get("/api/v1/admin/billing?status_filter=void").json()[0]
        assert stored["total_eur"] == "822.50"
        assert patch(admin, path, {"status": "issued", "confirm": True}).status_code == 409
        assert customer.get("/api/v1/customer/billing").json() == []
        with Session(bind=database, join_transaction_mode="create_savepoint") as db:
            assert db.get(Invoice, UUID(invoice_id)).status == "void"
            assert db.scalar(select(AuditLog.id).where(AuditLog.action == "invoice.draft_update"))


def test_zero_provider_invoice_and_money_validation(database, administrator):
    admin, _ = administrator
    with TestClient(app, base_url="https://testserver") as customer:
        organization_id, node_id, _ = seed_node(database, customer)
        contract(admin, organization_id)
        for category, amount in (("invalid", "5.00"), ("gpu", "1.001"), ("gpu", "-1.00"),
                                 ("gpu", "10000000000.00")):
            assert charge(admin, node_id, category, amount, "invalid-money-record").status_code == 422
        assert charge(admin, node_id, "gpu", "0.00", "supplier-zero-charge").status_code == 201
        assert post(admin, "/admin/billing", {"organization_id": str(organization_id), "period": "0000-11"}).status_code == 422
        invoice = post(admin, "/admin/billing", {"organization_id": str(organization_id), "period": "2026-11"})
        assert invoice.status_code == 201, invoice.text
        assert invoice.json()["provider_cost_eur"] == "0.00"
        assert invoice.json()["total_eur"] == "100.00"
        assert len(invoice.json()["provider_lines"]) == 1
