"""API behavior against a disposable PostgreSQL database.

Set DATABASE_URL and TEST_DATABASE_URL to the same database named *_test.
The outer transaction is rolled back after each test.
"""
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.auth.security import password_hash
from app.core.models import Deployment, DeploymentEvent, DeploymentJob, GpuNode, Organization, Provider, User
from app.main import app
from worker import deploy as deployment_worker



def mutation(client: TestClient, path: str, payload: dict):
    return client.post(path, json=payload, headers={"x-rhein-request": "web"})


def test_quote_is_persisted_and_duplicate_is_idempotent(database):
    payload = {
        "company_name": f"Quote {uuid4().hex[:8]}", "business_email": "buyer@example.org",
        "country": "DE", "model_name": "Qwen/Qwen3-8B", "gpu_requirements": "One dedicated GPU",
        "concurrent_users": 20, "context_length": 8192, "monthly_usage": "1M tokens",
        "residency": "EU processing and backup", "requirements": "Private API",
    }
    with TestClient(app, base_url="https://testserver") as client:
        first = mutation(client, "/api/v1/public/leads", payload)
        second = mutation(client, "/api/v1/public/leads", payload)
        invalid = mutation(client, "/api/v1/public/leads", {**payload, "context_length": 10})
    assert first.status_code == 201, first.text
    assert second.status_code == 201, second.text
    assert first.json()["id"] == second.json()["id"]
    assert invalid.status_code == 422
    with Session(bind=database, join_transaction_mode="create_savepoint") as session:
        session.add(User(email=f"operator-{uuid4().hex}@example.org", full_name="Test Operator",
                         password_hash=password_hash.hash("local-admin-password-123"), is_admin=True,
                         system_role="super_admin"))
        session.commit()
        admin_email = session.query(User).filter_by(full_name="Test Operator").one().email
    with TestClient(app, base_url="https://testserver") as admin:
        login = mutation(admin, "/api/v1/auth/login", {"email": admin_email, "password": "local-admin-password-123"})
        assert login.status_code == 200, login.text
        leads = admin.get("/api/v1/admin/leads")
        assert leads.status_code == 200
        assert any(item["id"] == first.json()["id"] and item["context_length"] == 8192 for item in leads.json())
        filtered = admin.get("/api/v1/admin/leads?status_filter=new&limit=1&offset=0")
        assert filtered.status_code == 200
        assert len(filtered.json()) == 1
        activity = mutation(admin, f"/api/v1/admin/leads/{first.json()['id']}/activity", {
            "kind": "email", "body": "Requested a sizing call and sent a reply"})
        assert activity.status_code == 201, activity.text
        history = admin.get(f"/api/v1/admin/leads/{first.json()['id']}/activity")
        assert history.status_code == 200
        assert history.json()[0]["body"] == "Requested a sizing call and sent a reply"
        converted = mutation(admin, f"/api/v1/admin/leads/{first.json()['id']}/convert", {})
        assert converted.status_code == 201, converted.text
        assert converted.json()["owner_account_linked"] is False
        customer_id = converted.json()["organization"]["id"]
        details = admin.get(f"/api/v1/admin/customers/{customer_id}")
        assert details.status_code == 200, details.text
        assert details.json()["nodes"] == [] and details.json()["invoices"] == []
        changed = admin.patch(f"/api/v1/admin/customers/{customer_id}",
                              json={"name": "Updated Quote GmbH", "country": "DE"},
                              headers={"x-rhein-request": "web"})
        assert changed.status_code == 200, changed.text
        assert admin.get(f"/api/v1/admin/customers/{customer_id}").json()["name"] == "Updated Quote GmbH"
        invalid_customer = admin.patch(f"/api/v1/admin/customers/{customer_id}",
                                       json={"name": "X", "country": "Europe"},
                                       headers={"x-rhein-request": "web"})
        assert invalid_customer.status_code == 422
        assert mutation(admin, f"/api/v1/admin/leads/{first.json()['id']}/convert", {}).status_code == 409
    with TestClient(app, base_url="https://testserver") as anonymous:
        assert anonymous.get(f"/api/v1/admin/leads/{first.json()['id']}/activity").status_code == 401
        assert anonymous.get(f"/api/v1/admin/customers/{customer_id}").status_code == 401


def test_customer_cannot_read_another_organizations_node(database):
    with TestClient(app, base_url="https://testserver") as customer_a, TestClient(app, base_url="https://testserver") as customer_b:
        a = mutation(customer_a, "/api/v1/auth/register", {
            "full_name": "Customer Alpha", "email": f"alpha-{uuid4().hex}@example.org",
            "password": "local-test-password-123", "company_name": "Alpha GmbH", "country": "DE"})
        b = mutation(customer_b, "/api/v1/auth/register", {
            "full_name": "Customer Beta", "email": f"beta-{uuid4().hex}@example.org",
            "password": "local-test-password-123", "company_name": "Beta GmbH", "country": "DE"})
        assert a.status_code == 201, a.text
        assert b.status_code == 201, b.text
        with Session(bind=database, join_transaction_mode="create_savepoint") as session:
            organization = session.query(Organization).filter_by(name="Alpha GmbH").one()
            provider = Provider(name=f"Provider {uuid4().hex[:8]}", region="DE")
            session.add(provider)
            session.flush()
            node = GpuNode(organization_id=organization.id, provider_id=provider.id,
                           name="Dedicated GPU", region="DE", gpu_model="NVIDIA GPU", gpu_count=1)
            session.add(node)
            session.commit()
            node_id = node.id
        own = customer_a.get(f"/api/v1/customer/infrastructure/{node_id}")
        other = customer_b.get(f"/api/v1/customer/infrastructure/{node_id}")
        admin = customer_b.get("/api/v1/admin/nodes")
    assert own.status_code == 200, own.text
    assert other.status_code == 404
    assert admin.status_code == 403


def test_worker_reports_missing_deployment_access_as_failure(database, monkeypatch):
    with Session(bind=database, join_transaction_mode="create_savepoint") as session:
        operator = User(email=f"operator-{uuid4().hex}@example.org", full_name="Operator",
                        password_hash=password_hash.hash("local-deploy-password-123"), is_admin=True,
                        system_role="admin")
        customer = Organization(name="Worker Customer", country="DE")
        provider = Provider(name=f"Worker Provider {uuid4().hex[:8]}", region="DE")
        session.add_all([operator, customer, provider])
        session.flush()
        node = GpuNode(organization_id=customer.id, provider_id=provider.id,
                       name="Worker GPU", region="DE", gpu_model="NVIDIA GPU", gpu_count=1)
        session.add(node)
        session.flush()
        deployment = Deployment(organization_id=customer.id, node_id=node.id,
                                model_id="Qwen/Qwen3-8B", served_name="customer-model", status="queued")
        session.add(deployment)
        session.flush()
        job = DeploymentJob(deployment_id=deployment.id, requested_by=operator.id, status="queued")
        session.add(job)
        session.commit()
        job_id, deployment_id, node_id, operator_email = job.id, deployment.id, node.id, operator.email
    monkeypatch.setattr(deployment_worker, "SessionLocal", sessionmaker(
        bind=database, join_transaction_mode="create_savepoint", expire_on_commit=False))
    assert deployment_worker.claim_job() == job_id
    deployment_worker.run_job(job_id)
    with Session(bind=database, join_transaction_mode="create_savepoint") as session:
        assert session.get(DeploymentJob, job_id).status == "failed"
        assert session.get(Deployment, deployment_id).status == "failed"
        assert session.get(GpuNode, node_id).status != "running"
        events = session.query(DeploymentEvent).filter_by(job_id=job_id).all()
        assert [event.phase for event in events] == ["preflight", "failed"]
    with TestClient(app, base_url="https://testserver") as admin:
        assert mutation(admin, "/api/v1/auth/login", {
            "email": operator_email, "password": "local-deploy-password-123"}).status_code == 200
        timeline = admin.get(f"/api/v1/admin/deployment-jobs/{job_id}/events")
        assert timeline.status_code == 200, timeline.text
        assert [event["phase"] for event in timeline.json()] == ["preflight", "failed"]


def test_operator_can_read_control_plane_but_cannot_change_it(database):
    email = f"readonly-{uuid4().hex}@example.org"
    with Session(bind=database, join_transaction_mode="create_savepoint") as session:
        session.add(User(email=email, full_name="Read Only Operator",
                         password_hash=password_hash.hash("local-operator-password-123"),
                         is_admin=True, system_role="operator"))
        session.commit()
    with TestClient(app, base_url="https://testserver") as operator:
        login = mutation(operator, "/api/v1/auth/login", {
            "email": email, "password": "local-operator-password-123"})
        assert login.status_code == 200
        assert login.json()["system_role"] == "operator"
        assert operator.get("/api/v1/admin/nodes").status_code == 200
        assert mutation(operator, f"/api/v1/admin/leads/{uuid4()}/activity", {
            "kind": "note", "body": "Operator must not alter sales history"}).status_code == 403
        assert mutation(operator, "/api/v1/admin/providers", {"name": "Unapproved Provider", "region": "DE"}).status_code == 403
        assert operator.get("/api/v1/admin/staff").status_code == 403


def test_super_admin_assigns_staff_and_cannot_remove_last_super_admin(database):
    admin_email = f"super-{uuid4().hex}@example.org"
    customer_email = f"staff-candidate-{uuid4().hex}@example.org"
    with Session(bind=database, join_transaction_mode="create_savepoint") as session:
        super_admin = User(email=admin_email, full_name="Super Admin",
                           password_hash=password_hash.hash("local-super-password-123"),
                           is_admin=True, system_role="super_admin")
        customer = User(email=customer_email, full_name="Candidate",
                        password_hash="unused", system_role="customer")
        session.add_all([super_admin, customer])
        session.commit()
        admin_id = super_admin.id
    with TestClient(app, base_url="https://testserver") as admin:
        assert mutation(admin, "/api/v1/auth/login", {
            "email": admin_email, "password": "local-super-password-123"}).status_code == 200
        assigned = mutation(admin, "/api/v1/admin/staff", {
            "email": customer_email, "system_role": "operator"})
        assert assigned.status_code == 201, assigned.text
        assert assigned.json()["system_role"] == "operator"
        demote = admin.patch(f"/api/v1/admin/staff/{admin_id}",
                             json={"system_role": "customer"}, headers={"x-rhein-request": "web"})
        assert demote.status_code == 409


def test_node_offer_must_match_actual_provider_and_gpu(database):
    email = f"offer-admin-{uuid4().hex}@example.org"
    with Session(bind=database, join_transaction_mode="create_savepoint") as session:
        administrator = User(email=email, full_name="Offer Admin",
                             password_hash=password_hash.hash("local-offer-password-123"),
                             is_admin=True, system_role="admin")
        customer = Organization(name="Offer Customer", country="DE")
        session.add_all([administrator, customer])
        session.commit()
        organization_id = str(customer.id)
    with TestClient(app, base_url="https://testserver") as admin:
        assert mutation(admin, "/api/v1/auth/login", {
            "email": email, "password": "local-offer-password-123"}).status_code == 200
        provider = mutation(admin, "/api/v1/admin/providers", {
            "name": f"Verified Provider {uuid4().hex[:8]}", "region": "DE"})
        assert provider.status_code == 201, provider.text
        provider_id = provider.json()["id"]
        offer = mutation(admin, f"/api/v1/admin/providers/{provider_id}/offers", {
            "name": "Dedicated H100 quote", "region": "DE", "gpu_model": "H100",
            "gpu_count": 1, "vram_gb": 80, "cpu_cores": 32, "ram_gb": 128,
            "storage_gb": 1000, "hourly_cost_eur": "4.25", "source_reference": "quote-2026-001"})
        assert offer.status_code == 201, offer.text
        node_payload = {"organization_id": organization_id, "provider_id": provider_id,
                        "offer_id": offer.json()["id"], "name": "Customer GPU 1", "region": "DE",
                        "gpu_model": "H100", "gpu_count": 1, "vram_gb": 80}
        wrong = mutation(admin, "/api/v1/admin/nodes", {**node_payload, "gpu_model": "A100"})
        assert wrong.status_code == 422
        accepted = mutation(admin, "/api/v1/admin/nodes", node_payload)
        assert accepted.status_code == 201, accepted.text
        assert accepted.json()["offer_id"] == offer.json()["id"]
        assert accepted.json()["cpu_cores"] == 32
        assert accepted.json()["ram_gb"] == 128
        assert accepted.json()["storage_gb"] == 1000


def test_invoice_uses_contract_and_separate_customer_charges(database):
    admin_email = f"billing-admin-{uuid4().hex}@example.org"
    customer_email = f"billing-customer-{uuid4().hex}@example.org"
    with Session(bind=database, join_transaction_mode="create_savepoint") as session:
        admin_user = User(email=admin_email, full_name="Billing Admin",
                          password_hash=password_hash.hash("local-billing-password-123"),
                          is_admin=True, system_role="admin")
        customer_user = User(email=customer_email, full_name="Billing Customer",
                             password_hash=password_hash.hash("local-customer-password-123"),
                             system_role="customer")
        organization = Organization(name="Billing Customer GmbH", country="DE", billing_street="Musterstraße 1",
                                    billing_postal_code="10115", billing_city="Berlin")
        session.add_all([admin_user, customer_user, organization])
        session.flush()
        from app.core.models import Membership
        session.add(Membership(user_id=customer_user.id, organization_id=organization.id, role="owner"))
        session.commit()
        organization_id = str(organization.id)
    with TestClient(app, base_url="https://testserver") as admin, TestClient(app, base_url="https://testserver") as customer:
        assert mutation(admin, "/api/v1/auth/login", {
            "email": admin_email, "password": "local-billing-password-123"}).status_code == 200
        assert mutation(customer, "/api/v1/auth/login", {
            "email": customer_email, "password": "local-customer-password-123"}).status_code == 200
        contract = mutation(admin, "/api/v1/admin/contracts", {
            "organization_id": organization_id, "managed_monthly_eur": "1000.00",
            "starts_on": "2026-01-01", "support_scope": "Managed inference operations"})
        assert contract.status_code == 201, contract.text
        overview = customer.get("/api/v1/customer/overview")
        assert overview.status_code == 200, overview.text
        assert overview.json()["monthly_management_fee_eur"] == "1000.00"
        assert overview.json()["estimated_gpu_cost_eur"] is None
        assert overview.json()["usage"]["requests"] is None
        invalid = mutation(admin, "/api/v1/admin/billing", {
            "organization_id": organization_id, "period": "2026-11",
            "additional_eur": "25.00"})
        assert invalid.status_code == 422
        draft = mutation(admin, "/api/v1/admin/billing", {
            "organization_id": organization_id, "period": "2026-11",
            "storage_eur": "100.00", "network_eur": "25.00", "setup_eur": "50.00",
            "additional_eur": "25.00", "additional_description": "Migration assistance"})
        assert draft.status_code == 201, draft.text
        invoice = draft.json()
        assert invoice["contract_id"] == contract.json()["id"]
        assert invoice["total_eur"] == "1200.00"
        assert customer.get("/api/v1/customer/billing").json() == []
        issued = admin.patch(f"/api/v1/admin/billing/{invoice['id']}",
                             json={"status": "issued", "confirm": True}, headers={"x-rhein-request": "web"})
        assert issued.status_code == 200, issued.text
        assert customer.get("/api/v1/customer/billing").json()[0]["total_eur"] == "1200.00"
