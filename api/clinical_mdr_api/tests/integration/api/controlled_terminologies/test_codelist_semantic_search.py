"""
Tests for the semantic search mode of the codelists listing.
Requires Neo4j 2026.01+ (Cypher 25 SEARCH clause) and the embedding model to be available.
"""

import json
import logging
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from neomodel import db

from clinical_mdr_api.main import app
from clinical_mdr_api.models.controlled_terminologies.ct_term import CTTerm
from clinical_mdr_api.tests.integration.utils.api import (
    inject_and_clear_db,
    inject_base_data,
)
from clinical_mdr_api.tests.integration.utils.utils import TestUtils
from clinical_mdr_api.tests.utils.checks import assert_response_status_code
from common.config import settings

log = logging.getLogger(__name__)

# The ranking tests need meaning-based similarity, which the mock does not give
pytestmark = pytest.mark.usefixtures("real_embeddings")

URL = "/ct/codelists"
SEMANTIC = {"search_mode": "semantic"}

route_term: CTTerm
package_name: str


def create_vector_index():
    db.cypher_query(f"""
        CREATE VECTOR INDEX codelist_name_embedding_index IF NOT EXISTS
        FOR (n:CTCodelistNameValue) ON (n.embedding)
        OPTIONS {{ indexConfig: {{
            `vector.dimensions`: {settings.embedding_dimensions},
            `vector.similarity_function`: 'cosine'
        }} }}
        """)
    db.cypher_query("CALL db.awaitIndexes(300)")


@pytest.fixture(scope="module")
def api_client(test_data):
    yield TestClient(app)


@pytest.fixture(scope="module")
def test_data():
    inject_and_clear_db("ct-codelist-semantic-search.api")
    inject_base_data(inject_unit_subset=False)
    create_vector_index()

    codelists = {}
    for name, submission_value, is_ordinal in (
        ("Adverse Event Severity", "AESEV", True),
        ("Administration Route Selection", "ADMROUTE", False),
        ("Blood Pressure Position", "BPPOS", False),
    ):
        codelists[submission_value] = TestUtils.create_ct_codelist(
            catalogue_name="SDTM CT",
            name=name,
            sponsor_preferred_name=name,
            submission_value=submission_value,
            library_name="Sponsor",
            approve=True,
            extensible=True,
            is_ordinal=is_ordinal,
        )

    global route_term
    route_term = TestUtils.create_ct_term(
        codelist_uid=codelists["ADMROUTE"].codelist_uid,
        sponsor_preferred_name="Oral",
        submission_value="ORAL",
        order=1,
        library_name="Sponsor",
        approve=True,
    )

    # The codelists of this package are not related to the ones above
    global package_name
    package_name = "SDTM CT 2020-03-27"
    TestUtils.create_ct_package(
        catalogue="SDTM CT",
        name=package_name,
        approve_elements=False,
        effective_date=datetime(2020, 3, 27, tzinfo=UTC),
    )
    db.cypher_query("CALL db.awaitIndexes(300)")


def test_the_real_embedding_model_is_used(api_client):
    assert settings.embedding_mock is False


def test_embedding_is_saved_on_creation(api_client):
    rows, _ = db.cypher_query(
        "MATCH (v:CTCodelistNameValue {name: 'Administration Route Selection'}) "
        "RETURN size(v.embedding)"
    )
    assert rows[0][0] == settings.embedding_dimensions


def test_semantic_search_returns_closest_codelist_first(api_client):
    response = api_client.get(
        URL, params={**SEMANTIC, "search": "how severe was the event"}
    )
    assert_response_status_code(response, 200)
    items = response.json()["items"]
    assert items
    assert items[0]["attributes"]["submission_value"] == "AESEV"
    scores = [item["score"] for item in items]
    assert all(0 <= score <= 1 for score in scores)
    assert scores == sorted(scores, reverse=True)


def test_semantic_search_returns_same_schema_as_codelists_listing_plus_score(
    api_client,
):
    listing = api_client.get(
        "/ct/codelists",
        params={
            "filters": json.dumps({"name.name": {"v": ["Adverse Event Severity"]}})
        },
    ).json()["items"][0]
    response = api_client.get(
        URL, params={**SEMANTIC, "search": "how severe was the event"}
    )
    assert_response_status_code(response, 200)
    item = next(
        item
        for item in response.json()["items"]
        if item["codelist_uid"] == listing["codelist_uid"]
    )
    assert item == {**listing, "score": item["score"]}


def test_semantic_search_ordinal_filter(api_client):
    response = api_client.get(
        URL,
        params={
            **SEMANTIC,
            "search": "position",
            "filters": json.dumps({"name.is_ordinal": {"v": [True]}}),
        },
    )
    assert_response_status_code(response, 200)
    assert {
        item["attributes"]["submission_value"] for item in response.json()["items"]
    } <= {"AESEV"}


def test_semantic_search_generic_filters(api_client):
    response = api_client.get(
        URL,
        params={
            **SEMANTIC,
            "search": "administration",
            "filters": json.dumps({"attributes.submission_value": {"v": ["ADMROUTE"]}}),
        },
    )
    assert_response_status_code(response, 200)
    items = response.json()["items"]
    assert [item["attributes"]["submission_value"] for item in items] == ["ADMROUTE"]


def test_semantic_search_catalogue_filter(api_client):
    response = api_client.get(
        URL,
        params={**SEMANTIC, "search": "administration", "catalogue_name": "SDTM CT"},
    )
    assert_response_status_code(response, 200)
    items = response.json()["items"]
    assert items
    assert all("SDTM CT" in item["catalogue_names"] for item in items)


def test_semantic_search_unknown_catalogue(api_client):
    response = api_client.get(
        URL,
        params={**SEMANTIC, "search": "administration", "catalogue_name": "Unknown CT"},
    )
    assert_response_status_code(response, 404)


def test_semantic_search_library_filter(api_client):
    response = api_client.get(
        URL, params={**SEMANTIC, "search": "administration", "library_name": "Sponsor"}
    )
    assert_response_status_code(response, 200)
    items = response.json()["items"]
    assert items
    assert {item["library_name"] for item in items} == {"Sponsor"}


def test_semantic_search_unknown_library(api_client):
    response = api_client.get(
        URL, params={**SEMANTIC, "search": "administration", "library_name": "Unknown"}
    )
    assert_response_status_code(response, 404)


def test_semantic_search_term_filter(api_client):
    response = api_client.get(
        URL,
        params={
            **SEMANTIC,
            "search": "administration",
            "term_filter": json.dumps(
                {"term_uids": [route_term.term_uid], "operator": "and"}
            ),
        },
    )
    assert_response_status_code(response, 200)
    items = response.json()["items"]
    assert [item["attributes"]["submission_value"] for item in items] == ["ADMROUTE"]


def test_semantic_search_package_filter(api_client):
    response = api_client.get(
        URL, params={**SEMANTIC, "search": "codelist", "package": package_name}
    )
    assert_response_status_code(response, 200)
    submission_values = {
        item["attributes"]["submission_value"] for item in response.json()["items"]
    }
    assert submission_values
    assert not submission_values & {"AESEV", "ADMROUTE", "BPPOS"}


def test_semantic_search_unknown_package(api_client):
    response = api_client.get(
        URL, params={**SEMANTIC, "search": "codelist", "package": "Unknown package"}
    )
    assert_response_status_code(response, 404)


def test_semantic_search_sort_by_overrides_score_order(api_client):
    response = api_client.get(
        URL,
        params={
            **SEMANTIC,
            "search": "administration",
            "sort_by": json.dumps({"codelist_uid": False}),
        },
    )
    assert_response_status_code(response, 200)
    uids = [item["codelist_uid"] for item in response.json()["items"]]
    assert uids == sorted(uids, reverse=True)


def test_semantic_search_pagination_and_total_count(api_client):
    response = api_client.get(
        URL,
        params={
            **SEMANTIC,
            "search": "administration",
            "page_size": 1,
            "page_number": 2,
            "total_count": True,
        },
    )
    assert_response_status_code(response, 200)
    body = response.json()
    assert len(body["items"]) == 1
    assert body["total"] >= 2


def test_semantic_search_respects_max_results_preference(api_client):
    api_client.patch(
        "/admin/global-preferences", json={"semantic_search_max_results": 1}
    )
    try:
        response = api_client.get(URL, params={**SEMANTIC, "search": "administration"})
        assert_response_status_code(response, 200)
        assert len(response.json()["items"]) <= 1
    finally:
        api_client.patch(
            "/admin/global-preferences", json={"semantic_search_max_results": 50}
        )


def test_semantic_mode_without_search_returns_the_plain_listing(api_client):
    response = api_client.get(URL, params=SEMANTIC)
    assert_response_status_code(response, 200)
    assert all("score" not in item for item in response.json()["items"])


def test_semantic_search_only_in_the_name(api_client):
    response = api_client.get(
        URL, params={**SEMANTIC, "search": "position", "search_fields": "name.name"}
    )
    assert_response_status_code(response, 200)

    response = api_client.get(
        URL,
        params={**SEMANTIC, "search": "position", "search_fields": "attributes.name"},
    )
    assert_response_status_code(response, 400)
    assert "attributes.name" in response.json()["message"]
