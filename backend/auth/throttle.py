import hmac
import time

from fastapi import HTTPException, Request
from sqlalchemy import case, delete, or_
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.config import settings
from backend.db.models import AuthAttemptWindow

_next_cleanup = 0.0


async def enforce_auth_attempt_limits(
    db: AsyncSession, request: Request, operation: str, *, email: str | None = None
) -> None:
    """Reserve an attempt before password verification or OAuth exchange."""
    global _next_cleanup
    now = int(time.time())
    ip = request.client.host if request.client else "unknown"
    if operation == "signup":
        rules = [("signup-ip", ip, 12, 3600)]
    elif operation == "login":
        rules = [("login-ip", ip, 60, 900), ("login-account", email or "", 10, 900)]
    else:
        rules = [("github-ip", ip, 60, 900)]

    insert = sqlite_insert if db.get_bind().dialect.name == "sqlite" else pg_insert
    try:
        if time.monotonic() >= _next_cleanup:
            _next_cleanup = time.monotonic() + 60
            # Retain recently expired counters to avoid competing with active writes.
            await db.execute(delete(AuthAttemptWindow).where(AuthAttemptWindow.expires_at < now - 3600))

        for scope, subject, limit, duration in rules:
            digest = hmac.digest(settings.ADMIN_MASTER_KEY.encode(), subject.encode(), "sha256").hex()
            expired = AuthAttemptWindow.expires_at <= now
            expires_at = (now // duration + 1) * duration
            attempt = insert(AuthAttemptWindow).values(key=f"{scope}:{digest}", attempts=1, expires_at=expires_at)
            result = await db.execute(
                attempt.on_conflict_do_update(
                    index_elements=[AuthAttemptWindow.key],
                    set_={
                        "attempts": case((expired, 1), else_=AuthAttemptWindow.attempts + 1),
                        "expires_at": case((expired, expires_at), else_=AuthAttemptWindow.expires_at),
                    },
                    where=or_(expired, AuthAttemptWindow.attempts < limit),
                ).returning(AuthAttemptWindow.attempts)
            )
            if result.scalar_one_or_none() is None:
                await db.commit()
                raise HTTPException(
                    status_code=429, detail="Too many attempts. Try again later.",
                    headers={"Retry-After": str(expires_at - now), "Cache-Control": "no-store"},
                )
        await db.commit()
    except SQLAlchemyError as exc:
        await db.rollback()
        raise HTTPException(status_code=503, detail="Sign-in is temporarily unavailable.") from exc
