from fastapi import HTTPException, Request, status

from app.core.redis import get_redis


async def enforce_rate_limit(request: Request, scope: str, limit: int, window: int) -> None:
    forwarded = request.headers.get("x-forwarded-for", "")
    client_ip = forwarded.split(",", 1)[0].strip() or (
        request.client.host if request.client else "unknown"
    )
    key = f"rate:{scope}:{client_ip}"
    redis = get_redis()
    try:
        count = await redis.incr(key)
        if count == 1:
            await redis.expire(key, window)
        if count > limit:
            ttl = max(await redis.ttl(key), 1)
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded",
                headers={"Retry-After": str(ttl)},
            )
    except HTTPException:
        raise
    except Exception:
        # Availability wins for public reads if Redis is temporarily unavailable.
        return
