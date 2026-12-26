import hmac
import time

import pytest

from backend.api.v1 import auth
from backend.app.config import settings
from backend.db.models import AuthAttemptWindow


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("scope", "subject", "limit"),
    [("login-account", "demo@example.com", 10), ("login-ip", "127.0.0.1", 60)],
)
async def test_login_throttle_rejects_before_checking_password(
    async_client, db_session, monkeypatch, scope, subject, limit
):
    digest = hmac.digest(settings.ADMIN_MASTER_KEY.encode(), subject.encode(), "sha256").hex()
    now = int(time.time())
    window = AuthAttemptWindow(key=f"{scope}:{digest}", attempts=limit, expires_at=now + 60)
    db_session.add(window)
    await db_session.commit()

    def unexpected_verification(*args):
        pytest.fail("A throttled login must not verify a password")

    monkeypatch.setattr(auth, "verify_password", unexpected_verification)
    response = await async_client.post(
        "/v1/auth/login", json={"email": "Demo@Example.com", "password": "local-test-password"}
    )
    assert response.status_code == 429
    assert int(response.headers["Retry-After"]) > 0
    assert response.headers["Cache-Control"] == "no-store"


@pytest.mark.asyncio
async def test_expired_login_window_recovers_without_revealing_account(async_client, db_session, monkeypatch):
    subject = "unknown@example.com"
    digest = hmac.digest(settings.ADMIN_MASTER_KEY.encode(), subject.encode(), "sha256").hex()
    key = f"login-account:{digest}"
    window = AuthAttemptWindow(key=key, attempts=10, expires_at=int(time.time()) - 1)
    db_session.add(window)
    await db_session.commit()

    def verify_dummy(password, password_hash):
        assert password_hash == auth.DUMMY_PASSWORD_HASH
        return False

    monkeypatch.setattr(auth, "verify_password", verify_dummy)
    response = await async_client.post("/v1/auth/login", json={"email": subject, "password": "local-test-password"})
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password."
    await db_session.refresh(window)
    assert window.attempts == 1
