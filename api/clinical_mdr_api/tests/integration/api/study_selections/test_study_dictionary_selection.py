"""
Tests for /studies/{study_uid}/study-dictionary-selections endpoints
"""

import logging
from typing import Any

import pytest
from fastapi.testclient import TestClient

from clinical_mdr_api.main import app
from clinical_mdr_api.models.dictionaries.dictionary_term import DictionaryTerm
from clinical_mdr_api.models.study_selections.study import Study
from clinical_mdr_api.tests.integration.utils.api import (
    inject_and_clear_db,
    inject_base_data,
)
from clinical_mdr_api.tests.integration.utils.utils import TestUtils
from clinical_mdr_api.tests.utils.checks import assert_response_status_code

log = logging.getLogger(__name__)

# Global variables shared between fixtures and tests
study: Study
snomed_term_1: DictionaryTerm
snomed_term_2: DictionaryTerm
ucum_term: DictionaryTerm
test_data_dict: dict[str, Any]


@pytest.fixture(scope="module")
def api_client(test_data):
    """Create FastAPI test client
    using the database name set in the `test_data` fixture"""
    yield TestClient(app)


@pytest.fixture(scope="module")
def test_data():
    """Initialize test data"""
    inject_and_clear_db("studydictionaryselectionapi")

    global study
    global test_data_dict
    global snomed_term_1
    global snomed_term_2
    global ucum_term
    _, test_data_dict = inject_base_data()

    study = TestUtils.create_study()
    TestUtils.create_library(name="SNOMED", is_editable=True)
    TestUtils.create_library(name="UCUM", is_editable=True)
    snomed = TestUtils.create_dictionary_codelist(name="SNOMED", library_name="SNOMED")
    ucum = TestUtils.create_dictionary_codelist(name="UCUM", library_name="UCUM")
    snomed_term_1 = TestUtils.create_dictionary_term(
        codelist_uid=snomed.codelist_uid, library_name="SNOMED"
    )
    snomed_term_2 = TestUtils.create_dictionary_term(
        codelist_uid=snomed.codelist_uid, library_name="SNOMED"
    )
    ucum_term = TestUtils.create_dictionary_term(
        codelist_uid=ucum.codelist_uid, library_name="UCUM"
    )
    yield


@pytest.mark.order("last")
def test_integrity_checks_for_all_studies(api_client):
    """Must run at the END to check the health of the database after all other tests."""
    TestUtils.run_integrity_checks_for_all_studies(api_client)


def test_study_dictionary_selection_crud_operations(api_client):
    base_url = f"/studies/{study.uid}/study-dictionary-selections"

    # create
    response = api_client.post(
        base_url,
        json={"dictionary_term_uid": snomed_term_1.term_uid, "description": "first"},
    )
    res = response.json()
    assert_response_status_code(response, 201)
    assert res["study_uid"] == study.uid
    assert res["dictionary_term"]["uid"] == snomed_term_1.term_uid
    assert res["dictionary_term"]["name"] == snomed_term_1.name
    assert res["dictionary_term"]["codelist_name"] == "SNOMED"
    assert res["description"] == "first"
    assert res["automatically_created"] is False
    assert res["author_username"]
    dictionary_selection_uid = res["uid"]

    # a second term of the same codelist is rejected
    response = api_client.post(
        base_url, json={"dictionary_term_uid": snomed_term_2.term_uid}
    )
    assert_response_status_code(response, 409)
    assert "SNOMED" in response.json()["message"]

    # a term of another codelist is accepted
    response = api_client.post(
        base_url, json={"dictionary_term_uid": ucum_term.term_uid}
    )
    assert_response_status_code(response, 201)
    ucum_version_uid = response.json()["uid"]

    # unknown term
    response = api_client.post(base_url, json={"dictionary_term_uid": "unknown"})
    assert_response_status_code(response, 404)

    # list and get
    response = api_client.get(base_url)
    assert_response_status_code(response, 200)
    assert [item["uid"] for item in response.json()] == [
        dictionary_selection_uid,
        ucum_version_uid,
    ]
    response = api_client.get(f"{base_url}/{dictionary_selection_uid}")
    assert_response_status_code(response, 200)
    assert response.json()["dictionary_term"]["uid"] == snomed_term_1.term_uid

    # patch: term swap within the same codelist keeps the description
    response = api_client.patch(
        f"{base_url}/{dictionary_selection_uid}",
        json={"dictionary_term_uid": snomed_term_2.term_uid},
    )
    res = response.json()
    assert_response_status_code(response, 200)
    assert res["dictionary_term"]["uid"] == snomed_term_2.term_uid
    assert res["description"] == "first"

    # patch: moving to a codelist that is already used is rejected
    response = api_client.patch(
        f"{base_url}/{dictionary_selection_uid}",
        json={"dictionary_term_uid": ucum_term.term_uid},
    )
    assert_response_status_code(response, 409)

    # patch: nothing to change
    response = api_client.patch(
        f"{base_url}/{dictionary_selection_uid}", json={"description": "first"}
    )
    assert_response_status_code(response, 400)

    # audit trails
    response = api_client.get(f"{base_url}/{dictionary_selection_uid}/audit-trail")
    assert_response_status_code(response, 200)
    assert len(response.json()) >= 2
    response = api_client.get(f"{base_url}/audit-trail")
    assert_response_status_code(response, 200)

    # delete
    response = api_client.delete(f"{base_url}/{ucum_version_uid}")
    assert_response_status_code(response, 204)
    response = api_client.get(f"{base_url}/{ucum_version_uid}")
    assert_response_status_code(response, 400)
    assert (
        response.json()["message"]
        == f"The StudyDictionarySelection with UID '{ucum_version_uid}' doesn't exist."
    )


def test_dictionary_selection_modify_actions_on_locked_study(api_client):
    base_url = f"/studies/{study.uid}/study-dictionary-selections"
    existing = api_client.get(base_url).json()
    assert len(existing) == 1
    dictionary_selection_uid = existing[0]["uid"]

    # locking requires a study standard version (CT package) to be selected
    TestUtils.set_study_standard_version(study_uid=study.uid)

    response = api_client.patch(
        f"/studies/{study.uid}",
        json={"current_metadata": {"study_description": {"study_title": "new title"}}},
    )
    assert_response_status_code(response, 200)
    response = api_client.post(
        f"/studies/{study.uid}/locks",
        json={
            "change_description": "Lock 1",
            "reason_for_change_uid": test_data_dict["reason_for_lock_terms"][
                0
            ].term_uid,
        },
    )
    assert_response_status_code(response, 201)

    locked_message = f"Study with UID '{study.uid}' is locked."
    response = api_client.post(
        base_url, json={"dictionary_term_uid": ucum_term.term_uid}
    )
    assert_response_status_code(response, 400)
    assert response.json()["message"] == locked_message
    response = api_client.patch(
        f"{base_url}/{dictionary_selection_uid}", json={"description": "other"}
    )
    assert_response_status_code(response, 400)
    assert response.json()["message"] == locked_message
    response = api_client.delete(f"{base_url}/{dictionary_selection_uid}")
    assert_response_status_code(response, 400)
    assert response.json()["message"] == locked_message

    # selections remain readable on the locked study
    response = api_client.get(base_url)
    assert_response_status_code(response, 200)
    assert len(response.json()) == 1

    response = api_client.post(
        f"/studies/{study.uid}/unlocks",
        json={
            "change_description": "Unlock",
            "reason_for_change_uid": test_data_dict["reason_for_unlock_terms"][
                0
            ].term_uid,
        },
    )
    assert_response_status_code(response, 201)
    response = api_client.delete(f"{base_url}/{dictionary_selection_uid}")
    assert_response_status_code(response, 204)
