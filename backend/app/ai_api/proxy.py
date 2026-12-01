"""OpenAI-compatible endpoints at /ai/v1 that forward to the provider behind a model alias.

Authentication is the project key only (no cookies), so the browser CSRF guard does not apply.
Requests and responses pass through in memory; only token counts and timings are recorded.
"""
import json
import logging
import time
from datetime import timedelta

import httpx
from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse, StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.ai_api import service
from app.core.database import get_db
from app.core.models import AiKey, AiModel, AiProject, AiProvider, AiUsage, Organization, now

router = APIRouter(prefix="/ai/v1", tags=["hosted AI API"])
logger = logging.getLogger("rheincompute.ai_api")
MAX_RESPONSE_BYTES = 8 * 1024 * 1024
MAX_EMBEDDING_INPUTS = 256
ENDPOINTS = {"chat/completions": "chat", "embeddings": "embedding"}


def upstream_client(**options):
    """The HTTP client for provider calls; tests replace it with a fake provider."""
    return httpx.Client(trust_env=False, follow_redirects=False, **options)


def error(status, message, kind="invalid_request_error", code=None, headers=None):
    return JSONResponse({"error": {"message": message, "type": kind, "code": code}}, status_code=status, headers=headers)


class Rejected(Exception):
    def __init__(self, response):
        self.response = response


def authenticate(db, request):
    header = request.headers.get("authorization", "")
    secret = header[7:].strip() if header.lower().startswith("bearer ") else ""
    if not secret.startswith(service.KEY_PREFIX) or len(secret) > 200:
        raise Rejected(error(401, "Provide a RheinCompute API key as a Bearer token", "authentication_error", "invalid_api_key"))
    key = db.scalar(select(AiKey).where(AiKey.key_hash == service.hash_secret(secret), AiKey.revoked_at.is_(None)))
    project = db.get(AiProject, key.project_id) if key else None
    organization = db.get(Organization, key.organization_id) if key else None
    if key is None or project is None or project.archived_at or organization is None:
        raise Rejected(error(401, "This API key is not valid", "authentication_error", "invalid_api_key"))
    if organization.status != "active" or not organization.compute_enabled:
        raise Rejected(error(403, "The AI API is not enabled for this organization yet", "permission_error"))
    return key, project, organization


def admit(db, key, project, organization):
    """Rate limit per key, monthly project budget and prepaid credit, in that order."""
    recent = db.scalar(select(func.count(AiUsage.id)).where(AiUsage.key_id == key.id,
                                                            AiUsage.created_at >= now() - timedelta(seconds=60)))
    if recent >= project.rpm_limit:
        raise Rejected(error(429, "Rate limit reached for this project", "rate_limit_error", "rate_limit_exceeded",
                             {"Retry-After": "30"}))
    if project.monthly_budget_eur is not None and service.project_month_spend(db, project.id) >= project.monthly_budget_eur:
        raise Rejected(error(429, "The monthly budget of this project is used up", "insufficient_quota", "budget_exceeded"))
    if service.available_credit(db, organization.id) <= 0:
        raise Rejected(error(402, "Prepaid credit is used up; top up in the portal", "insufficient_quota", "insufficient_quota"))


def resolve_model(db, alias, kind):
    row = db.execute(select(AiModel, AiProvider).join(AiProvider, AiProvider.id == AiModel.provider_id).where(
        AiModel.alias == alias, AiModel.enabled.is_(True), AiProvider.enabled.is_(True))).first()
    if row is None or row[0].kind != kind:
        raise Rejected(error(404, f"The model '{alias}' is not available for this endpoint", code="model_not_found"))
    return row


def record_usage(db, key, project, model, provider, endpoint, status, usage, started):
    input_tokens = output_tokens = 0
    missing = status == 200 and not isinstance(usage, dict)
    if isinstance(usage, dict):
        input_tokens = max(int(usage.get("prompt_tokens") or 0), 0)
        output_tokens = max(int(usage.get("completion_tokens") or 0), 0)
    cost, price = service.amounts(model, input_tokens, output_tokens)
    db.add(AiUsage(organization_id=key.organization_id, project_id=project.id, key_id=key.id, model_id=model.id,
                   provider_id=provider.id, endpoint=endpoint, status_code=status, input_tokens=input_tokens,
                   output_tokens=output_tokens, usage_missing=missing, cost_eur=cost, price_eur=price,
                   latency_ms=int((time.monotonic() - started) * 1000)))
    key.last_used_at = now()
    db.commit()
    if missing:
        logger.warning("Provider %s returned no token usage for model %s", provider.name, model.alias)


def upstream_error(response):
    """Pass the provider's error message on (it explains context limits etc.), never its credentials."""
    if response.status_code in (401, 403):
        logger.error("Provider rejected the stored API key (HTTP %s)", response.status_code)
        return error(502, "The model provider is temporarily unavailable", "api_error")
    message = "The model provider rejected the request"
    try:
        detail = json.loads(response.read()[:65536]).get("error")
        candidate = detail.get("message") if isinstance(detail, dict) else detail
        if isinstance(candidate, str) and candidate.strip():
            message = candidate.strip()[:500]
    except (ValueError, AttributeError, httpx.HTTPError):
        pass
    status = response.status_code if 400 <= response.status_code < 500 else 502
    return error(status, message, "upstream_error")


def session_factory(request):
    """The streaming generator outlives the request-scoped session, so it opens its own (test-aware)."""
    provider = request.app.dependency_overrides.get(get_db, get_db)

    def open_session():
        generator = provider()
        return next(generator), generator
    return open_session


@router.get("/models")
def list_models(request: Request, db: Session = Depends(get_db)):
    try:
        authenticate(db, request)
    except Rejected as rejected:
        return rejected.response
    created = int(time.time())
    return {"object": "list", "data": [{"id": item["alias"], "object": "model", "created": created,
                                        "owned_by": "rheincompute"} for item in service.customer_models(db)]}


@router.post("/{endpoint:path}")
async def forward(endpoint: str, request: Request, db: Session = Depends(get_db)):
    # Upstream calls and the database are blocking; keep them off the event loop.
    raw = await request.body()
    return await run_in_threadpool(handle, endpoint, raw, request, db)


def handle(endpoint, raw, request, db):
    if endpoint not in ENDPOINTS:
        return error(404, "Unknown endpoint")
    try:
        payload = json.loads(raw)
    except ValueError:
        return error(400, "The request body must be JSON")
    if not isinstance(payload, dict) or not isinstance(payload.get("model"), str):
        return error(400, "Name a model")
    try:
        key, project, organization = authenticate(db, request)
        model, provider = resolve_model(db, payload["model"], ENDPOINTS[endpoint])
        stream = payload.get("stream") is True
        if stream and not model.stream_usage_verified:
            raise Rejected(error(400, "Streaming is not available for this model yet; send stream: false"))
        if endpoint == "embeddings" and isinstance(payload.get("input"), list) and len(payload["input"]) > MAX_EMBEDDING_INPUTS:
            raise Rejected(error(400, f"At most {MAX_EMBEDDING_INPUTS} inputs per embeddings request"))
        admit(db, key, project, organization)
        secret = service.provider_secret(provider)
    except Rejected as rejected:
        return rejected.response
    ids, alias, url = (key.id, project.id, model.id, provider.id), model.alias, f"{provider.base_url}/{endpoint}"
    payload["model"] = model.upstream_model
    if stream:
        payload["stream_options"] = {"include_usage": True}
    # End the read transaction: the provider call can take minutes and must not hold it open.
    db.commit()
    started = time.monotonic()
    client = upstream_client(timeout=httpx.Timeout(180, connect=5))
    try:
        response = client.send(client.build_request(
            "POST", url, json=payload,
            headers={"Authorization": "Bearer " + secret, "Accept": "text/event-stream" if stream else "application/json"}),
            stream=True)
    except httpx.HTTPError:
        client.close()
        record_usage(db, key, project, model, provider, endpoint, 504, None, started)
        return error(504, "The model provider did not answer in time", "api_error")
    if response.status_code != 200:
        try:
            failure = upstream_error(response)
        finally:
            response.close(); client.close()
        record_usage(db, key, project, model, provider, endpoint, response.status_code, None, started)
        return failure
    if stream:
        return StreamingResponse(relay(response, client, session_factory(request), ids, alias, endpoint, started),
                                 media_type="text/event-stream", headers={"Cache-Control": "no-cache"})
    try:
        body = bytearray()
        for chunk in response.iter_bytes():
            body.extend(chunk)
            if len(body) > MAX_RESPONSE_BYTES:
                raise ValueError("too large")
        result = json.loads(body)
        if not isinstance(result, dict):
            raise ValueError("not an object")
    except (ValueError, httpx.HTTPError):
        record_usage(db, key, project, model, provider, endpoint, 502, None, started)
        return error(502, "The model provider returned an unusable response", "api_error")
    finally:
        response.close(); client.close()
    record_usage(db, key, project, model, provider, endpoint, 200, result.get("usage"), started)
    result["model"] = alias
    return JSONResponse(result)


def relay(response, client, open_session, ids, alias, endpoint, started):
    """Forwards server-sent events, renaming the model and keeping the final usage chunk."""
    usage = None
    status = 200
    try:
        for line in response.iter_lines():
            if line.startswith("data: ") and line != "data: [DONE]":
                try:
                    chunk = json.loads(line[6:])
                    if isinstance(chunk, dict):
                        if isinstance(chunk.get("usage"), dict):
                            usage = chunk["usage"]
                        if "model" in chunk:
                            chunk["model"] = alias
                        line = "data: " + json.dumps(chunk, separators=(",", ":"))
                except ValueError:
                    pass
            yield line + "\n"
    except httpx.HTTPError:
        status = 502
    finally:
        response.close()
        client.close()
        db, generator = open_session()
        try:
            key, project, model, provider = (db.get(AiKey, ids[0]), db.get(AiProject, ids[1]),
                                             db.get(AiModel, ids[2]), db.get(AiProvider, ids[3]))
            record_usage(db, key, project, model, provider, endpoint, status, usage, started)
        except Exception:
            # The answer was already delivered; losing the record must be visible to operators.
            logger.exception("Could not record usage of a streamed answer for key %s", ids[0])
        finally:
            generator.close()
