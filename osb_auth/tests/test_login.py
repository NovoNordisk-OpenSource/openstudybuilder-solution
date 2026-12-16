"""Failure paths of interactive_login. No identity provider needed: a fake
browser sends the redirect."""

import socket
import threading
import time
from urllib.parse import parse_qs, urlparse

import httpx2
import pytest
from authlib.integrations.httpx_client import OAuth2Client
from authlib.oauth2.rfc6749.errors import MismatchingStateException

from osb_auth import login


@pytest.fixture(name="port")
def free_port() -> int:
    """A free port, so the tests do not depend on 5000 being free (on macOS
    the AirPlay receiver may hold it)."""
    with socket.socket() as sock:
        sock.bind(("localhost", 0))
        return sock.getsockname()[1]


def make_client(port: int) -> OAuth2Client:
    return OAuth2Client(
        "client-id",
        token_endpoint_auth_method="none",
        scope="api",
        redirect_uri=login.redirect_uri(port),
        code_challenge_method="S256",
    )


def fake_browser(monkeypatch, port: int, make_query):
    """Replace webbrowser.open with a thread that hits the listener with
    make_query(params of the authorization URL)."""

    def open_(url):
        params = {k: v[0] for k, v in parse_qs(urlparse(url).query).items()}

        def send():
            for _ in range(50):
                try:
                    httpx2.get(f"http://localhost:{port}/?{make_query(params)}")
                    return
                except httpx2.ConnectError:
                    time.sleep(0.05)

        threading.Thread(target=send, daemon=True).start()
        return True

    monkeypatch.setattr(login.webbrowser, "open", open_)


def run_login(port: int, timeout: float = 300):
    return login.interactive_login(
        make_client(port),
        "https://idp.invalid/authorize",
        "https://idp.invalid/token",
        port=port,
        timeout=timeout,
    )


def test_authorization_url_uses_pkce_s256(monkeypatch, port):
    seen = {}
    fake_browser(monkeypatch, port, lambda p: (seen.update(p), "error=x")[1])
    with pytest.raises(RuntimeError):
        run_login(port)
    assert seen["code_challenge_method"] == "S256"
    assert seen["code_challenge"] and seen["state"]
    assert seen["redirect_uri"] == f"http://localhost:{port}/"


def test_error_redirect_raises(monkeypatch, port):
    fake_browser(
        monkeypatch,
        port,
        lambda p: f"error=access_denied&error_description=nope&state={p['state']}",
    )
    with pytest.raises(RuntimeError, match="access_denied: nope"):
        run_login(port)


def test_wrong_state_is_rejected(monkeypatch, port):
    fake_browser(monkeypatch, port, lambda p: "code=abc&state=forged")
    with pytest.raises(MismatchingStateException):
        run_login(port)


def test_unrelated_requests_are_ignored_until_timeout(monkeypatch, port):
    fake_browser(monkeypatch, port, lambda p: "favicon=1")
    start = time.monotonic()
    with pytest.raises(TimeoutError):
        run_login(port, timeout=1)
    assert time.monotonic() - start < 3


def test_port_in_use_fails_before_opening_browser(monkeypatch, port):
    opened = []
    monkeypatch.setattr(login.webbrowser, "open", opened.append)
    with socket.socket() as busy:
        busy.bind(("localhost", port))
        busy.listen()
        with pytest.raises(RuntimeError, match=f"port {port} .* already in use"):
            run_login(port)
    assert not opened
