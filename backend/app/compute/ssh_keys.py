"""Validation for customer SSH public keys; private keys and weak RSA keys are rejected."""
import base64
import binascii
import hashlib

from fastapi import HTTPException

KEY_TYPES = {"ssh-ed25519", "ecdsa-sha2-nistp256", "ecdsa-sha2-nistp384", "ecdsa-sha2-nistp521", "ssh-rsa"}
MIN_RSA_BITS = 2048
MAX_KEYS_PER_ORGANIZATION = 20


def _fields(blob):
    """Splits the SSH wire format into its length-prefixed fields."""
    fields, offset = [], 0
    while offset < len(blob):
        if offset + 4 > len(blob):
            raise ValueError("truncated")
        size = int.from_bytes(blob[offset:offset + 4], "big")
        fields.append(blob[offset + 4:offset + 4 + size])
        offset += 4 + size
    if offset != len(blob):
        raise ValueError("truncated")
    return fields


def parse(text):
    """Returns (normalized key without comment, SHA256 fingerprint) or raises 422."""
    if "PRIVATE KEY" in text:
        raise HTTPException(422, "This is a private key. Paste the public key (the .pub file) instead")
    parts = text.strip().split()
    if len(parts) < 2 or parts[0] not in KEY_TYPES:
        raise HTTPException(422, "Use an ssh-ed25519, ecdsa or ssh-rsa public key")
    try:
        blob = base64.b64decode(parts[1], validate=True)
        fields = _fields(blob)
    except (binascii.Error, ValueError):
        raise HTTPException(422, "The public key is not valid")
    if not fields or fields[0].decode(errors="replace") != parts[0]:
        raise HTTPException(422, "The public key is not valid")
    if parts[0] == "ssh-rsa" and (len(fields) < 3 or len(fields[2].lstrip(b"\0")) * 8 < MIN_RSA_BITS):
        raise HTTPException(422, f"RSA keys must have at least {MIN_RSA_BITS} bits; ssh-ed25519 is recommended")
    fingerprint = "SHA256:" + base64.b64encode(hashlib.sha256(blob).digest()).decode().rstrip("=")
    return f"{parts[0]} {parts[1]}", fingerprint


def view(item):
    return {"id": str(item.id), "organization_id": str(item.organization_id), "name": item.name,
            "fingerprint": item.fingerprint, "key_type": item.public_key.split()[0],
            "created_at": item.created_at.isoformat()}
