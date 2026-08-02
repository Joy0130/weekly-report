"""
Access Token 驗證 - 統一用 Keycloak userinfo 端點

設計原則：
- 不用 JWKS 驗簽 (少一個複雜依賴)
- 呼叫 userinfo 端點：token 有效才會回 200
- 60 秒 token → userinfo 快取，避免每個 API 都打 Keycloak
- 若 Keycloak 不可達，會回 502 (讓前端知道是伺服器問題非權限問題)
"""
import time
import hashlib
from typing import Optional
import httpx
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.config import settings
from app.local_auth import verify_local_token

security = HTTPBearer(auto_error=False)



class UserInfoCache:
    """
    Token → userinfo 快取
    - 用 SHA-256 作 key，避免記憶體存 raw token
    - 預設 60 秒 TTL (足夠幾百個 API call 用同一份快取)
    - 超過 500 個項目自動清空 (簡易 GC)
    """
    def __init__(self, ttl: int = 60, max_size: int = 500):
        self._cache: dict[str, tuple[float, dict]] = {}
        self._ttl = ttl
        self._max_size = max_size

    def _key(self, token: str) -> str:
        return hashlib.sha256(token.encode()).hexdigest()

    def get(self, token: str) -> Optional[dict]:
        k = self._key(token)
        entry = self._cache.get(k)
        if not entry:
            return None
        ts, data = entry
        if time.time() - ts > self._ttl:
            self._cache.pop(k, None)
            return None
        return data

    def set(self, token: str, data: dict):
        if len(self._cache) >= self._max_size:
            self._cache.clear()
        self._cache[self._key(token)] = (time.time(), data)

    def clear(self):
        self._cache.clear()


userinfo_cache = UserInfoCache(ttl=60)


async def verify_token(token: str) -> dict:
    """
    驗證 access_token 並回傳 userinfo dict
    - 支援本地簽發 Token (Local Admin)
    - 快取命中直接返回
    - 未命中呼叫 Keycloak userinfo，快取結果
    """
    local_user = verify_local_token(token)
    if local_user:
        return local_user

    cached = userinfo_cache.get(token)

    if cached:
        return cached

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(
                settings.keycloak_userinfo_url,
                headers={"Authorization": f"Bearer {token}"},
            )
    except httpx.HTTPError as e:
        # 網路錯誤：Keycloak 掛了或連不到
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"驗證伺服器連線失敗: {e.__class__.__name__}",
        )

    if resp.status_code == 401:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token 已失效，請重新登入",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if resp.status_code != 200:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Token 驗證失敗 ({resp.status_code})",
        )

    userinfo = resp.json()
    userinfo_cache.set(token, userinfo)
    return userinfo


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> dict:
    """
    FastAPI 依賴：從 Authorization Bearer 取得使用者
    回傳 dict：sub, preferred_username, name, email, groups
    """
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="未提供 Authorization",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return await verify_token(credentials.credentials)
