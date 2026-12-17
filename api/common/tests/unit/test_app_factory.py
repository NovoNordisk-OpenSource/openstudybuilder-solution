"""The 405 handler registered by register_exception_handlers."""

import pytest
from fastapi import APIRouter, FastAPI
from fastapi.testclient import TestClient
from starlette.exceptions import HTTPException as StarletteHTTPException

from common.app_factory import register_exception_handlers


def make_app(http_exception_class) -> FastAPI:
    """A path served by two routes (one per decorator), as in the real routers."""
    app = FastAPI()
    router = APIRouter()

    @router.get("/things")
    def list_things():
        return []

    @router.post("/things")
    def create_thing():
        return {}

    # A literal path declared before a templated one that also matches it.
    @router.get("/things/headers")
    def thing_headers():
        return []

    @router.delete("/things/{uid}")
    def delete_thing(uid: str):
        return None

    @router.patch("/things/{uid}")
    def update_thing(uid: str):
        return {}

    # A literal path declared after a templated one that also matches it.
    @router.post("/things/preview")
    def preview_thing():
        return {}

    app.include_router(router)
    register_exception_handlers(app, http_exception_class=http_exception_class)
    return app


@pytest.mark.parametrize("http_exception_class", [StarletteHTTPException, None])
def test_allow_lists_methods_of_every_route_for_the_path(http_exception_class):
    client = TestClient(make_app(http_exception_class))
    response = client.options("/things")
    assert response.status_code == 405
    # No HEAD: FastAPI's GET routes do not serve it, and the schema does not list it
    assert response.headers["Allow"] == "GET, POST"


@pytest.mark.parametrize("http_exception_class", [StarletteHTTPException, None])
def test_allow_is_per_path(http_exception_class):
    client = TestClient(make_app(http_exception_class))
    response = client.post("/things/abc")
    assert response.status_code == 405
    assert response.headers["Allow"] == "DELETE, PATCH"


@pytest.mark.parametrize("http_exception_class", [StarletteHTTPException, None])
def test_allow_ignores_templated_paths_shadowed_by_a_literal(http_exception_class):
    # `/things/{uid}` also matches `/things/headers`, but the schema documents
    # only the literal path's methods for it.
    client = TestClient(make_app(http_exception_class))
    for path, allow in [("/things/headers", "GET"), ("/things/preview", "POST")]:
        response = client.options(path)
        assert response.status_code == 405
        assert response.headers["Allow"] == allow


def test_body_is_the_apps_http_error_body():
    """With an HTTPException handler the app's ErrorResponse is kept, without one
    FastAPI's default body is."""
    with_handler = TestClient(make_app(StarletteHTTPException)).options("/things")
    assert with_handler.json()["type"] == "HTTPException"
    assert with_handler.json()["message"] == "Method Not Allowed"

    without_handler = TestClient(make_app(None)).options("/things")
    assert without_handler.json() == {"detail": "Method Not Allowed"}


def test_unknown_path_is_still_404():
    client = TestClient(make_app(StarletteHTTPException))
    assert client.options("/nothing").status_code == 404
