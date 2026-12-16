"""The httpx2 client OSB scripts use to call the API."""

import logging
import os
import ssl
from collections.abc import Mapping
from typing import Any

import httpx2

log = logging.getLogger(__name__)


def verify_from_env(environ: Mapping[str, str] | None = None) -> ssl.SSLContext | bool:
    """TLS verification for REQUESTS_CA_BUNDLE, or httpx2's default.

    requests read REQUESTS_CA_BUNDLE by itself and httpx2 does not, so scripts
    that set it for requests keep working. Without it, httpx2 uses the system
    trust store (truststore on macOS and Windows; SSL_CERT_FILE, SSL_CERT_DIR
    or the system CA files on Linux).
    """
    env = os.environ if environ is None else environ
    ca_bundle = env.get("REQUESTS_CA_BUNDLE", "")
    if not ca_bundle:
        return True
    log.info("Using CA bundle from REQUESTS_CA_BUNDLE: %s", ca_bundle)
    return ssl.create_default_context(cafile=ca_bundle)


def build_api_client(
    base_url: str = "",
    *,
    auth: httpx2.Auth | None = None,
    user_agent: str | None = None,
    timeout: float | httpx2.Timeout = 60,
    verify: ssl.SSLContext | bool | None = None,
    **kwargs: Any,
) -> httpx2.Client:
    """An httpx2 client for the API.

    Follows redirects (as requests did, and httpx2 does not by default).
    verify defaults to verify_from_env(). Without user_agent, httpx2's own
    User-Agent is sent; note that the gateway in front of the API rejects
    python-requests/..., so pick something else if you set one.
    """
    headers = dict(kwargs.pop("headers", None) or {})
    if user_agent:
        headers["User-Agent"] = user_agent
    return httpx2.Client(
        base_url=base_url,
        auth=auth,
        headers=headers,
        timeout=timeout,
        verify=verify_from_env() if verify is None else verify,
        follow_redirects=kwargs.pop("follow_redirects", True),
        **kwargs,
    )
