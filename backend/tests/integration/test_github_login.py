from urllib.parse import parse_qs, urlsplit

import httpx
import pytest
from pydantic import AnyHttpUrl, SecretStr

from backend.api.v1 import auth_github
from backend.app.config import settings


@pytest.fixture
def github_oauth(monkeypatch):
    monkeypatch.setattr(settings, "GITHUB_OAUTH_CLIENT_ID", "test-client")
    monkeypatch.setattr(settings, "GITHUB_OAUTH_CLIENT_SECRET", SecretStr("test-secret"))
    monkeypatch.setattr(settings, "GITHUB_OAUTH_PUBLIC_ORIGIN", AnyHttpUrl("http://127.0.0.1:3000"))


async def start_flow(client: httpx.AsyncClient) -> str:
    start = await client.get("/v1/auth/github/start")
    assert start.status_code == 303
    authorization = urlsplit(start.headers["location"])
    assert authorization.netloc == "github.com"
    params = parse_qs(authorization.query)
    assert params["redirect_uri"] == ["http://127.0.0.1:3000/v1/auth/github/callback"]
    assert params["scope"] == ["user:email"]
    assert params["code_challenge_method"] == ["S256"]
    assert "HttpOnly" in start.headers["set-cookie"]
    assert "Max-Age=600" in start.headers["set-cookie"]
    return params["state"][0]


@pytest.mark.asyncio
async def test_github_signup_and_returning_login(async_client, github_oauth, monkeypatch):
    email = "demo@example.com"
    exchanges = []

    async def exchange(code, verifier, origin):
        assert code == "test-code" and len(verifier) >= 43
        assert origin == "http://127.0.0.1:3000"
        exchanges.append(code)
        return auth_github.GitHubProfile(id=42, login="demo"), email

    monkeypatch.setattr(auth_github, "exchange_github_code", exchange)
    await start_flow(async_client)
    invalid = await async_client.get("/v1/auth/github/callback", params={"code": "test-code", "state": "wrong"})
    assert invalid.headers["location"] == "/login?github=failed"
    assert exchanges == []
    assert (await async_client.get("/v1/auth/me")).status_code == 401

    state = await start_flow(async_client)
    callback = await async_client.get("/v1/auth/github/callback", params={"code": "test-code", "state": state})
    assert callback.headers["location"] == "/dashboard"
    initial = (await async_client.get("/v1/auth/me")).json()
    assert initial["user"]["email"] == "demo@example.com"
    assert initial["active_tenant"]["role"] == "owner"
    assert initial["active_project"]["name"] == "Default Project"
    assert (await async_client.post("/v1/auth/logout")).status_code == 200

    email = "changed@example.com"
    state = await start_flow(async_client)
    callback = await async_client.get("/v1/auth/github/callback", params={"code": "test-code", "state": state})
    assert callback.headers["location"] == "/dashboard"
    returning = (await async_client.get("/v1/auth/me")).json()
    assert returning["user"]["id"] == initial["user"]["id"]
    assert returning["active_project"]["id"] == initial["active_project"]["id"]


@pytest.mark.asyncio
async def test_github_does_not_link_matching_password_account(async_client, github_oauth, monkeypatch):
    signup = await async_client.post(
        "/v1/auth/signup", json={"email": "existing@example.com", "password": "local-test-password"}
    )
    assert signup.status_code == 201
    assert (await async_client.post("/v1/auth/logout")).status_code == 200

    async def exchange(*args):
        return auth_github.GitHubProfile(id=43, login="another"), "existing@example.com"

    monkeypatch.setattr(auth_github, "exchange_github_code", exchange)
    state = await start_flow(async_client)
    callback = await async_client.get("/v1/auth/github/callback", params={"code": "test-code", "state": state})
    assert callback.headers["location"] == "/login?github=account_exists"
    assert (await async_client.get("/v1/auth/me")).status_code == 401


@pytest.mark.asyncio
async def test_github_exchange_uses_pkce_and_requires_verified_primary_email(github_oauth, monkeypatch):
    async_client = httpx.AsyncClient
    requests = []

    def github(request: httpx.Request) -> httpx.Response:
        requests.append(request.url.path)
        if request.url.path == "/login/oauth/access_token":
            assert request.method == "POST"
            form = parse_qs(request.content.decode())
            assert form["code_verifier"] == ["test-verifier"]
            assert form["redirect_uri"] == ["http://127.0.0.1:3000/v1/auth/github/callback"]
            return httpx.Response(200, json={"access_token": "test-token"})

        assert request.headers["authorization"] == "Bearer test-token"
        if request.url.path == "/user":
            return httpx.Response(200, json={"id": 42, "login": "demo"})
        assert request.url.path == "/user/emails"
        return httpx.Response(200, json=[
            {"email": "unverified@example.com", "primary": True, "verified": False},
            {"email": "secondary@example.com", "primary": False, "verified": True},
        ])

    monkeypatch.setattr(auth_github.httpx, "AsyncClient", lambda **kwargs: async_client(
        transport=httpx.MockTransport(github), **kwargs
    ))
    profile, email = await auth_github.exchange_github_code("test-code", "test-verifier", "http://127.0.0.1:3000")
    assert profile.id == 42
    assert email is None
    assert requests == ["/login/oauth/access_token", "/user", "/user/emails"]
