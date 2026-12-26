import base64
import hashlib
import secrets
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, TypeAdapter
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.v1.auth import create_browser_session, default_session_scope, provision_default_workspace
from backend.app.config import settings
from backend.auth.password import hash_password, normalize_email
from backend.auth.throttle import enforce_auth_attempt_limits
from backend.db.models import GitHubIdentity, User
from backend.db.repositories import UserRepository
from backend.db.session import get_db

router = APIRouter(prefix="/v1/auth/github", tags=["Authentication & Workspaces"])
FLOW_COOKIE = "cachemind_github_oauth"
FLOW_PATH = "/v1/auth/github"
REDIRECT_HEADERS = {"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"}


class GitHubProfile(BaseModel):
    id: int
    login: str
    name: str | None = None


class GitHubEmail(BaseModel):
    email: str
    primary: bool
    verified: bool


def github_origin() -> str | None:
    origin = settings.GITHUB_OAUTH_PUBLIC_ORIGIN
    secret = settings.GITHUB_OAUTH_CLIENT_SECRET
    if not origin or not settings.GITHUB_OAUTH_CLIENT_ID or not secret or not secret.get_secret_value():
        return None
    if origin.username or origin.password or origin.path not in (None, "/") or origin.query or origin.fragment:
        return None
    if origin.scheme != "https" and (
        settings.ENVIRONMENT == "production" or origin.host not in ("localhost", "127.0.0.1")
    ):
        return None
    return str(origin).rstrip("/")


def finish_github_login(location: str, origin: str | None) -> RedirectResponse:
    response = RedirectResponse(location, status_code=303, headers=REDIRECT_HEADERS)
    response.delete_cookie(
        FLOW_COOKIE, path=FLOW_PATH, secure=bool(origin and origin.startswith("https://")),
        httponly=True, samesite="lax",
    )
    return response


@router.get("/status")
async def github_login_status() -> dict[str, bool]:
    return {"enabled": github_origin() is not None}


@router.get("/start")
async def start_github_login(request: Request, db: AsyncSession = Depends(get_db)) -> RedirectResponse:
    origin = github_origin()
    if not origin:
        return finish_github_login("/login?github=unavailable", origin)

    await enforce_auth_attempt_limits(db, request, "github")
    state = secrets.token_urlsafe(32)
    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    params = urlencode({
        "client_id": settings.GITHUB_OAUTH_CLIENT_ID,
        "redirect_uri": f"{origin}{FLOW_PATH}/callback",
        "scope": "user:email",
        "state": state,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
    })
    response = RedirectResponse(f"https://github.com/login/oauth/authorize?{params}", status_code=303, headers=REDIRECT_HEADERS)
    response.set_cookie(
        FLOW_COOKIE, f"{state}.{verifier}", max_age=600, path=FLOW_PATH,
        secure=origin.startswith("https://"), httponly=True, samesite="lax",
    )
    return response


async def exchange_github_code(code: str, verifier: str, origin: str) -> tuple[GitHubProfile, str | None]:
    secret = settings.GITHUB_OAUTH_CLIENT_SECRET
    if not secret:
        raise ValueError("GitHub OAuth is not configured")
    async with httpx.AsyncClient(timeout=10) as client:
        token_response = await client.post(
            "https://github.com/login/oauth/access_token",
            headers={"Accept": "application/json"},
            data={
                "client_id": settings.GITHUB_OAUTH_CLIENT_ID,
                "client_secret": secret.get_secret_value(),
                "code": code,
                "code_verifier": verifier,
                "redirect_uri": f"{origin}{FLOW_PATH}/callback",
            },
        )
        token_response.raise_for_status()
        token = TypeAdapter(dict).validate_json(token_response.content).get("access_token")
        if not isinstance(token, str) or not token:
            raise ValueError("GitHub did not return an access token")
        headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
        profile_response = await client.get("https://api.github.com/user", headers=headers)
        profile_response.raise_for_status()
        profile = GitHubProfile.model_validate_json(profile_response.content)
        emails_response = await client.get("https://api.github.com/user/emails", headers=headers)
        emails_response.raise_for_status()
        emails = TypeAdapter(list[GitHubEmail]).validate_json(emails_response.content)
        email = next((normalize_email(item.email) for item in emails if item.primary and item.verified), None)
        return profile, email


@router.get("/callback")
async def github_login_callback(
    request: Request,
    code: str | None = None,
    state: str | None = None,
    db: AsyncSession = Depends(get_db),
) -> RedirectResponse:
    origin = github_origin()
    if not origin:
        return finish_github_login("/login?github=unavailable", origin)
    expected_state, _, verifier = request.cookies.get(FLOW_COOKIE, "").partition(".")
    if not code or not state or not verifier or not secrets.compare_digest(state.encode(), expected_state.encode()):
        return finish_github_login("/login?github=failed", origin)

    await enforce_auth_attempt_limits(db, request, "github")
    try:
        profile, email = await exchange_github_code(code, verifier, origin)
    except (httpx.HTTPError, ValueError):
        return finish_github_login("/login?github=failed", origin)

    github_user_id = str(profile.id)
    identity = await db.get(GitHubIdentity, github_user_id)
    users = UserRepository(db)
    response = finish_github_login("/dashboard", origin)
    try:
        if identity:
            user = await users.get_by_id(identity.user_id)
            if not user or not user.is_active:
                return finish_github_login("/login?github=failed", origin)
            tenant_id, project_id = default_session_scope(user)
        else:
            if not email or "@" not in email or len(email) > 255:
                return finish_github_login("/login?github=verified_email_required", origin)
            if await users.get_by_email(email):
                return finish_github_login("/login?github=account_exists", origin)
            name = (profile.name or profile.login).strip()[:235] or profile.login[:235]
            user = User(email=email, full_name=name, password_hash=hash_password(secrets.token_urlsafe(32)))
            db.add(user)
            await db.flush()
            db.add(GitHubIdentity(github_user_id=github_user_id, user_id=user.id))
            tenant_id, project_id = await provision_default_workspace(db, user.id, f"{name}'s Workspace")
        await create_browser_session(db, user.id, request, response, tenant_id, project_id)
    except IntegrityError:
        await db.rollback()
        return finish_github_login("/login?github=failed", origin)
    return response
