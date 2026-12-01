import hashlib
import os
from pathlib import Path
from uuid import UUID

import httpx
from dotenv import dotenv_values
from fastapi import HTTPException

from app.core.models import GpuNode

SECRET_ROOT = Path(os.environ.get("GPU_NODE_SECRETS_DIR", "/run/rheincompute/gpu-nodes"))


def node_secrets(node_id: UUID) -> dict[str, str]:
    path = SECRET_ROOT / f"{node_id}.env"
    if not path.is_file():
        raise HTTPException(409, "GPU node secrets are not installed on the management server")
    values = dotenv_values(path)
    master = values.get("LITELLM_MASTER_KEY")
    if not master or not str(master).startswith("sk-"):
        raise HTTPException(409, "GPU gateway master key is unavailable")
    return {key: str(value) for key, value in values.items() if value is not None}


def gateway_url(node: GpuNode) -> str:
    if not node.private_address:
        raise HTTPException(409, "GPU node private address is not configured")
    return f"http://{node.private_address}:4000"


def gateway_request(node: GpuNode, method: str, path: str, payload: dict | None = None, params: dict | None = None):
    secrets = node_secrets(node.id)
    try:
        with httpx.Client(timeout=25) as client:
            response = client.request(method, gateway_url(node) + path, json=payload, params=params,
                                      headers={"Authorization": f"Bearer {secrets['LITELLM_MASTER_KEY']}"})
            response.raise_for_status()
            return response.json()
    except (httpx.HTTPError, ValueError):
        raise HTTPException(502, "Private GPU gateway did not complete the request")


def hash_key(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()
