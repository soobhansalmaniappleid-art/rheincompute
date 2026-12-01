from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from uuid import uuid4
import logging

from app.core.database import SessionLocal

from app.api.routes import router as application_router
from app.auth.routes import router as auth_router

app = FastAPI(title="RheinCompute Control Plane", version="1.0.0",
              docs_url="/api/docs", redoc_url=None, openapi_url="/api/openapi.json")


@app.middleware("http")
async def mutation_guard(request: Request, call_next):
    request.state.request_id = uuid4().hex
    if request.url.path.startswith("/ai/v1/"):
        # The hosted AI API authenticates with a Bearer key only and never reads cookies,
        # so the browser CSRF header does not apply; bodies are still bounded.
        if request.method == "POST":
            if not request.headers.get("content-type", "").startswith("application/json"):
                return JSONResponse({"error": {"message": "Send application/json", "type": "invalid_request_error"}},
                                    status_code=415)
            body = bytearray()
            async for chunk in request.stream():
                body.extend(chunk)
                if len(body) > 1_048_576:
                    return JSONResponse({"error": {"message": "Request body exceeds 1 MB", "type": "invalid_request_error"}},
                                        status_code=413)
            request._body = bytes(body)
    elif request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        agent_ingest = request.method == "POST" and request.url.path in {
            "/api/v1/agents/telemetry","/api/v1/agent/enroll","/api/v1/agent/telemetry","/api/v1/agent/heartbeat",
            # Stripe cannot send the browser header; its HMAC signature is verified in the route instead.
            "/api/v1/billing/stripe/webhook"}
        if (not agent_ingest and request.headers.get("x-rhein-request") != "web") or not request.headers.get("content-type", "").startswith("application/json"):
            return JSONResponse({"detail": "Invalid request"}, status_code=403)
        if agent_ingest:
            body=bytearray()
            async for chunk in request.stream():
                body.extend(chunk)
                if len(body)>32768:
                    return JSONResponse({"detail":"Agent sample too large"},status_code=413)
            request._body=bytes(body)
    try:
        response = await call_next(request)
    except Exception as error:
        logging.getLogger("rheincompute.api").error("Request %s failed (%s)", request.state.request_id, type(error).__name__)
        response = JSONResponse({"detail":"Service could not complete the request",
            "request_id":request.state.request_id},status_code=500)
    response.headers["X-Request-ID"] = request.state.request_id
    return response


@app.exception_handler(HTTPException)
async def http_error(request: Request, error: HTTPException):
    return JSONResponse({"detail": error.detail, "request_id": getattr(request.state, "request_id", None)},
                        status_code=error.status_code, headers=error.headers)


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, error: RequestValidationError):
    # Pydantic's default error bodies may echo passwords or provider credentials.
    details = [{"loc": item["loc"], "msg": item["msg"], "type": item["type"]} for item in error.errors()]
    return JSONResponse({"detail": details, "request_id": getattr(request.state, "request_id", None)}, status_code=422)


@app.exception_handler(IntegrityError)
async def integrity_error(request: Request, error: IntegrityError):
    return JSONResponse({"detail": "The record conflicts with an existing resource",
                         "request_id": getattr(request.state, "request_id", None)}, status_code=409)


@app.get("/health")
def health():
    with SessionLocal() as db:
        db.execute(text("SELECT 1"))
    return {"status": "ok"}


app.include_router(auth_router, prefix="/api/v1")
app.include_router(application_router, prefix="/api/v1")

from app.ai_api.proxy import router as ai_proxy_router
app.include_router(ai_proxy_router)
