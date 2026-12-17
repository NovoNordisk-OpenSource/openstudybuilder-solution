"""
Tests for the search of the dictionary terms listing (GET /dictionaries/terms) and the substances
listing (GET /dictionaries/substances): search_mode contains and word. There is no full-text or
semantic search on these listings.
"""

import json
import logging

import pytest
from fastapi.testclient import TestClient

from clinical_mdr_api.main import app
from clinical_mdr_api.tests.integration.utils.api import (
    inject_and_clear_db,
    inject_base_data,
)
from clinical_mdr_api.tests.integration.utils.utils import TestUtils
from clinical_mdr_api.tests.utils.checks import assert_response_status_code

log = logging.getLogger(__name__)

TERMS = "/dictionaries/terms"
SUBSTANCES = "/dictionaries/substances"

codelist_uid: str

# (dictionary_id, name, abbreviation, definition)
SNOMED_TERMS = (
    ("D-MILD", "Mild", "MLD", "Interferes slightly with daily activities"),
    ("D-MODERATE", "Moderate", "MOD", "Interferes somewhat with daily activities"),
    ("D-SEVERE", "Severe", "SEV", "Prevents any daily activities"),
)
# (dictionary_id, name, abbreviation, definition)
UNII_SUBSTANCES = (
    ("U-ASPIRIN", "Aspirin", "ASA", "Nonsteroidal anti-inflammatory drug"),
    ("U-IBUPROFEN", "Ibuprofen", "IBU", "Nonsteroidal anti-inflammatory drug"),
)


@pytest.fixture(scope="module")
def api_client(test_data):
    yield TestClient(app)


@pytest.fixture(scope="module")
def test_data():
    inject_and_clear_db("dictionary-search-modes.api")
    inject_base_data()

    TestUtils.create_library(name="SNOMED", is_editable=True)
    TestUtils.create_library(name="UNII", is_editable=True)

    global codelist_uid
    codelist_uid = TestUtils.create_dictionary_codelist(
        name="Severity Scale", library_name="SNOMED"
    ).codelist_uid
    for dictionary_id, name, abbreviation, definition in SNOMED_TERMS:
        TestUtils.create_dictionary_term(
            codelist_uid=codelist_uid,
            dictionary_id=dictionary_id,
            name=name,
            abbreviation=abbreviation,
            definition=definition,
            library_name="SNOMED",
        )

    unii_codelist_uid = TestUtils.create_dictionary_codelist(
        name="UNII", library_name="UNII"
    ).codelist_uid
    for dictionary_id, name, abbreviation, definition in UNII_SUBSTANCES:
        TestUtils.create_dictionary_term_substance(
            codelist_uid=unii_codelist_uid,
            dictionary_id=dictionary_id,
            name=name,
            abbreviation=abbreviation,
            definition=definition,
        )


def get(api_client, url, expected_status=200, **params):
    response = api_client.get(url, params=params)
    assert_response_status_code(response, expected_status)
    return response.json()


def search_terms(api_client, expected_status=200, **params):
    return get(api_client, TERMS, expected_status, codelist_uid=codelist_uid, **params)


def names(body):
    return [item["name"] for item in body["items"]]


class TestTermsSearch:
    def test_contains_searches_the_name_by_default(self, api_client):
        body = search_terms(api_client, search="mod")
        assert names(body) == ["Moderate"]
        assert all("score" not in item for item in body["items"])

    def test_contains_does_not_search_the_definition_by_default(self, api_client):
        assert search_terms(api_client, search="interferes")["items"] == []

    def test_contains_searches_the_requested_fields(self, api_client):
        body = search_terms(api_client, search="interferes", search_fields="definition")
        assert set(names(body)) == {"Mild", "Moderate"}

        body = search_terms(
            api_client, search="D-SEVERE", search_fields="dictionary_id"
        )
        assert names(body) == ["Severe"]

        body = search_terms(api_client, search="MOD", search_fields="abbreviation")
        assert names(body) == ["Moderate"]

    def test_several_fields_can_be_combined(self, api_client):
        body = search_terms(
            api_client,
            search="interferes",
            search_fields="name,definition",
        )
        assert set(names(body)) == {"Mild", "Moderate"}

    def test_word_matches_whole_words_only(self, api_client):
        assert search_terms(api_client, search="mod", search_mode="word")["items"] == []
        body = search_terms(api_client, search="moderate", search_mode="word")
        assert names(body) == ["Moderate"]

    def test_search_is_anded_with_the_filters_even_with_the_or_operator(
        self, api_client
    ):
        body = search_terms(
            api_client,
            search="e",
            operator="or",
            filters=json.dumps({"dictionary_id": {"v": ["D-MILD"]}}),
        )
        assert body["items"] == []

    def test_search_with_pagination_and_total_count(self, api_client):
        body = search_terms(
            api_client,
            search="D-",
            search_fields="dictionary_id",
            page_size=1,
            page_number=2,
            total_count=True,
        )
        assert len(body["items"]) == 1
        assert body["total"] == 3

    @pytest.mark.parametrize("mode", ["fulltext", "semantic"])
    def test_fulltext_and_semantic_are_not_supported(self, api_client, mode):
        body = search_terms(
            api_client, expected_status=400, search="mod", search_mode=mode
        )
        assert mode in body["message"]

    def test_a_field_that_cannot_be_searched_is_refused(self, api_client):
        body = search_terms(
            api_client, expected_status=400, search="mod", search_fields="status"
        )
        assert "status" in body["message"]

    def test_an_unknown_field_is_refused(self, api_client):
        body = search_terms(
            api_client, expected_status=400, search="mod", search_fields="nope"
        )
        assert "nope" in body["message"]

    def test_without_search_the_listing_is_unchanged(self, api_client):
        body = search_terms(api_client, total_count=True)
        assert body["total"] == 3
        assert all("score" not in item for item in body["items"])


class TestSubstancesSearch:
    def test_contains_searches_the_name_by_default(self, api_client):
        body = get(api_client, SUBSTANCES, search="aspirin")
        assert names(body) == ["Aspirin"]

    def test_contains_searches_the_requested_fields(self, api_client):
        body = get(
            api_client, SUBSTANCES, search="U-IBUPROFEN", search_fields="dictionary_id"
        )
        assert names(body) == ["Ibuprofen"]

    def test_word_matches_whole_words_only(self, api_client):
        assert (
            get(api_client, SUBSTANCES, search="aspi", search_mode="word")["items"]
            == []
        )
        body = get(api_client, SUBSTANCES, search="Aspirin", search_mode="word")
        assert names(body) == ["Aspirin"]

    def test_fulltext_and_semantic_are_not_supported(self, api_client):
        body = get(
            api_client,
            SUBSTANCES,
            expected_status=400,
            search="aspirin",
            search_mode="fulltext",
        )
        assert "fulltext" in body["message"]


def test_terms_table_schema(api_client):
    response = api_client.get("/dictionaries/terms/table-schema")
    assert_response_status_code(response, 200)
    body = response.json()
    assert body["search"]["default_fields"] == ["name"]
    assert set(body["search"]["opt_in_fields"]) == {
        "dictionary_id",
        "abbreviation",
        "definition",
    }
    assert {mode["mode"] for mode in body["search"]["modes"]} == {"contains", "word"}


def test_substances_table_schema(api_client):
    response = api_client.get("/dictionaries/substances/table-schema")
    assert_response_status_code(response, 200)
    body = response.json()
    assert body["search"]["default_fields"] == ["name"]
    assert {mode["mode"] for mode in body["search"]["modes"]} == {"contains", "word"}
