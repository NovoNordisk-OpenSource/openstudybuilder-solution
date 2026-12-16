# osb_auth

Shared API client and login helpers for OpenStudyBuilder scripts that call the
API: database migrations, data corrections, exports and the verifications
notebook.

It is built on [httpx2](https://github.com/pydantic/httpx2), the maintained
fork of `httpx`, and [Authlib](https://authlib.org/). Authlib does the
security-sensitive parts (PKCE, the state check, code exchange, refresh). This
package only chooses the login method from the environment, opens the browser
and receives the redirect on a one-shot localhost listener. It does not depend
on any particular identity provider.

## Why this package exists

- `httpx` has had no stable release since 0.28.1 (December 2024). `httpx2` is
  the maintained fork, and Authlib supports it natively.
- The scripts used `httpx_auth` for login before. It has had no release since
  0.23.1 (January 2025), pins `httpx==0.28.*` and does not work with httpx2,
  so it is effectively unmaintained.
- As of November 2026, no other maintained library covers the whole browser
  login. Authlib covers the protocol but not the browser and the redirect
  listener, which is the part this package adds.
- Keeping it in one place means every script authenticates the same way and
  reads the same environment variables.

## Environment variables

`auth_from_env()` picks the first mode whose variables are set:

| Variables | Mode |
|-----------|------|
| `STUDYBUILDER_API_TOKEN` | That token, verbatim, as a bearer header. |
| `CLIENT_ID` + `CLIENT_SECRET` + `TOKEN_ENDPOINT` + `SCOPE` | OAuth2 client credentials, for unattended runs. |
| `CLIENT_ID` + `AUTH_ENDPOINT` + `TOKEN_ENDPOINT` + `SCOPE` | Browser login (authorization code with PKCE), redirecting to `http://localhost:5000/`. |
| none of the above | No `Authorization` header. |

For the browser login, `offline_access` is added to the scope if it is
missing, so that the identity provider returns a refresh token. The redirect
URI `http://localhost:5000/` must be registered on the app registration.

`REQUESTS_CA_BUNDLE`, when set, is used to verify TLS for both the API and the
identity provider. When it is not set, httpx2's own default applies: on macOS
and Windows the operating system's trust store (through `truststore`, so a
corporate CA installed there is trusted without a bundle), on Linux
`SSL_CERT_FILE` or `SSL_CERT_DIR` if set, otherwise the system CA files.

## Behaviour

- Nothing logs in until the first request, so importing a script never opens
  a browser.
- Tokens are kept in memory only. Every new process logs in again.
- A token is refreshed shortly before it expires. Client credentials fetch a
  new token. The browser login uses its refresh token, and if there is none or
  the refresh is rejected it opens the browser again.
- If port 5000 is already in use, the login fails with a message saying so,
  before the browser is opened.

## Usage

```python
from osb_auth import auth_from_env, build_api_client

auth = auth_from_env()
client = build_api_client("http://localhost:8000", auth=auth, user_agent="My-Script")
client.get("/ct/codelists").raise_for_status()
```

`auth_from_env()` returns `None` when no authentication is configured, and the
client then sends no `Authorization` header.

Components depend on it as a path dependency:

```toml
[project]
dependencies = ["osb-auth"]

[tool.uv.sources]
osb-auth = { path = "../osb_auth", editable = true }
```

## Tests

```bash
uv run --group dev pytest
```

The tests need no identity provider: a fake browser sends the redirect, and
the token endpoint is served by an `httpx2.MockTransport`.
