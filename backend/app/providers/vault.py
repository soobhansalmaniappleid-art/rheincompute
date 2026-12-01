import os

from cryptography.fernet import Fernet, InvalidToken
from fastapi import HTTPException


def cipher() -> Fernet:
    key = os.environ.get("PROVIDER_CREDENTIAL_KEY")
    if not key or "replace-with" in key:
        raise HTTPException(409, "Provider credential encryption key is not configured")
    try:
        return Fernet(key.encode())
    except ValueError:
        raise HTTPException(500, "Provider credential encryption key is invalid")


def encrypt(value: str) -> bytes:
    return cipher().encrypt(value.encode())


def decrypt(value: bytes) -> str:
    try:
        return cipher().decrypt(value).decode()
    except InvalidToken:
        raise HTTPException(500, "Provider credential cannot be decrypted")
