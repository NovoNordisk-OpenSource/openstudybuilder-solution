"""
Tests for POST /ct/catalogues endpoint
"""

import pytest
from fastapi.testclient import TestClient

from clinical_mdr_api.main import app
from clinical_mdr_api.tests.integration.utils.api import (
    drop_db,
    inject_and_clear_db,
)
from clinical_mdr_api.tests.integration.utils.utils import TestUtils
from clinical_mdr_api.tests.utils.checks import assert_response_status_code

EDITABLE_LIBRARY = "Sponsor"
NON_EDITABLE_LIBRARY = "CDISC"


@pytest.fixture(scope="module")
def api_client(test_data):
    yield TestClient(app)


@pytest.fixture(scope="module")
def test_data():
    inject_and_clear_db("ct-catalogues-create.api")
    TestUtils.create_library(EDITABLE_LIBRARY, is_editable=True)
    TestUtils.create_library(NON_EDITABLE_LIBRARY, is_editable=False)

    yield

    drop_db("ct-catalogues-create.api")


def test_create_catalogue(api_client):
    response = api_client.post(
        "/ct/catalogues",
        json={"name": "OSB CT", "library_name": EDITABLE_LIBRARY},
    )
    assert_response_status_code(response, 201)
    assert response.json() == {"name": "OSB CT", "library_name": EDITABLE_LIBRARY}

    response = api_client.get(f"/ct/catalogues?library_name={EDITABLE_LIBRARY}")
    assert_response_status_code(response, 200)
    assert {"name": "OSB CT", "library_name": EDITABLE_LIBRARY} in response.json()


def test_create_catalogue_already_exists(api_client):
    response = api_client.post(
        "/ct/catalogues",
        json={"name": "Duplicated CT", "library_name": EDITABLE_LIBRARY},
    )
    assert_response_status_code(response, 201)

    response = api_client.post(
        "/ct/catalogues",
        json={"name": "Duplicated CT", "library_name": EDITABLE_LIBRARY},
    )
    assert_response_status_code(response, 409)
    res = response.json()
    assert res["type"] == "AlreadyExistsException"
    assert res["message"] == "CT Catalogue with Name 'Duplicated CT' already exists."


def test_create_catalogue_name_unique_across_libraries(api_client):
    TestUtils.create_library("Other editable library", is_editable=True)

    response = api_client.post(
        "/ct/catalogues",
        json={"name": "OSB CT", "library_name": "Other editable library"},
    )
    assert_response_status_code(response, 409)


def test_create_catalogue_library_does_not_exist(api_client):
    response = api_client.post(
        "/ct/catalogues",
        json={"name": "Orphan CT", "library_name": "Unknown library"},
    )
    assert_response_status_code(response, 400)
    res = response.json()
    assert res["type"] == "BusinessLogicException"
    assert res["message"] == "Library with Name 'Unknown library' doesn't exist."


def test_create_catalogue_library_not_editable(api_client):
    response = api_client.post(
        "/ct/catalogues",
        json={"name": "Not Allowed CT", "library_name": NON_EDITABLE_LIBRARY},
    )
    assert_response_status_code(response, 400)
    res = response.json()
    assert res["type"] == "BusinessLogicException"
    assert (
        res["message"]
        == f"Library with Name '{NON_EDITABLE_LIBRARY}' doesn't allow to add new items."
    )


@pytest.mark.parametrize(
    "payload",
    [
        {"name": "", "library_name": EDITABLE_LIBRARY},
        {"name": "No Library CT"},
        {"library_name": EDITABLE_LIBRARY},
    ],
)
def test_create_catalogue_invalid_payload(api_client, payload):
    response = api_client.post("/ct/catalogues", json=payload)
    assert_response_status_code(response, 400)
