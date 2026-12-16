"""Choosing the auth from the environment, and keeping the token current.

The identity provider's token endpoint is an httpx2.MockTransport.
"""

import time
from urllib.parse import parse_qs

import httpx2
import pytest
from authlib.integrations.httpx_client import OAuth2Client

import osb_auth
from osb_auth import auth as auth_module

TOKEN_URL = "https://idp.invalid/token"


class TokenEndpoint:
    """Records token requests and answers with numbered tokens."""

    def __init__(self, expires_in: int = 3600, refresh_token: str | None = None):
        self.requests: list[dict[str, str]] = []
        self.expires_in = expires_in
        self.refresh_token = refresh_token
        self.reject_refresh = False

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        form = {k: v[0] for k, v in parse_qs(request.content.decode()).items()}
        self.requests.append(form)
        if self.reject_refresh and form.get("grant_type") == "refresh_token":
            return httpx2.Response(400, json={"error": "invalid_grant"})
        body = {
            "access_token": f"token-{len(self.requests)}",
            "token_type": "Bearer",
            "expires_in": self.expires_in,
        }
        if self.refresh_token:
            body["refresh_token"] = self.refresh_token
        return httpx2.Response(200, json=body)

    @property
    def grant_types(self) -> list[str]:
        return [r["grant_type"] for r in self.requests]


def expire(auth: osb_auth.OAuth2BearerAuth):
    auth.token_client.token["expires_at"] = int(time.time()) - 10


def token_sent(auth: httpx2.Auth) -> str:
    """The bearer token a request through auth carries to the API."""
    seen: list[httpx2.Request] = []
    api = httpx2.MockTransport(lambda r: seen.append(r) or httpx2.Response(200))
    httpx2.Client(auth=auth, transport=api).get("http://api.invalid/")
    return seen[0].headers["Authorization"].removeprefix("Bearer ")


# ---------------------------------------------------------------------------
# auth_from_env
# ---------------------------------------------------------------------------

OAUTH_ENV = {
    "CLIENT_ID": "client-id",
    "TOKEN_ENDPOINT": TOKEN_URL,
    "SCOPE": "api://osb/.default",
}


def test_no_variables_means_no_auth():
    assert osb_auth.auth_from_env({}) is None


def test_api_token_wins_over_everything():
    auth = osb_auth.auth_from_env(
        {**OAUTH_ENV, "CLIENT_SECRET": "s", "STUDYBUILDER_API_TOKEN": "abc"}
    )
    assert isinstance(auth, osb_auth.StaticBearerAuth)
    assert token_sent(auth) == "abc"


def test_client_secret_means_client_credentials():
    auth = osb_auth.auth_from_env({**OAUTH_ENV, "CLIENT_SECRET": "s"})
    assert isinstance(auth, osb_auth.OAuth2BearerAuth)
    assert auth.token_client.metadata["grant_type"] == "client_credentials"


def test_client_id_alone_means_browser_login_with_offline_access():
    auth = osb_auth.auth_from_env(
        {**OAUTH_ENV, "AUTH_ENDPOINT": "https://idp.invalid/authorize"}
    )
    assert isinstance(auth, osb_auth.OAuth2BearerAuth)
    client = auth.token_client
    assert client.scope == "api://osb/.default offline_access"
    assert client.redirect_uri == "http://localhost:5000/"
    assert client.code_challenge_method == "S256"


def test_offline_access_is_not_added_twice():
    auth = osb_auth.auth_from_env(
        {
            **OAUTH_ENV,
            "SCOPE": "offline_access api://osb/.default",
            "AUTH_ENDPOINT": "https://idp.invalid/authorize",
        }
    )
    assert auth.token_client.scope == "offline_access api://osb/.default"


@pytest.mark.parametrize("missing", ["TOKEN_ENDPOINT", "SCOPE", "AUTH_ENDPOINT"])
def test_missing_variable_is_named(missing):
    env = {**OAUTH_ENV, "AUTH_ENDPOINT": "https://idp.invalid/authorize"}
    del env[missing]
    with pytest.raises(EnvironmentError, match=missing):
        osb_auth.auth_from_env(env)


def test_building_never_logs_in(monkeypatch):
    def fail(*args, **kwargs):
        raise AssertionError("logged in while building the auth")

    monkeypatch.setattr(auth_module, "interactive_login", fail)
    osb_auth.auth_from_env({**OAUTH_ENV, "AUTH_ENDPOINT": "https://idp.invalid/a"})
    osb_auth.auth_from_env({**OAUTH_ENV, "CLIENT_SECRET": "s"})


def test_ca_bundle_is_used_for_the_identity_provider(monkeypatch):
    sentinel = object()
    monkeypatch.setattr(auth_module, "verify_from_env", lambda env: sentinel)
    built = {}
    monkeypatch.setattr(
        auth_module,
        "OAuth2Client",
        lambda *args, **kwargs: built.update(kwargs),
    )
    osb_auth.auth_from_env({**OAUTH_ENV, "CLIENT_SECRET": "s"})
    assert built["verify"] is sentinel


# ---------------------------------------------------------------------------
# Token lifecycle
# ---------------------------------------------------------------------------


def test_client_credentials_fetch_once_then_on_expiry():
    endpoint = TokenEndpoint()
    auth = auth_module.client_credentials_auth(
        TOKEN_URL, "id", "secret", "scope", transport=httpx2.MockTransport(endpoint)
    )
    assert token_sent(auth) == "token-1"
    assert token_sent(auth) == "token-1"
    expire(auth)
    assert token_sent(auth) == "token-2"
    assert endpoint.grant_types == ["client_credentials", "client_credentials"]


def browser_auth(endpoint: TokenEndpoint, logins: list):
    """A browser-login auth whose login fetches a token without a browser."""
    client = OAuth2Client(
        "id",
        token_endpoint_auth_method="none",
        token_endpoint=TOKEN_URL,
        transport=httpx2.MockTransport(endpoint),
    )

    def fake_login(c):
        logins.append(1)
        return c.fetch_token(TOKEN_URL, grant_type="authorization_code", code="x")

    return osb_auth.OAuth2BearerAuth(client, fake_login)


def test_browser_login_refreshes_silently():
    endpoint, logins = TokenEndpoint(refresh_token="r"), []
    auth = browser_auth(endpoint, logins)
    assert token_sent(auth) == "token-1"
    expire(auth)
    assert token_sent(auth) == "token-2"
    assert endpoint.grant_types == ["authorization_code", "refresh_token"]
    assert len(logins) == 1


def test_rejected_refresh_logs_in_again():
    endpoint, logins = TokenEndpoint(refresh_token="r"), []
    auth = browser_auth(endpoint, logins)
    token_sent(auth)
    endpoint.reject_refresh = True
    expire(auth)
    assert token_sent(auth) == "token-3"
    assert endpoint.grant_types == [
        "authorization_code",
        "refresh_token",
        "authorization_code",
    ]
    assert len(logins) == 2


def test_no_refresh_token_logs_in_again():
    endpoint, logins = TokenEndpoint(), []
    auth = browser_auth(endpoint, logins)
    token_sent(auth)
    expire(auth)
    assert token_sent(auth) == "token-2"
    assert len(logins) == 2


# ---------------------------------------------------------------------------
# API client
# ---------------------------------------------------------------------------


def test_api_client_sends_bearer_and_user_agent_and_follows_redirects():
    seen = []

    def api(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        if request.url.path == "/old":
            return httpx2.Response(307, headers={"Location": "/new"})
        return httpx2.Response(200, json={"ok": True})

    client = osb_auth.build_api_client(
        "http://api.invalid",
        auth=osb_auth.StaticBearerAuth("abc"),
        user_agent="Test-Agent",
        transport=httpx2.MockTransport(api),
    )
    assert client.get("/old").json() == {"ok": True}
    assert [r.url.path for r in seen] == ["/old", "/new"]
    assert all(r.headers["Authorization"] == "Bearer abc" for r in seen)
    assert seen[0].headers["User-Agent"] == "Test-Agent"


def test_api_client_default_user_agent_is_httpx2():
    seen = []
    client = osb_auth.build_api_client(
        transport=httpx2.MockTransport(lambda r: seen.append(r) or httpx2.Response(200))
    )
    client.get("http://api.invalid/")
    assert seen[0].headers["User-Agent"].startswith("python-httpx2/")
    assert "Authorization" not in seen[0].headers


def test_verify_from_env(tmp_path):
    assert osb_auth.verify_from_env({}) is True
    with pytest.raises(FileNotFoundError):
        osb_auth.verify_from_env({"REQUESTS_CA_BUNDLE": str(tmp_path / "missing.pem")})
