"""
Keycloak OAuth2 認證 (ROPC + userinfo)

流程：
1. POST /realms/staff/protocol/openid-connect/token
   grant_type=password → 取得 access_token / refresh_token
2. GET  /realms/staff/protocol/openid-connect/userinfo
   Bearer access_token → 取得 preferred_username, name
3. 回傳給前端
"""
import httpx
from fastapi import APIRouter, HTTPException, status, Depends

from app.config import settings
from app.schemas import LoginRequest, LoginResponse, RefreshRequest, TokenResponse, UserInfo
from app.security import get_current_user

router = APIRouter(prefix="/api/auth", tags=["auth"])

# 統一 timeout
KEYCLOAK_TIMEOUT = 15.0


def _safe_json(resp: httpx.Response) -> dict:
    try:
        return resp.json()
    except Exception:
        return {"error_description": (resp.text or "")[:200]}


async def _post_token(data: dict) -> dict:
    """統一 POST token 端點，處理連線 / HTTP 錯誤"""
    try:
        async with httpx.AsyncClient(timeout=KEYCLOAK_TIMEOUT) as client:
            resp = await client.post(
                settings.keycloak_token_url,
                data=data,
                headers={"Content-Type": "application/x-www-form-urlencoded"},
            )
    except httpx.HTTPError as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"無法連接驗證伺服器: {e.__class__.__name__}",
        )

    if resp.status_code != 200:
        err = _safe_json(resp)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=err.get("error_description") or err.get("error") or "驗證失敗",
        )
    return resp.json()


async def _fetch_userinfo(access_token: str) -> dict:
    """呼叫 userinfo 端點取得使用者資訊"""
    try:
        async with httpx.AsyncClient(timeout=KEYCLOAK_TIMEOUT) as client:
            resp = await client.get(
                settings.keycloak_userinfo_url,
                headers={"Authorization": f"Bearer {access_token}"},
            )
    except httpx.HTTPError as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"無法取得使用者資訊: {e.__class__.__name__}",
        )

    if resp.status_code != 200:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="使用者資訊取得失敗",
        )
    return resp.json()


@router.post("/login", response_model=LoginResponse)
async def login(body: LoginRequest):
    """
    Keycloak ROPC 登入
    Step 1: POST token 端點
    Step 2: GET userinfo 取得 preferred_username / name
    """
    tokens = await _post_token({
        "grant_type": "password",
        "client_id": settings.KEYCLOAK_CLIENT_ID,
        "client_secret": settings.KEYCLOAK_CLIENT_SECRET,
        "username": body.username,
        "password": body.password,
        "scope": settings.KEYCLOAK_SCOPE,
    })

    userinfo = await _fetch_userinfo(tokens["access_token"])

    return LoginResponse(
        access_token=tokens["access_token"],
        refresh_token=tokens.get("refresh_token", ""),
        expires_in=tokens.get("expires_in", 1800),
        refresh_expires_in=tokens.get("refresh_expires_in", 0),
        token_type=tokens.get("token_type", "Bearer"),
        user=UserInfo(
            sub=userinfo.get("sub", ""),
            preferred_username=userinfo.get("preferred_username", ""),
            name=userinfo.get("name", ""),
            email=userinfo.get("email"),
            groups=userinfo.get("groups", []),
        ),
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh(body: RefreshRequest):
    """用 refresh_token 換新 access_token，讓前端可以在不重新登入的情況下延續 session"""
    tokens = await _post_token({
        "grant_type": "refresh_token",
        "client_id": settings.KEYCLOAK_CLIENT_ID,
        "client_secret": settings.KEYCLOAK_CLIENT_SECRET,
        "refresh_token": body.refresh_token,
    })
    return TokenResponse(
        access_token=tokens["access_token"],
        refresh_token=tokens.get("refresh_token", body.refresh_token),
        expires_in=tokens.get("expires_in", 1800),
        refresh_expires_in=tokens.get("refresh_expires_in", 0),
        token_type=tokens.get("token_type", "Bearer"),
    )


@router.get("/me", response_model=UserInfo)
async def me(user: dict = Depends(get_current_user)):
    """從當前 token 反查使用者資訊"""
    return UserInfo(
        sub=user.get("sub", ""),
        preferred_username=user.get("preferred_username", ""),
        name=user.get("name", ""),
        email=user.get("email"),
        groups=user.get("groups", []),
    )
