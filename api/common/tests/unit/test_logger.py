"""`log_exception` must never raise, whatever the request body holds."""

import asyncio

import pytest
from starlette.requests import Request

from common import logger
from common.exceptions import ValidationException

NON_UTF8_BODY = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"


def _request(body: bytes) -> Request:
    messages = [{"type": "http.request", "body": body, "more_body": False}]

    async def receive():
        # Like a real server: once the body is delivered, nothing more arrives,
        # so a second read of the same body waits forever.
        if messages:
            return messages.pop(0)
        await asyncio.sleep(3600)
        return {"type": "http.disconnect"}

    scope = {
        "type": "http",
        "method": "POST",
        "path": "/upload",
        "query_string": b"",
        "headers": [(b"content-type", b"application/vnd.ms-excel")],
        "server": ("testserver", 80),
        "scheme": "http",
    }
    return Request(scope, receive)


@pytest.mark.asyncio
async def test_log_exception_survives_a_binary_body_in_debug_mode(monkeypatch):
    # A strict decode used to raise here, and the ValueError handler that took
    # over re-read the body, so the upload request hung (schemathesis timeouts
    # on the standards import changelog and pairings uploads).
    monkeypatch.setattr(logger.settings, "app_debug", True)

    await asyncio.wait_for(
        logger.log_exception(_request(NON_UTF8_BODY), ValidationException(msg="bad")),
        timeout=5,
    )
