"""
Tests for PATCH /ct/codelists/{codelist_uid}/catalogues endpoint
"""

import pytest
from fastapi.testclient import TestClient

from clinical_mdr_api.main import app
from clinical_mdr_api.tests.integration.utils.api import (
    inject_and_clear_db,
    inject_base_data,
)
from clinical_mdr_api.tests.integration.utils.utils import TestUtils
from clinical_mdr_api.tests.utils.checks import assert_response_status_code

URL = "/ct/codelists"

INITIAL_CATALOGUE = "SDTM CT"
CATALOGUE_A = "Catalogue A"
CATALOGUE_B = "Catalogue B"
OTHER_LIBRARY = "Other editable library"


@pytest.fixture(scope="module")
def api_client(test_data):
    yield TestClient(app)


@pytest.fixture(scope="module")
def test_data():
    inject_and_clear_db("ct-codelist-catalogues.api")
    inject_base_data(inject_unit_subset=False)

    TestUtils.create_ct_catalogue(catalogue_name=CATALOGUE_A)
    TestUtils.create_ct_catalogue(catalogue_name=CATALOGUE_B)
    TestUtils.create_library(OTHER_LIBRARY, is_editable=True)

    yield


def _create_sponsor_codelist(name: str):
    return TestUtils.create_ct_codelist(
        catalogue_name=INITIAL_CATALOGUE,
        name=name,
        library_name="Sponsor",
        approve=True,
    )


def _get_catalogue_names(api_client, codelist_uid: str) -> list[str]:
    names_catalogues = None
    for endpoint in ("names", "attributes"):
        response = api_client.get(f"{URL}/{codelist_uid}/{endpoint}")
        assert_response_status_code(response, 200)
        catalogues = sorted(response.json()["catalogue_names"])
        if names_catalogues is not None:
            assert catalogues == names_catalogues
        names_catalogues = catalogues
    return names_catalogues


def test_replace_catalogues(api_client):
    codelist = _create_sponsor_codelist("codelist to move between catalogues")
    assert _get_catalogue_names(api_client, codelist.codelist_uid) == [
        INITIAL_CATALOGUE
    ]

    response = api_client.patch(
        f"{URL}/{codelist.codelist_uid}/catalogues",
        json={"catalogue_names": [CATALOGUE_A, CATALOGUE_B]},
    )
    assert_response_status_code(response, 200)
    res = response.json()
    assert res["codelist_uid"] == codelist.codelist_uid
    assert res["library_name"] == "Sponsor"
    assert sorted(res["catalogue_names"]) == [CATALOGUE_A, CATALOGUE_B]

    # The previous catalogue link is gone, and the change is visible on the codelist
    assert sorted(_get_catalogue_names(api_client, codelist.codelist_uid)) == [
        CATALOGUE_A,
        CATALOGUE_B,
    ]

    response = api_client.patch(
        f"{URL}/{codelist.codelist_uid}/catalogues",
        json={"catalogue_names": [CATALOGUE_B]},
    )
    assert_response_status_code(response, 200)
    assert response.json()["catalogue_names"] == [CATALOGUE_B]


def test_duplicated_catalogue_names_are_ignored(api_client):
    codelist = _create_sponsor_codelist("codelist with duplicated catalogues")

    response = api_client.patch(
        f"{URL}/{codelist.codelist_uid}/catalogues",
        json={"catalogue_names": [CATALOGUE_A, CATALOGUE_A]},
    )
    assert_response_status_code(response, 200)
    assert response.json()["catalogue_names"] == [CATALOGUE_A]


def test_update_catalogues_does_not_change_other_codelists(api_client):
    changed = _create_sponsor_codelist("codelist that is changed")
    untouched = _create_sponsor_codelist("codelist that is not changed")

    response = api_client.patch(
        f"{URL}/{changed.codelist_uid}/catalogues",
        json={"catalogue_names": [CATALOGUE_A]},
    )
    assert_response_status_code(response, 200)

    assert _get_catalogue_names(api_client, untouched.codelist_uid) == [
        INITIAL_CATALOGUE
    ]


def test_update_catalogues_catalogue_does_not_exist(api_client):
    codelist = _create_sponsor_codelist("codelist with unknown catalogue")

    response = api_client.patch(
        f"{URL}/{codelist.codelist_uid}/catalogues",
        json={"catalogue_names": [CATALOGUE_A, "Unknown catalogue"]},
    )
    assert_response_status_code(response, 400)
    res = response.json()
    assert res["type"] == "ValidationException"
    assert res["message"] == "Catalogue with Name 'Unknown catalogue' doesn't exist."

    # Nothing was changed
    assert _get_catalogue_names(api_client, codelist.codelist_uid) == [
        INITIAL_CATALOGUE
    ]


def test_update_catalogues_not_a_sponsor_codelist(api_client):
    codelist = TestUtils.create_ct_codelist(
        catalogue_name=INITIAL_CATALOGUE,
        name="codelist of another library",
        library_name=OTHER_LIBRARY,
        approve=True,
    )

    response = api_client.patch(
        f"{URL}/{codelist.codelist_uid}/catalogues",
        json={"catalogue_names": [CATALOGUE_A]},
    )
    assert_response_status_code(response, 400)
    res = response.json()
    assert res["type"] == "BusinessLogicException"
    assert (
        res["message"]
        == "Catalogues can only be changed on codelists of the 'Sponsor' library, "
        f"but codelist '{codelist.codelist_uid}' belongs to the '{OTHER_LIBRARY}' library."
    )

    assert _get_catalogue_names(api_client, codelist.codelist_uid) == [
        INITIAL_CATALOGUE
    ]


def test_update_catalogues_codelist_does_not_exist(api_client):
    response = api_client.patch(
        f"{URL}/UnknownCodelist_999999/catalogues",
        json={"catalogue_names": [CATALOGUE_A]},
    )
    assert_response_status_code(response, 404)


def test_update_catalogues_invalid_payload(api_client):
    codelist = _create_sponsor_codelist("codelist with invalid payload")

    response = api_client.patch(f"{URL}/{codelist.codelist_uid}/catalogues", json={})
    assert_response_status_code(response, 400)
