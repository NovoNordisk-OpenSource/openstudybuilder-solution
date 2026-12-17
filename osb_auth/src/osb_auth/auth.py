"""httpx2 auth for the OSB API, chosen from environment variables.

Secrets are read from the environment directly and never logged.
"""

import logging
import os
import ssl
import threading
from collections.abc import Callable, Generator, Mapping
from typing import Any

import httpx2
from authlib.integrations.base_client import OAuthError
from authlib.integrations.httpx_client import OAuth2Client

from osb_auth.client import verify_from_env
from osb_auth.login import DEFAULT_REDIRECT_PORT, interactive_login, redirect_uri

log = logging.getLogger(__name__)

OFFLINE_ACCESS = "offline_access"


class StaticBearerAuth(httpx2.Auth):
    """A fixed bearer token, sent verbatim."""

    def __init__(self, token: str):
        self._token = token

    def auth_flow(self, request: httpx2.Request) -> Generator[httpx2.Request]:
        request.headers["Authorization"] = f"Bearer {self._token}"
        yield request


class OAuth2BearerAuth(httpx2.Auth):
    """A bearer token kept current by an Authlib OAuth2Client.

    The token is obtained on the first request, so building the auth never
    logs in. Before each request Authlib refreshes it if it expires within its
    leeway (60 s): with the refresh token when there is one, otherwise by
    fetching a new one for client credentials. When neither is possible, or
    the identity provider rejects the refresh, the token is obtained again from
    scratch (for the browser login, that means opening the browser again).

    The token client only talks to the identity provider; it is a separate
    client from the one that calls the API.
    """

    def __init__(
        self,
        token_client: OAuth2Client,
        obtain_token: Callable[[OAuth2Client], object],
    ):
        self._client = token_client
        self._obtain_token = obtain_token
        self._lock = threading.Lock()

    @property
    def token_client(self) -> OAuth2Client:
        return self._client

    def _access_token(self) -> str:
        with self._lock:
            if not self._client.token or not self._refreshed():
                self._obtain_token(self._client)
            return self._client.token["access_token"]

    def _refreshed(self) -> bool:
        """True when the current token is (still, or again) usable."""
        try:
            return bool(self._client.ensure_active_token(self._client.token))
        except OAuthError as exc:
            log.warning("Token refresh was rejected (%s), logging in again", exc.error)
            return False

    def auth_flow(self, request: httpx2.Request) -> Generator[httpx2.Request]:
        request.headers["Authorization"] = f"Bearer {self._access_token()}"
        yield request


def _with_offline_access(scope: str) -> str:
    """Add offline_access, without which Entra ID returns no refresh token."""
    scopes = scope.split()
    if OFFLINE_ACCESS not in scopes:
        scopes.append(OFFLINE_ACCESS)
    return " ".join(scopes)


def client_credentials_auth(
    token_endpoint: str,
    client_id: str,
    client_secret: str,
    scope: str,
    *,
    verify: ssl.SSLContext | bool = True,
    **client_kwargs: Any,
) -> OAuth2BearerAuth:
    """OAuth2 client credentials, for unattended runs."""
    client = OAuth2Client(
        client_id,
        client_secret,
        scope=scope,
        token_endpoint=token_endpoint,
        grant_type="client_credentials",
        verify=verify,
        **client_kwargs,
    )
    return OAuth2BearerAuth(
        client,
        lambda c: c.fetch_token(token_endpoint, grant_type="client_credentials"),
    )


def interactive_auth(
    authorization_endpoint: str,
    token_endpoint: str,
    client_id: str,
    scope: str,
    *,
    port: int = DEFAULT_REDIRECT_PORT,
    verify: ssl.SSLContext | bool = True,
    **client_kwargs: Any,
) -> OAuth2BearerAuth:
    """Browser login (authorization code with PKCE) for a public client."""
    client = OAuth2Client(
        client_id,
        token_endpoint_auth_method="none",
        scope=_with_offline_access(scope),
        redirect_uri=redirect_uri(port),
        code_challenge_method="S256",
        token_endpoint=token_endpoint,
        verify=verify,
        **client_kwargs,
    )
    return OAuth2BearerAuth(
        client,
        lambda c: interactive_login(
            c, authorization_endpoint, token_endpoint, port=port
        ),
    )


def _require(environ: Mapping[str, str], key: str) -> str:
    value = environ.get(key, "")
    if not value:
        raise EnvironmentError(f"{key} must be set for this authentication mode")
    return value


def auth_from_env(
    environ: Mapping[str, str] | None = None,
    verify: ssl.SSLContext | bool | None = None,
) -> StaticBearerAuth | OAuth2BearerAuth | None:
    """Build the auth the environment implies.

    Four modes, in priority order:

      * STUDYBUILDER_API_TOKEN    -> that token, verbatim, as a bearer header
      * CLIENT_ID + CLIENT_SECRET -> OAuth2 client credentials (unattended),
                                     also needs TOKEN_ENDPOINT and SCOPE
      * CLIENT_ID, no secret      -> browser login (auth code + PKCE) on the
                                     first request, also needs AUTH_ENDPOINT,
                                     TOKEN_ENDPOINT and SCOPE
      * none of the above         -> None, no Authorization header at all

    verify defaults to verify_from_env(environ), and is used for the identity
    provider.
    """
    env = os.environ if environ is None else environ
    if verify is None:
        verify = verify_from_env(env)

    api_token = env.get("STUDYBUILDER_API_TOKEN", "")
    client_id = env.get("CLIENT_ID", "")
    client_secret = env.get("CLIENT_SECRET", "")

    if api_token:
        log.info("Using API access token from STUDYBUILDER_API_TOKEN")
        return StaticBearerAuth(api_token)

    if not client_id:
        log.info("No authentication configured, sending no Authorization header")
        return None

    token_endpoint = _require(env, "TOKEN_ENDPOINT")
    scope = _require(env, "SCOPE")

    if client_secret:
        log.info("Using OAuth2 client credentials for CLIENT_ID")
        return client_credentials_auth(
            token_endpoint, client_id, client_secret, scope, verify=verify
        )

    log.info("CLIENT_ID without CLIENT_SECRET, using browser login")
    return interactive_auth(
        _require(env, "AUTH_ENDPOINT"),
        token_endpoint,
        client_id,
        scope,
        verify=verify,
    )
