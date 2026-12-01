import httpx
from app.infrastructure.gateway import gateway_request


def verify_inference(node, served_name="customer-model"):
    models = gateway_request(node, "GET", "/v1/models")
    if served_name not in [row.get("id") for row in models.get("data", [])]:
        return False
    answer = gateway_request(node, "POST", "/v1/chat/completions", {
        "model": served_name, "messages": [{"role": "user", "content": "Reply with one word: ready"}], "max_tokens": 4})
    if not answer.get("choices"):
        return False
    public = httpx.get(f"https://{node.api_domain}/v1/models", timeout=10, follow_redirects=False)
    return public.status_code in (401, 403)
