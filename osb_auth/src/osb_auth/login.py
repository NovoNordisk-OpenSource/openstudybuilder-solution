"""Provider-neutral interactive (browser) login for an Authlib httpx2 OAuth2Client.

Authlib does the security-sensitive parts (PKCE, the state check, code exchange,
refresh). This module only opens the browser and receives the redirect on a
one-shot localhost listener.
"""

import errno
import logging
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

import httpx2
from authlib.common.security import generate_token
from authlib.integrations.httpx_client import OAuth2Client

log = logging.getLogger(__name__)

DEFAULT_REDIRECT_PORT = 5000

_DONE_PAGE = (
    b"<html><body><p>Login finished. You can close this window.</p></body></html>"
)


def redirect_uri(port: int = DEFAULT_REDIRECT_PORT) -> str:
    """The redirect URI the app registration must list for this port."""
    return f"http://localhost:{port}/"


def _bind_listener(port: int) -> tuple[HTTPServer, list[str]]:
    """Bind the one-shot redirect listener. Returns the server and the list it
    appends the path of a request carrying "code" or "error" to."""
    received: list[str] = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):  # pylint: disable=invalid-name
            query = parse_qs(urlparse(self.path).query)
            if "code" in query or "error" in query:
                received.append(self.path)
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(_DONE_PAGE)

        def log_message(self, *args):  # pylint: disable=arguments-differ
            pass

    try:
        server = HTTPServer(("localhost", port), Handler)
    except OSError as exc:
        if exc.errno == errno.EADDRINUSE:
            raise RuntimeError(
                f"Cannot receive the login redirect: port {port} on localhost is "
                "already in use. Stop whatever is listening there and try again."
            ) from exc
        raise
    return server, received


def _wait_for_redirect(server: HTTPServer, received: list[str], timeout: float) -> str:
    """Serve until a request with "code" or "error" arrives. Returns its path."""
    deadline = time.monotonic() + timeout
    while not received:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError(f"No login redirect received within {timeout:.0f} s")
        server.timeout = remaining
        server.handle_request()
    return received[0]


def interactive_login(
    client: OAuth2Client,
    authorization_endpoint: str,
    token_endpoint: str,
    port: int = DEFAULT_REDIRECT_PORT,
    timeout: float = 300,
) -> dict:
    """Run the authorization code flow with PKCE in the user's browser.

    The client must be created with code_challenge_method="S256" and
    redirect_uri=redirect_uri(port). The token is stored on the client and
    returned.
    """
    # Bind before opening the browser, so a busy port fails before the user
    # logs in and a fast redirect cannot arrive before anything listens.
    server, received = _bind_listener(port)
    with server:
        code_verifier = generate_token(48)
        url, state = client.create_authorization_url(
            authorization_endpoint, code_verifier=code_verifier
        )
        log.info("Opening a browser for login")
        if not webbrowser.open(url):
            print(f"Open this URL in a browser to log in:\n{url}")
        path = _wait_for_redirect(server, received, timeout)

    query = parse_qs(urlparse(path).query)
    if "error" in query:
        raise RuntimeError(
            f"Login failed: {query['error'][0]}: {query.get('error_description', [''])[0]}"
        )
    # Passing state is required: Authlib only checks it when it is given.
    return client.fetch_token(
        token_endpoint,
        authorization_response=f"http://localhost:{port}{path}",
        code_verifier=code_verifier,
        state=state,
    )
