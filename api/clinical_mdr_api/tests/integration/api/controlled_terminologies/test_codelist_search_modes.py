"""
Tests for the search of the codelists listing: search_mode contains, word and fulltext,
and the validation of the searched fields against the table schema.
The semantic mode is tested in test_codelist_semantic_search.py.
"""

import json
import logging

import pytest
from fastapi.testclient import TestClient
from neomodel import db

from clinical_mdr_api.main import app
from clinical_mdr_api.tests.integration.utils.api import (
    inject_and_clear_db,
    inject_base_data,
)
from clinical_mdr_api.tests.integration.utils.utils import TestUtils
from clinical_mdr_api.tests.utils.checks import assert_response_status_code

log = logging.getLogger(__name__)

URL = "/ct/codelists"

# name, submission value, NCI preferred name
CODELISTS = (
    ("Cell Type", "CELLTYPE", "Cell classification"),
    ("Cellular Response", "CELLRESP", "Response of the tissue"),
    ("T-cell Subtype", "TCELLSUB", None),
    ("Dosing Pathway", "DOSEPATH", "Pathway wording"),
    ("Alzheimer's Disease", "ALZDIS", None),
    ("Stage of Alzheimer's Disease", "ALZSTAGE", None),
    ("Parkinson's Disease", "PARKDIS", None),
    ("COVID-19 Assessment", "COVIDASSESS", None),
)


def create_fulltext_index():
    db.cypher_query("""
        CREATE FULLTEXT INDEX codelist_fulltext_index IF NOT EXISTS
        FOR (n:CTCodelistNameValue|CTCodelistAttributesValue)
        ON EACH [n.name, n.submission_value, n.preferred_term]
        OPTIONS {indexConfig: {`fulltext.analyzer`: 'classic'}}
        """)
    db.cypher_query("CALL db.awaitIndexes(300)")


@pytest.fixture(scope="module")
def api_client(test_data):
    yield TestClient(app)


@pytest.fixture(scope="module")
def test_data():
    inject_and_clear_db("ct-codelist-search-modes.api")
    inject_base_data(inject_unit_subset=False)
    create_fulltext_index()

    for name, submission_value, nci_preferred_name in CODELISTS:
        TestUtils.create_ct_codelist(
            catalogue_name="SDTM CT",
            name=name,
            sponsor_preferred_name=name,
            submission_value=submission_value,
            nci_preferred_name=nci_preferred_name,
            library_name="Sponsor",
            approve=True,
            extensible=True,
        )
    db.cypher_query("CALL db.awaitIndexes(300)")


def search(api_client, expected_status=200, **params):
    response = api_client.get(URL, params=params)
    assert_response_status_code(response, expected_status)
    return response.json()


def submission_values(body):
    return [item["attributes"]["submission_value"] for item in body["items"]]


def test_contains_searches_the_name_by_default(api_client):
    body = search(api_client, search="cell")
    assert set(submission_values(body)) == {"CELLTYPE", "CELLRESP", "TCELLSUB"}
    assert all("score" not in item for item in body["items"])


def test_contains_searches_the_nci_preferred_name_by_default(api_client):
    assert submission_values(search(api_client, search="tissue")) == ["CELLRESP"]


def test_contains_is_case_insensitive(api_client):
    assert set(submission_values(search(api_client, search="CELL TYPE"))) == {
        "CELLTYPE"
    }


def test_contains_does_not_search_the_submission_value_by_default(api_client):
    assert search(api_client, search="DOSEPATH")["items"] == []


def test_contains_searches_the_requested_fields(api_client):
    body = search(
        api_client,
        search="dosepath",
        search_fields="name.name,attributes.nci_preferred_name,attributes.submission_value",
    )
    assert submission_values(body) == ["DOSEPATH"]

    body = search(
        api_client, search="tissue", search_fields="attributes.nci_preferred_name"
    )
    assert submission_values(body) == ["CELLRESP"]


def test_contains_in_the_codelist_uid(api_client):
    uid = search(api_client, search="Dosing Pathway")["items"][0]["codelist_uid"]
    body = search(api_client, search=uid, search_fields="codelist_uid")
    assert [item["codelist_uid"] for item in body["items"]] == [uid]


def test_word_matches_whole_words_only(api_client):
    body = search(api_client, search="cell", search_mode="word")
    assert set(submission_values(body)) == {"CELLTYPE", "TCELLSUB"}


def test_word_is_case_insensitive(api_client):
    body = search(api_client, search="CELL", search_mode="word")
    assert set(submission_values(body)) == {"CELLTYPE", "TCELLSUB"}


def test_word_takes_the_search_string_literally(api_client):
    assert search(api_client, search=".*", search_mode="word")["items"] == []
    assert search(api_client, search="(cell", search_mode="word")["items"] == []


def test_word_searches_the_requested_fields(api_client):
    body = search(
        api_client,
        search="CELLRESP",
        search_mode="word",
        search_fields="attributes.submission_value",
    )
    assert submission_values(body) == ["CELLRESP"]


def test_search_is_anded_with_the_filters_even_with_the_or_operator(api_client):
    body = search(
        api_client,
        search="cell",
        operator="or",
        filters=json.dumps(
            {
                "attributes.submission_value": {"v": ["DOSEPATH"]},
                "library_name": {"v": ["Sponsor"]},
            }
        ),
    )
    assert body["items"] == []


def test_search_with_filters(api_client):
    body = search(
        api_client,
        search="cell",
        filters=json.dumps({"attributes.submission_value": {"v": ["CELLRESP"]}}),
    )
    assert submission_values(body) == ["CELLRESP"]


def test_search_with_pagination_and_total_count(api_client):
    body = search(
        api_client,
        search="cell",
        page_size=2,
        page_number=2,
        total_count=True,
        sort_by=json.dumps({"attributes.submission_value": True}),
    )
    assert submission_values(body) == ["TCELLSUB"]
    assert body["total"] == 3


def test_search_with_scope(api_client):
    assert search(api_client, search="cell", catalogue_name="SDTM CT")["items"]
    assert search(api_client, search="cell", library_name="CDISC")["items"] == []
    search(api_client, expected_status=404, search="cell", catalogue_name="Unknown CT")


def test_wildcard_filter_searches_the_declared_fields_only(api_client):
    wildcard = lambda value: json.dumps({"*": {"v": [value]}})  # noqa: E731

    # name, submission value, NCI preferred name: declared searchable
    assert submission_values(search(api_client, filters=wildcard("pathway"))) == [
        "DOSEPATH"
    ]
    assert submission_values(search(api_client, filters=wildcard("tissue"))) == [
        "CELLRESP"
    ]
    # status and library are not
    assert search(api_client, filters=wildcard("final"))["items"] == []
    assert search(api_client, filters=wildcard("sponsor"))["items"] == []


def test_fulltext_returns_scored_codelists_by_decreasing_score(api_client):
    body = search(api_client, search="cell", search_mode="fulltext")
    items = body["items"]
    assert items
    assert {item["attributes"]["submission_value"] for item in items} <= {
        "CELLTYPE",
        "CELLRESP",
        "TCELLSUB",
    }
    scores = [item["score"] for item in items]
    assert all(score > 0 for score in scores)
    assert scores == sorted(scores, reverse=True)


def test_fulltext_searches_the_requested_fields(api_client):
    body = search(
        api_client,
        search="DOSEPATH",
        search_mode="fulltext",
        search_fields="attributes.submission_value",
    )
    assert submission_values(body) == ["DOSEPATH"]

    body = search(
        api_client,
        search="DOSEPATH",
        search_mode="fulltext",
        search_fields="name.name",
    )
    assert body["items"] == []


def test_fulltext_searches_the_name_by_default_and_any_combination_of_its_fields(
    api_client,
):
    assert search(api_client, search="DOSEPATH", search_mode="fulltext")["items"] == []
    assert "DOSEPATH" in submission_values(
        search(api_client, search="Dosing Pathway", search_mode="fulltext")
    )
    # The submission value alone, or together with the name
    for fields in (
        "attributes.submission_value",
        "name.name,attributes.submission_value",
    ):
        assert submission_values(
            search(
                api_client,
                search="DOSEPATH",
                search_mode="fulltext",
                search_fields=fields,
            )
        ) == ["DOSEPATH"]
    both = search(
        api_client,
        search="Dosing Pathway",
        search_mode="fulltext",
        search_fields="name.name,attributes.submission_value",
    )
    assert "DOSEPATH" in submission_values(both)


def test_fulltext_searches_the_nci_preferred_name_by_default(api_client):
    # With a typo
    assert submission_values(
        search(api_client, search="tisue", search_mode="fulltext")
    ) == ["CELLRESP"]


def test_fulltext_does_not_search_the_codelist_name(api_client):
    # The codelist name is not the sponsor preferred name: it is a generated value here
    body = search(
        api_client,
        expected_status=400,
        search="cell",
        search_mode="fulltext",
        search_fields="attributes.name",
    )
    assert "attributes.name" in body["message"]


def test_fulltext_with_filters_and_pagination(api_client):
    body = search(
        api_client,
        search="cell",
        search_mode="fulltext",
        filters=json.dumps({"library_name": {"v": ["Sponsor"]}}),
        page_size=1,
        total_count=True,
    )
    assert len(body["items"]) == 1
    assert body["total"] >= 2


def test_fulltext_sort_by_overrides_score_order(api_client):
    body = search(
        api_client,
        search="cell",
        search_mode="fulltext",
        sort_by=json.dumps({"attributes.submission_value": False}),
    )
    values = submission_values(body)
    assert values == sorted(values, reverse=True)


def test_fulltext_without_a_match(api_client):
    body = search(api_client, search="zzzzzzzz", search_mode="fulltext")
    assert body["items"] == []


@pytest.mark.parametrize("search_mode", ["contains", "word", "fulltext", "semantic"])
def test_a_field_that_cannot_be_searched_is_refused(api_client, search_mode):
    body = search(
        api_client,
        expected_status=400,
        search="cell",
        search_mode=search_mode,
        search_fields="name.status",
    )
    assert "name.status" in body["message"]


def test_a_field_that_does_not_exist_is_refused(api_client):
    body = search(api_client, expected_status=400, search="cell", search_fields="nope")
    assert "nope" in body["message"]


def test_a_mode_that_does_not_exist_is_refused(api_client):
    search(api_client, expected_status=400, search="cell", search_mode="magic")


def test_the_listing_without_search_is_unchanged(api_client):
    body = search(api_client, total_count=True)
    assert body["total"] >= len(CODELISTS)
    assert all("score" not in item for item in body["items"])


def test_fulltext_respects_max_results_preference(api_client):
    api_client.patch(
        "/admin/global-preferences", json={"fulltext_search_max_results": 1}
    )
    try:
        body = search(api_client, search="cell", search_mode="fulltext")
        assert len(body["items"]) <= 1
    finally:
        api_client.patch(
            "/admin/global-preferences", json={"fulltext_search_max_results": 200}
        )


def test_fulltext_max_results_preference_is_exposed_to_the_admin_page(api_client):
    response = api_client.get("/admin/global-preferences")
    assert_response_status_code(response, 200)
    body = response.json()
    assert body["preferences"]["fulltext_search_max_results"] == 200
    metadata = body["metadata"]["fulltext_search_max_results"]
    assert (metadata["type"], metadata["min"], metadata["max"]) == ("integer", 1, 1000)


@pytest.mark.parametrize(
    "text",
    [
        "Alzheimer",
        "alzheimer's disease",
        "Alzheimers disease",
        "Alzheimer diseases",
        "Alzeimer",
        "Alzhei",
        "disease alzheimer",
    ],
)
def test_fulltext_finds_alzheimers_disease_despite_typos_plurals_and_possessives(
    api_client, text
):
    body = search(api_client, search=text, search_mode="fulltext")
    assert "ALZDIS" in submission_values(body)
    assert "PARKDIS" not in submission_values(body)


def test_fulltext_requires_all_the_words(api_client):
    body = search(api_client, search="Alzheimer Parkinson", search_mode="fulltext")
    assert body["items"] == []

    body = search(api_client, search="Parkinson disease", search_mode="fulltext")
    assert submission_values(body) == ["PARKDIS"]


def test_fulltext_ignores_stop_words(api_client):
    body = search(api_client, search="stage of the alzheimer", search_mode="fulltext")
    assert submission_values(body) == ["ALZSTAGE"]


def test_fulltext_with_only_stop_words_finds_nothing(api_client):
    body = search(api_client, search="of the", search_mode="fulltext")
    assert body["items"] == []


def test_fulltext_splits_hyphenated_words(api_client):
    assert "TCELLSUB" in submission_values(
        search(api_client, search="T-cell", search_mode="fulltext")
    )
    assert "TCELLSUB" in submission_values(
        search(api_client, search="t cell subtype", search_mode="fulltext")
    )


def test_fulltext_best_match_comes_first(api_client):
    body = search(api_client, search="Alzheimer's Disease", search_mode="fulltext")
    assert submission_values(body)[0] == "ALZDIS"


@pytest.mark.parametrize(
    "text",
    ["COVID-19", "covid-19 assessment", "COVID 19", "covid", "19", "assessmnt covid"],
)
def test_fulltext_finds_words_the_index_keeps_together_because_of_digits(
    api_client, text
):
    # The index reads "COVID-19" as a single word, but "T-cell" as two
    body = search(api_client, search=text, search_mode="fulltext")
    assert "COVIDASSESS" in submission_values(body)


@pytest.mark.parametrize(
    "text",
    [
        'a" OR name:*',
        "*:*",
        "x) OR (y",
        "[1 TO 5]",
        "{a TO z}",
        "a&&b || !c",
        "\\\\",
    ],
)
def test_fulltext_lucene_syntax_finds_nothing(api_client, text):
    # No Lucene syntax error, and the operators do not widen the search to all the codelists
    assert search(api_client, search=text, search_mode="fulltext")["items"] == []


@pytest.mark.parametrize("text", ["name:alzheimer", "alzheimer^100", "alzheimer~"])
def test_fulltext_operators_next_to_a_word_do_not_widen_the_search(api_client, text):
    body = search(api_client, search=text, search_mode="fulltext")
    assert "PARKDIS" not in submission_values(body)
    assert "COVIDASSESS" not in submission_values(body)
