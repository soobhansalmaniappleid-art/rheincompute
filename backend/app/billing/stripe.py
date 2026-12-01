"""Stripe Checkout for prepaid credit. Credit is booked only from signed webhook events."""
import hashlib
import hmac
import time
from decimal import Decimal
from uuid import UUID, uuid4

import httpx
from fastapi import HTTPException

from app.compute import credits, notices
from app.core.config import settings
from app.core.models import Organization

API = "https://api.stripe.com/v1"
TOPUP_AMOUNTS_EUR = (25, 50, 100, 250, 500)
SIGNATURE_TOLERANCE_SECONDS = 300


def enabled():
    return bool(settings.stripe_secret_key and settings.stripe_webhook_secret)


def create_checkout(organization_id, email, amount_eur):
    if not enabled():
        raise HTTPException(503, "Card top-up is not active yet")
    if amount_eur not in TOPUP_AMOUNTS_EUR:
        raise HTTPException(422, "Unsupported top-up amount")
    base = settings.public_base_url.rstrip("/")
    form = {
        "mode": "payment",
        "success_url": f"{base}/dashboard/credits?topup=success",
        "cancel_url": f"{base}/dashboard/credits?topup=cancelled",
        "customer_email": email,
        "client_reference_id": str(organization_id),
        "metadata[organization_id]": str(organization_id),
        "payment_intent_data[metadata][organization_id]": str(organization_id),
        "line_items[0][quantity]": "1",
        "line_items[0][price_data][currency]": "eur",
        "line_items[0][price_data][unit_amount]": str(amount_eur * 100),
        "line_items[0][price_data][product_data][name]": "RheinCompute prepaid credit",
    }
    try:
        response = httpx.post(f"{API}/checkout/sessions", data=form, auth=(settings.stripe_secret_key, ""),
                              headers={"Idempotency-Key": str(uuid4())}, timeout=20)
    except httpx.HTTPError:
        raise HTTPException(502, "The payment provider could not be reached")
    if response.status_code != 200:
        raise HTTPException(502, "The payment provider rejected the checkout request")
    return response.json()["url"]


def verify_signature(payload: bytes, header: str | None, secret: str, now=None):
    """Stripe signs `{timestamp}.{payload}` with HMAC-SHA256; reject stale or unsigned events."""
    parts = [item.split("=", 1) for item in (header or "").split(",") if "=" in item]
    timestamps = [value for key, value in parts if key == "t"]
    signatures = [value for key, value in parts if key == "v1"]
    if not timestamps or not signatures or not timestamps[0].isdigit():
        raise HTTPException(400, "Invalid signature")
    if abs((now or time.time()) - int(timestamps[0])) > SIGNATURE_TOLERANCE_SECONDS:
        raise HTTPException(400, "Stale signature")
    expected = hmac.new(secret.encode(), timestamps[0].encode() + b"." + payload, hashlib.sha256).hexdigest()
    if not any(hmac.compare_digest(expected, value) for value in signatures):
        raise HTTPException(400, "Invalid signature")


def handle_event(db, event):
    """Books paid Checkout Sessions once, using Stripe's own paid amount and currency."""
    if event.get("type") not in ("checkout.session.completed", "checkout.session.async_payment_succeeded"):
        return False
    session = event.get("data", {}).get("object", {})
    if session.get("payment_status") != "paid" or session.get("currency") != "eur":
        return False
    try:
        organization_id = UUID((session.get("metadata") or {}).get("organization_id", ""))
    except ValueError:
        return False
    if db.get(Organization, organization_id) is None:
        return False
    amount = Decimal(session["amount_total"]) / 100
    booked = credits.post(db, organization_id, amount, "topup", f"stripe:{session['id']}", "Card top-up via Stripe")
    if booked:
        notices.topup_confirmed(db, organization_id, amount)
    db.commit()
    return booked
