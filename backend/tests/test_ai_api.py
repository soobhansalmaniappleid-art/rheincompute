import json
from datetime import date
from decimal import Decimal
from uuid import uuid4

import httpx
import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai_api import proxy, service
from app.compute import credits
from app.core.models import AiUsage, CreditEntry, Organization
from app.main import app
from tests.helpers import patch, post, seed_node

PROMPT = "Bitte fasse den Vertrag von Kunde Müller zusammen."


@pytest.fixture
def provider_api(monkeypatch):
    """A fake OpenAI-compatible provider; records what reached it."""
    monkeypatch.setenv("PROVIDER_CREDENTIAL_KEY", Fernet.generate_key().decode())
    seen = []

    def handler(request: httpx.Request):
        assert request.headers["authorization"] == "Bearer provider-secret-key"
        if request.url.path.endswith("/models"):
            return httpx.Response(200, json={"data": [{"id": "meta-llama/Llama-3.3-70B-Instruct"}]})
        body = json.loads(request.content)
        seen.append(body)
        if body.get("max_tokens") == 999999:
            return httpx.Response(400, json={"error": {"message": "max_tokens exceeds the context window"}})
        if body.get("stream"):
            chunks = [{"id": "c1", "model": body["model"], "choices": [{"delta": {"content": "Hal"}}]},
                      {"id": "c1", "model": body["model"], "choices": [{"delta": {"content": "lo"}}]},
                      {"id": "c1", "model": body["model"], "choices": [], "usage": {"prompt_tokens": 20, "completion_tokens": 2}}]
            text = "".join(f"data: {json.dumps(chunk)}\n\n" for chunk in chunks) + "data: [DONE]\n\n"
            return httpx.Response(200, content=text.encode(), headers={"content-type": "text/event-stream"})
        if request.url.path.endswith("/embeddings"):
            return httpx.Response(200, json={"data": [{"embedding": [0.1, 0.2]}], "model": body["model"],
                                             "usage": {"prompt_tokens": 8, "total_tokens": 8}})
        return httpx.Response(200, json={"id": "x", "model": body["model"], "choices": [
            {"message": {"role": "assistant", "content": "Zusammenfassung"}}],
            "usage": {"prompt_tokens": 1000, "completion_tokens": 500}})

    real = httpx.Client
    monkeypatch.setattr(proxy, "upstream_client", lambda **options: real(transport=httpx.MockTransport(handler), **options))
    return seen


def catalog(admin, stream=False):
    provider = post(admin, "/admin/ai/providers", {"name": "EU Inference " + uuid4().hex[:6], "base_url": "https://api.eu-inference.example/v1",
                                                   "country": "DE", "region": "Frankfurt", "dpa_url": "https://eu-inference.example/dpa"})
    assert provider.status_code == 201, provider.text
    provider = provider.json()
    pid = provider["id"]
    body = {key: provider[key] for key in ("name", "base_url", "country", "region", "dpa_url", "privacy_url")}
    assert patch(admin, f"/admin/ai/providers/{pid}", {**body, "enabled": True}).status_code == 409
    stored = post(admin, f"/admin/ai/providers/{pid}/api-key", {"api_key": "provider-secret-key"}).json()
    assert stored["api_key_stored"] is True and "provider-secret-key" not in json.dumps(stored)
    tested = post(admin, f"/admin/ai/providers/{pid}/test", {})
    assert tested.status_code == 200, tested.text
    assert tested.json()["models"] == ["meta-llama/Llama-3.3-70B-Instruct"]
    assert patch(admin, f"/admin/ai/providers/{pid}", {**body, "enabled": True}).json()["enabled"] is True
    model = {"provider_id": pid, "alias": "llama-3.3-70b-" + uuid4().hex[:4], "upstream_model": "meta-llama/Llama-3.3-70B-Instruct",
             "kind": "chat", "cost_input_eur_per_m": "0.65", "cost_output_eur_per_m": "0.65",
             "price_input_eur_per_m": "0.50", "price_output_eur_per_m": "1.00",
             "price_source_url": "https://eu-inference.example/pricing", "price_checked_on": date.today().isoformat(),
             "stream_usage_verified": stream, "enabled": True}
    assert post(admin, "/admin/ai/models", model).status_code == 422  # price below cost
    created = post(admin, "/admin/ai/models", {**model, "price_input_eur_per_m": "0.80"})
    assert created.status_code == 201, created.text
    embedding = post(admin, "/admin/ai/models", {**model, "price_input_eur_per_m": "0.80",
                                                "alias": "embed-" + uuid4().hex[:4], "kind": "embedding",
                                                "upstream_model": "BAAI/bge-m3", "stream_usage_verified": True})
    assert embedding.status_code == 201 and embedding.json()["streaming"] is False
    return created.json(), embedding.json(), pid


def customer(database, client, enabled=True, credit="10"):
    organization_id, _, _ = seed_node(database, client)
    with Session(bind=database, join_transaction_mode="create_savepoint") as db:
        db.get(Organization, organization_id).compute_enabled = enabled
        if credit:
            credits.post(db, organization_id, Decimal(credit), "topup", "bank-" + uuid4().hex)
        db.commit()
    return organization_id


def project_key(client, organization_id, **extra):
    project = post(client, "/customer/ai/projects", {"organization_id": str(organization_id), "name": "Kunde Müller GmbH", **extra})
    assert project.status_code == 201, project.text
    key = post(client, f"/customer/ai/projects/{project.json()['id']}/keys", {"label": "Website-Chat"})
    assert key.status_code == 201, key.text
    assert key.json()["base_url"].endswith("/ai/v1") and key.json()["secret"].startswith("rc-")
    return project.json()["id"], key.json()["secret"]


def chat(client, secret, model, **extra):
    # Deliberately without the portal's CSRF header: API clients never send it.
    return client.post("/ai/v1/chat/completions", headers={"authorization": f"Bearer {secret}"},
                       json={"model": model, "messages": [{"role": "user", "content": PROMPT}], **extra})


def test_chat_is_forwarded_priced_and_settled_without_storing_the_prompt(database, administrator, provider_api):
    admin, _ = administrator
    model, embedding, _ = catalog(admin)
    with TestClient(app, base_url="https://testserver") as client, TestClient(app, base_url="https://testserver") as other:
        organization_id = customer(database, client)
        project_id, secret = project_key(client, organization_id)
        answer = chat(client, secret, model["alias"])
        assert answer.status_code == 200, answer.text
        assert answer.json()["model"] == model["alias"] and answer.json()["choices"][0]["message"]["content"] == "Zusammenfassung"
        assert provider_api[-1]["model"] == "meta-llama/Llama-3.3-70B-Instruct"
        embedded = client.post("/ai/v1/embeddings", headers={"authorization": f"Bearer {secret}"},
                               json={"model": embedding["alias"], "input": ["Vertrag"]})
        assert embedded.status_code == 200 and embedded.json()["model"] == embedding["alias"]
        listed = client.get("/ai/v1/models", headers={"authorization": f"Bearer {secret}"}).json()
        assert {item["id"] for item in listed["data"]} >= {model["alias"], embedding["alias"]}

        # 1000 in × €0.80/M + 500 out × €1.00/M = €0.0013; embeddings 8 × €0.80/M.
        period = date.today().strftime("%Y-%m")
        detail = client.get(f"/api/v1/customer/ai/projects/{project_id}?period={period}").json()
        assert detail["usage"]["total"]["requests"] == 2 and detail["usage"]["total"]["input_tokens"] == 1008
        assert detail["usage"]["total"]["price_eur"] == "0.0013"
        assert [row["label"] for row in detail["usage"]["by_model"]] == sorted([model["alias"], embedding["alias"]])
        assert detail["keys"][0]["last_used_at"] is not None and "secret" not in detail["keys"][0]
        csv_text = client.get(f"/api/v1/customer/ai/projects/{project_id}/usage.csv?period={period}").text
        assert "Kunde Müller GmbH,total,,2,1008,500,0.0013,0" in csv_text

        with Session(bind=database, join_transaction_mode="create_savepoint") as db:
            rows = list(db.scalars(select(AiUsage).where(AiUsage.project_id == project_id)))
            assert PROMPT not in json.dumps([{c.name: str(getattr(r, c.name)) for c in AiUsage.__table__.columns} for r in rows])
            assert service.settle(db)
            entry = db.scalar(select(CreditEntry).where(CreditEntry.organization_id == organization_id,
                                                        CreditEntry.kind == "usage"))
            assert entry.amount_eur == Decimal("-0.0013")
            assert all(row.settled_at for row in db.scalars(select(AiUsage).where(AiUsage.project_id == project_id)))
            assert service.settle(db) == []

        admin_rows = admin.get(f"/api/v1/admin/ai/usage?period={period}").json()
        mine = next(row for row in admin_rows if row["organization_id"] == str(organization_id))
        assert Decimal(mine["margin_eur"]) == Decimal(mine["price_eur"]) - Decimal(mine["cost_eur"])

        # Another customer sees neither the project nor its report.
        customer(database, other)
        assert other.get(f"/api/v1/customer/ai/projects/{project_id}?period={period}").status_code == 404
        assert other.get("/api/v1/customer/ai/projects").json() == []


def test_keys_credit_budget_and_rate_limits_are_enforced(database, administrator, provider_api):
    admin, _ = administrator
    model, _, _ = catalog(admin)
    with TestClient(app, base_url="https://testserver") as client:
        organization_id = customer(database, client, enabled=False, credit=None)
        project_id, secret = project_key(client, organization_id, rpm_limit=2)
        assert chat(client, "rc-wrong", model["alias"]).status_code == 401
        assert chat(client, secret, model["alias"]).status_code == 403  # not reviewed yet
        with Session(bind=database, join_transaction_mode="create_savepoint") as db:
            db.get(Organization, organization_id).compute_enabled = True
            db.commit()
        refused = chat(client, secret, model["alias"])
        assert refused.status_code == 402 and refused.json()["error"]["code"] == "insufficient_quota"
        with Session(bind=database, join_transaction_mode="create_savepoint") as db:
            credits.post(db, organization_id, Decimal("5"), "topup", "bank-" + uuid4().hex)
            db.commit()
        assert chat(client, secret, "no-such-model").status_code == 404
        assert chat(client, secret, model["alias"], stream=True).status_code == 400  # usage not verified for streams
        upstream = chat(client, secret, model["alias"], max_tokens=999999)
        assert upstream.status_code == 400 and "context window" in upstream.json()["error"]["message"]
        # Only forwarded requests count toward the limit: the provider error above and this answer.
        assert chat(client, secret, model["alias"]).status_code == 200
        limited = chat(client, secret, model["alias"])
        assert limited.status_code == 429 and limited.headers["retry-after"] == "30"

        # A budget that is already used up stops the project; raising it lets traffic through again.
        body = {"name": "Kunde Müller GmbH", "rpm_limit": 100, "monthly_budget_eur": "0.01"}
        assert patch(client, f"/customer/ai/projects/{project_id}", body).status_code == 200
        with Session(bind=database, join_transaction_mode="create_savepoint") as db:
            row = db.scalar(select(AiUsage).where(AiUsage.project_id == project_id))
            row.price_eur = Decimal("0.02")
            db.commit()
        assert chat(client, secret, model["alias"]).json()["error"]["code"] == "budget_exceeded"
        assert patch(client, f"/customer/ai/projects/{project_id}", {**body, "monthly_budget_eur": "50"}).status_code == 200
        assert chat(client, secret, model["alias"]).status_code == 200

        key_id = client.get(f"/api/v1/customer/ai/projects/{project_id}?period={date.today():%Y-%m}").json()["keys"][0]["id"]
        assert post(client, f"/customer/ai/keys/{key_id}/revoke", {}).json()["revoked_at"]
        assert chat(client, secret, model["alias"]).status_code == 401
        _, second = project_key(client, organization_id)
        archived = post(client, f"/customer/ai/projects/{project_id}/archive", {})
        assert archived.json()["archived_at"] and archived.json()["active_keys"] == 0
        assert chat(client, second, model["alias"]).status_code == 200  # other projects keep working


def test_streams_relay_chunks_and_bill_the_final_usage(database, administrator, provider_api):
    admin, _ = administrator
    model, _, _ = catalog(admin, stream=True)
    with TestClient(app, base_url="https://testserver") as client:
        organization_id = customer(database, client)
        project_id, secret = project_key(client, organization_id)
        with client.stream("POST", "/ai/v1/chat/completions", headers={"authorization": f"Bearer {secret}"},
                           json={"model": model["alias"], "stream": True, "messages": [{"role": "user", "content": PROMPT}]}) as response:
            assert response.status_code == 200
            text = "".join(response.iter_text())
        assert provider_api[-1]["stream_options"] == {"include_usage": True}
        assert '"content":"Hal"' in text and "data: [DONE]" in text
        assert "meta-llama" not in text and model["alias"] in text
        detail = client.get(f"/api/v1/customer/ai/projects/{project_id}?period={date.today():%Y-%m}").json()
        assert (detail["usage"]["total"]["input_tokens"], detail["usage"]["total"]["output_tokens"]) == (20, 2)


def test_data_processing_overview_names_every_place_requests_pass(database, administrator, provider_api):
    admin, _ = administrator
    model, _, provider_id = catalog(admin)
    with TestClient(app, base_url="https://testserver") as client:
        organization_id = customer(database, client)
        project_id, secret = project_key(client, organization_id)
        assert chat(client, secret, model["alias"]).status_code == 200
        overview = client.get(f"/api/v1/customer/ai/projects/{project_id}/data-processing").json()
        assert overview["control_plane"]["country"] == "DE"
        used = [item for item in overview["providers"] if item["used_last_90_days"]]
        assert used and used[0]["country"] == "DE" and used[0]["dpa_url"] == "https://eu-inference.example/dpa"
        assert "Prompts and messages" in overview["not_stored"]
        public = client.get("/api/v1/public/ai-models").json()
        listed = next(item for item in public["models"] if item["alias"] == model["alias"])
        assert listed["price_input_eur_per_m"] == "0.8000" and "cost_input_eur_per_m" not in listed
