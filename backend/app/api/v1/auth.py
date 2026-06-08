import secrets
from datetime import UTC, datetime
from urllib.parse import urlencode

from fastapi import APIRouter, Cookie, Depends, HTTPException, Query, Response
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import verify_csrf
from app.core.config import settings
from app.core.redis import get_redis
from app.core.security import create_access_token, hash_token, new_csrf_token
from app.db.session import get_db
from app.models.entities import RefreshToken
from app.schemas.common import Message, TokenResponse
from app.services.auth import (
    exchange_google_code,
    issue_refresh_token,
    rotate_refresh_token,
    upsert_google_user,
)

router = APIRouter(prefix="/auth", tags=["authentication"])


def set_auth_cookies(response: Response, refresh_token: str, csrf: str) -> None:
    common = {
        "secure": settings.cookie_secure,
        "samesite": "lax",
        "max_age": settings.refresh_token_ttl_days * 86400,
    }
    response.set_cookie(
        "examvault_refresh", refresh_token, httponly=True, path="/api/v1/auth", **common
    )
    response.set_cookie("examvault_csrf", csrf, httponly=False, path="/api/v1", **common)


@router.get("/csrf")
async def csrf_token(response: Response) -> dict[str, str]:
    token = new_csrf_token()
    response.set_cookie(
        "examvault_csrf",
        token,
        httponly=False,
        secure=settings.cookie_secure,
        samesite="lax",
        path="/api/v1",
        max_age=3600,
    )
    return {"csrf_token": token}


@router.get("/google/login")
async def google_login(response: Response) -> dict[str, str]:
    if not settings.google_client_id:
        raise HTTPException(status_code=503, detail="Google OAuth is not configured")
    state = secrets.token_urlsafe(32)
    await get_redis().setex(f"oauth:{state}", 600, "1")
    response.set_cookie(
        "examvault_oauth_state",
        state,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        path="/api/v1/auth/google/callback",
        max_age=600,
    )
    query = urlencode(
        {
            "client_id": settings.google_client_id,
            "redirect_uri": settings.google_redirect_uri,
            "response_type": "code",
            "scope": "openid email",
            "state": state,
            "access_type": "offline",
            "prompt": "select_account",
        }
    )
    return {"authorization_url": f"https://accounts.google.com/o/oauth2/v2/auth?{query}"}


@router.get("/google/callback")
async def google_callback(
    code: str,
    state: str = Query(min_length=20),
    state_cookie: str | None = Cookie(default=None, alias="examvault_oauth_state"),
    db: AsyncSession = Depends(get_db),
) -> RedirectResponse:
    redis = get_redis()
    if not state_cookie or not secrets.compare_digest(state, state_cookie):
        raise HTTPException(status_code=400, detail="OAuth state mismatch")
    if not await redis.getdel(f"oauth:{state}"):
        raise HTTPException(status_code=400, detail="Invalid or expired OAuth state")
    claims = await exchange_google_code(code)
    user = await upsert_google_user(db, claims)
    if user.is_banned:
        raise HTTPException(status_code=403, detail="Account is banned")
    refresh = await issue_refresh_token(db, user)
    access, expires_in = create_access_token(user.id, user.role.value)
    csrf = new_csrf_token()
    await db.commit()
    response = RedirectResponse(
        f"{settings.frontend_url}/auth/callback#access_token={access}&expires_in={expires_in}",
        status_code=302,
    )
    response.delete_cookie("examvault_oauth_state", path="/api/v1/auth/google/callback")
    set_auth_cookies(response, refresh, csrf)
    return response


@router.post("/refresh", response_model=TokenResponse, dependencies=[Depends(verify_csrf)])
async def refresh_access(
    response: Response,
    refresh_token: str | None = Cookie(default=None, alias="examvault_refresh"),
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    if not refresh_token:
        raise HTTPException(status_code=401, detail="Refresh token required")
    user, replacement = await rotate_refresh_token(db, refresh_token)
    access, expires_in = create_access_token(user.id, user.role.value)
    csrf = new_csrf_token()
    set_auth_cookies(response, replacement, csrf)
    await db.commit()
    return TokenResponse(access_token=access, expires_in=expires_in)


@router.post("/logout", response_model=Message, dependencies=[Depends(verify_csrf)])
async def logout(
    response: Response,
    refresh_token: str | None = Cookie(default=None, alias="examvault_refresh"),
    db: AsyncSession = Depends(get_db),
) -> Message:
    if refresh_token:
        row = await db.scalar(
            select(RefreshToken).where(RefreshToken.token_hash == hash_token(refresh_token))
        )
        if row and not row.revoked_at:
            row.revoked_at = datetime.now(UTC)
            await db.commit()
    response.delete_cookie("examvault_refresh", path="/api/v1/auth")
    response.delete_cookie("examvault_csrf", path="/api/v1")
    return Message(message="Logged out")
