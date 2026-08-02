"""
本地管理者認證與 Token 簽署/驗證模組
"""
import hmac
import hashlib
import json
import base64
import time
from typing import Optional
from app.config import settings


def create_local_token(data: dict, expires_in: int = 86400) -> str:
    """簽發本地 HMAC-SHA256 Token"""
    payload = data.copy()
    payload["exp"] = int(time.time()) + expires_in
    payload_json = json.dumps(payload, ensure_ascii=False)
    payload_b64 = base64.urlsafe_b64encode(payload_json.encode("utf-8")).decode("utf-8").rstrip("=")
    sig = hmac.new(
        settings.SECRET_KEY.encode("utf-8"),
        payload_b64.encode("utf-8"),
        hashlib.sha256
    ).hexdigest()
    return f"local.{payload_b64}.{sig}"


def verify_local_token(token: str) -> Optional[dict]:
    """驗證本地 Token 是否有效，有效則返回 payload"""
    if not token or not token.startswith("local."):
        return None
    parts = token.split(".")
    if len(parts) != 3:
        return None
    _, payload_b64, sig = parts

    expected_sig = hmac.new(
        settings.SECRET_KEY.encode("utf-8"),
        payload_b64.encode("utf-8"),
        hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(sig, expected_sig):
        return None

    try:
        padded_b64 = payload_b64 + "=" * (-len(payload_b64) % 4)
        payload_json = base64.urlsafe_b64decode(padded_b64.encode("utf-8")).decode("utf-8")
        payload = json.loads(payload_json)

        if payload.get("exp") and time.time() > payload["exp"]:
            return None
        return payload
    except Exception:
        return None
