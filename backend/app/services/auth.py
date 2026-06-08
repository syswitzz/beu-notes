import uuid
from datetime import UTC, datetime, timedelta

import httpx
from fastapi import HTTPException, status
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import hash_token, new_refresh_token
from app.models.entities import RefreshToken, User, UserRole


async def exchange_google_code(code: str) -> dict[str, object]:
    async with httpx.AsyncClient(timeout=15) as client:
        response = await client.post(
            "https://oauth2.googleapis.com/token",
            data={
                "code": code,
                "client_id": settings.google_client_id,
                "client_secret": settings.google_client_secret,
                "redirect_uri": settings.google_redirect_uri,
                "grant_type": "authorization_code",
            },
        )
    if response.is_error:
        raise HTTPException(status_code=400, detail="Google authorization failed")
    token = response.json().get("id_token")
    try:
        claims = id_token.verify_oauth2_token(
            token, google_requests.Request(), settings.google_client_id
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Invalid Google identity") from exc
    if not claims.get("email_verified"):
        raise HTTPException(status_code=400, detail="Google email is not verified")
    return claims


async def upsert_google_user(db: AsyncSession, claims: dict[str, object]) -> User:
    google_subject = str(claims["sub"])
    email = str(claims["email"]).lower()
    user = await db.scalar(
        select(User).where((User.google_subject == google_subject) | (User.email == email))
    )
    if not user:
        role = UserRole.ADMIN if email in settings.admin_emails else UserRole.CONTRIBUTOR
        user = User(google_subject=google_subject, email=email, role=role)
        db.add(user)
    else:
        user.google_subject = google_subject
        user.email = email
        if email in settings.admin_emails:
            user.role = UserRole.ADMIN
    user.last_login_at = datetime.now(UTC)
    await db.flush()
    return user


async def issue_refresh_token(
    db: AsyncSession, user: User, family_id: uuid.UUID | None = None
) -> str:
    raw = new_refresh_token()
    db.add(
        RefreshToken(
            user_id=user.id,
            family_id=family_id or uuid.uuid4(),
            token_hash=hash_token(raw),
            expires_at=datetime.now(UTC) + timedelta(days=settings.refresh_token_ttl_days),
        )
    )
    await db.flush()
    return raw


async def rotate_refresh_token(db: AsyncSession, raw: str) -> tuple[User, str]:
    token = await db.scalar(
        select(RefreshToken).where(RefreshToken.token_hash == hash_token(raw)).with_for_update()
    )
    now = datetime.now(UTC)
    if not token or token.expires_at <= now:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")
    if token.revoked_at:
        await db.execute(
            update(RefreshToken)
            .where(RefreshToken.family_id == token.family_id)
            .values(revoked_at=now)
        )
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token reuse detected")
    user = await db.get(User, token.user_id)
    if not user or user.is_banned:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account unavailable")
    token.revoked_at = now
    replacement = await issue_refresh_token(db, user, token.family_id)
    replacement_row = await db.scalar(
        select(RefreshToken).where(RefreshToken.token_hash == hash_token(replacement))
    )
    token.replaced_by_id = replacement_row.id if replacement_row else None
    return user, replacement
