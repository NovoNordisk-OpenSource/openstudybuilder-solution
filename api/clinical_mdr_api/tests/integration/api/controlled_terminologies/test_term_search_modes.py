"""
Tests for the search of the terms listing (GET /ct/terms) and of the listing of the terms of a codelist
(GET /ct/codelists/{codelist_uid}/terms, GET /ct/codelists/terms): search_mode contains, word, fulltext and semantic.
Requires Neo4j 2026.09+ (Cypher 25 SEARCH clause) and the embedding model to be available.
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
from common.config import settings

log = logging.getLogger(__name__)

# The semantic ranking tests need meaning-based similarity, which the mock does not give
pytestmark = pytest.mark.usefixtures("real_embeddings")

TERMS = "/ct/terms"
CODELIST_TERMS = "/ct/codelists/terms"

severity_uid: str
visit_uid: str
history_uid: str

# (sponsor preferred name, submission value, concept id, NCI preferred name, definition)
SEVERITY_TERMS = (
    (
        "Mild",
        "MILD",
        "C-MILD1",
        "Mild severity",
        "Does not interfere with daily activities",
    ),
    (
        "Moderate",
        "MODERATE",
        "C-MODER1",
        "Moderate severity",
        "Interferes somewhat with daily activities",
    ),
    (
        "Severe",
        "SEVERE",
        "C-SEVER1",
        "Severe severity",
        "Prevents any daily activities",
    ),
)
# Terms matching "mild" in another codelist: more than the search can return at once
VISIT_TERMS = (
    *((f"Mild follow-up {number}", f"MILDFU{number}") for number in range(1, 7)),
    ("Mildly Elevated", "MILDELEV"),
)
# Synonyms of the severity terms, by submission value. They come from the CDISC import, not from the API
SEVERITY_SYNONYMS = {"MILD": ["Slight", "Faint"], "SEVERE": ["Grave"]}
HISTORY_TERMS = (("Alzheimer's Disease", "ALZDIS"), ("Parkinson's Disease", "PARKDIS"))


def create_indexes():
    db.cypher_query("""
        CREATE FULLTEXT INDEX term_fulltext_index IF NOT EXISTS
        FOR (n:CTTermNameValue|CTTermAttributesValue|CTCodelistTerm)
        ON EACH [n.name, n.concept_id, n.preferred_term, n.synonyms, n.definition, n.submission_value]
        OPTIONS {indexConfig: {`fulltext.analyzer`: 'classic'}}
        """)
    db.cypher_query(f"""
        CREATE VECTOR INDEX term_name_embedding_index IF NOT EXISTS
        FOR (n:CTTermNameValue) ON (n.embedding)
        OPTIONS {{ indexConfig: {{
            `vector.dimensions`: {settings.embedding_dimensions},
            `vector.similarity_function`: 'cosine'
        }} }}
        """)
    db.cypher_query("CALL db.awaitIndexes(300)")


def set_synonyms(term_uid, synonyms):
    db.cypher_query(
        """
        MATCH (:CTTermRoot {uid: $term_uid})-[:HAS_ATTRIBUTES_ROOT]->(:CTTermAttributesRoot)
            -[:LATEST]->(value:CTTermAttributesValue)
        SET value.synonyms = $synonyms
        """,
        {"term_uid": term_uid, "synonyms": synonyms},
    )


@pytest.fixture(scope="module")
def api_client(test_data):
    yield TestClient(app)


@pytest.fixture(scope="module")
def test_data():
    inject_and_clear_db("ct-term-search-modes.api")
    inject_base_data(inject_unit_subset=False)
    create_indexes()

    codelists = {}
    for name, submission_value in (
        ("Severity Grade", "SEVGRADE"),
        ("Visit Kind", "VISITKIND"),
        ("Medical History Category", "MHCATEGORY"),
    ):
        codelists[submission_value] = TestUtils.create_ct_codelist(
            catalogue_name="SDTM CT",
            name=name,
            sponsor_preferred_name=name,
            submission_value=submission_value,
            library_name="Sponsor",
            approve=True,
            extensible=True,
        ).codelist_uid

    global severity_uid, visit_uid, history_uid
    severity_uid = codelists["SEVGRADE"]
    visit_uid = codelists["VISITKIND"]
    history_uid = codelists["MHCATEGORY"]

    for name, submission_value, concept_id, nci_name, definition in SEVERITY_TERMS:
        term = TestUtils.create_ct_term(
            codelist_uid=severity_uid,
            sponsor_preferred_name=name,
            submission_value=submission_value,
            concept_id=concept_id,
            nci_preferred_name=nci_name,
            definition=definition,
        )
        set_synonyms(term.term_uid, SEVERITY_SYNONYMS.get(submission_value, []))
    for name, submission_value in VISIT_TERMS:
        TestUtils.create_ct_term(
            codelist_uid=visit_uid,
            sponsor_preferred_name=name,
            submission_value=submission_value,
        )
    for name, submission_value in HISTORY_TERMS:
        TestUtils.create_ct_term(
            codelist_uid=history_uid,
            sponsor_preferred_name=name,
            submission_value=submission_value,
        )
    db.cypher_query("CALL db.awaitIndexes(300)")


def get(api_client, url, **params):
    response = api_client.get(url, params=params)
    assert_response_status_code(response, 200)
    return response.json()


def names(body):
    # The merged listing nests the name, the listing of a codelist is flat
    return [
        (
            item["name"]["sponsor_preferred_name"]
            if "name" in item
            else item["sponsor_preferred_name"]
        )
        for item in body["items"]
    ]


def set_preference(api_client, key, value):
    response = api_client.patch("/admin/global-preferences", json={key: value})
    assert_response_status_code(response, 200)


# ---------------------------------------------------------------------------
# The terms listing
# ---------------------------------------------------------------------------


def test_terms_contains_searches_the_name_by_default(api_client):
    body = get(api_client, TERMS, search="mild")
    assert set(names(body)) >= {"Mild", "Mildly Elevated", "Mild follow-up 1"}
    assert all("score" not in item for item in body["items"])


def test_terms_contains_searches_the_nci_name_and_synonyms_by_default(api_client):
    # "Mild severity" is the NCI preferred name of Mild only: "Severe" has another name
    assert names(get(api_client, TERMS, search="mild sev")) == ["Mild"]
    assert names(get(api_client, TERMS, search="lig")) == ["Mild"]
    assert names(get(api_client, TERMS, search="gRav")) == ["Severe"]


def test_terms_word_searches_the_synonyms_by_default(api_client):
    assert names(get(api_client, TERMS, search="faint", search_mode="word")) == ["Mild"]
    assert get(api_client, TERMS, search="fain", search_mode="word")["items"] == []


def test_terms_fulltext_searches_the_synonyms_by_default(api_client):
    # With a typo
    body = get(api_client, TERMS, search="Slihgt", search_mode="fulltext")
    assert names(body) == ["Mild"]
    assert body["items"][0]["score"] > 0


def test_terms_return_their_synonyms(api_client):
    body = get(api_client, TERMS, search="slight")
    assert body["items"][0]["attributes"]["synonyms"] == ["Slight", "Faint"]
    body = get(api_client, TERMS, search="moderate")
    moderate = next(
        i for i in body["items"] if i["name"]["sponsor_preferred_name"] == "Moderate"
    )
    assert moderate["attributes"]["synonyms"] == []


def test_terms_contains_does_not_search_the_definition_by_default(api_client):
    assert get(api_client, TERMS, search="interfere")["items"] == []


def test_terms_contains_searches_the_requested_fields(api_client):
    body = get(
        api_client,
        TERMS,
        search="somewhat",
        search_fields="attributes.definition",
    )
    assert names(body) == ["Moderate"]

    body = get(
        api_client, TERMS, search="C-SEVER1", search_fields="attributes.concept_id"
    )
    assert names(body) == ["Severe"]

    body = get(
        api_client,
        TERMS,
        search="severity",
        search_fields="name.sponsor_preferred_name,attributes.nci_preferred_name",
    )
    assert set(names(body)) == {"Mild", "Moderate", "Severe"}


def test_terms_word_matches_whole_words_only(api_client):
    body = get(api_client, TERMS, search="mild", search_mode="word")
    assert "Mild" in names(body)
    assert "Mild follow-up 1" in names(body)
    assert "Mildly Elevated" not in names(body)


def test_terms_fulltext_tolerates_typos_plurals_and_possessives(api_client):
    for text in ("Alzeimer", "Alzheimers disease", "alzheimer diseases", "Alzhei"):
        body = get(api_client, TERMS, search=text, search_mode="fulltext")
        assert "Alzheimer's Disease" in names(body), text
        assert "Parkinson's Disease" not in names(body), text


def test_terms_fulltext_searches_the_requested_fields(api_client):
    body = get(
        api_client,
        TERMS,
        search="daily activities",
        search_mode="fulltext",
        search_fields="attributes.definition",
    )
    assert set(names(body)) == {"Mild", "Moderate", "Severe"}

    body = get(api_client, TERMS, search="daily activities", search_mode="fulltext")
    assert body["items"] == []


def test_terms_fulltext_returns_the_score_best_first(api_client):
    body = get(api_client, TERMS, search="Mild", search_mode="fulltext")
    scores = [item["score"] for item in body["items"]]
    assert scores
    assert scores == sorted(scores, reverse=True)
    assert names(body)[0] == "Mild"


def test_terms_semantic_returns_the_closest_term_first(api_client):
    # Created after Alzheimer's disease: the order is not the one of the creation
    body = get(api_client, TERMS, search="Parkinson disease", search_mode="semantic")
    assert names(body)[0] == "Parkinson's Disease"
    scores = [item["score"] for item in body["items"]]
    assert all(0 <= score <= 1 for score in scores)
    assert scores == sorted(scores, reverse=True)


def test_terms_search_is_anded_with_the_filters(api_client):
    body = get(
        api_client,
        TERMS,
        search="mild",
        operator="or",
        filters=json.dumps({"attributes.concept_id": {"v": ["C-SEVER1"]}}),
    )
    assert body["items"] == []


def test_terms_search_with_pagination_and_total_count(api_client):
    body = get(
        api_client,
        TERMS,
        search="mild",
        search_mode="fulltext",
        page_size=2,
        page_number=2,
        total_count=True,
    )
    assert len(body["items"]) == 2
    assert body["total"] >= 7


def test_terms_search_in_a_codelist(api_client):
    body = get(api_client, TERMS, search="mild", codelist_uid=severity_uid)
    assert names(body) == ["Mild"]


@pytest.mark.parametrize("search_mode", ["contains", "word", "fulltext", "semantic"])
def test_terms_a_field_that_cannot_be_searched_is_refused(api_client, search_mode):
    response = api_client.get(
        TERMS,
        params={
            "search": "mild",
            "search_mode": search_mode,
            "search_fields": "name.status",
        },
    )
    assert_response_status_code(response, 400)
    assert "name.status" in response.json()["message"]


def test_terms_semantic_only_searches_the_name(api_client):
    response = api_client.get(
        TERMS,
        params={
            "search": "mild",
            "search_mode": "semantic",
            "search_fields": "attributes.definition",
        },
    )
    assert_response_status_code(response, 400)


def test_terms_the_real_embedding_model_is_used(api_client):
    assert settings.embedding_mock is False


def test_terms_embedding_is_saved_on_creation(api_client):
    rows, _ = db.cypher_query(
        "MATCH (v:CTTermNameValue {name: 'Mild'}) RETURN size(v.embedding)"
    )
    assert rows[0][0] == settings.embedding_dimensions


def test_terms_fulltext_respects_the_max_results_preference(api_client):
    set_preference(api_client, "fulltext_search_max_results", 1)
    try:
        body = get(api_client, TERMS, search="mild", search_mode="fulltext")
        assert len(body["items"]) <= 1
    finally:
        set_preference(api_client, "fulltext_search_max_results", 200)


def test_terms_without_search_have_no_score(api_client):
    body = get(api_client, TERMS, total_count=True)
    assert body["total"] >= 12
    assert all("score" not in item for item in body["items"])


# ---------------------------------------------------------------------------
# The terms of a codelist
# ---------------------------------------------------------------------------


def codelist_terms(api_client, **params):
    return get(api_client, f"/ct/codelists/{severity_uid}/terms", **params)


def test_codelist_terms_search_is_limited_to_the_codelist(api_client):
    body = codelist_terms(api_client, search="mild")
    assert names(body) == ["Mild"]


def test_codelist_terms_contains_searches_the_name_by_default(api_client):
    visit_terms = f"/ct/codelists/{visit_uid}/terms"
    # "Mild follow-up 2" has the submission value MILDFU2
    assert get(api_client, visit_terms, search="FU2")["items"] == []
    body = get(api_client, visit_terms, search="FU2", search_fields="submission_value")
    assert names(body) == ["Mild follow-up 2"]


def test_codelist_terms_fields_can_be_combined(api_client):
    body = codelist_terms(
        api_client, search="severe", search_fields="sponsor_preferred_name,definition"
    )
    assert names(body) == ["Severe"]
    body = codelist_terms(
        api_client,
        search="activities",
        search_fields="sponsor_preferred_name,definition",
    )
    assert set(names(body)) == {"Mild", "Moderate", "Severe"}


def test_codelist_terms_word_mode(api_client):
    body = get(
        api_client,
        f"/ct/codelists/{visit_uid}/terms",
        search="mild",
        search_mode="word",
    )
    assert "Mildly Elevated" not in names(body)
    assert "Mild follow-up 1" in names(body)


def test_codelist_terms_fulltext_is_limited_to_the_codelist(api_client):
    body = codelist_terms(api_client, search="mild", search_mode="fulltext")
    assert names(body) == ["Mild"]
    assert body["items"][0]["score"] > 0


def test_codelist_terms_fulltext_max_results_counts_the_terms_of_the_codelist(
    api_client,
):
    # The best match of all the terms is not in this codelist: only the terms of the codelist count in the limit
    set_preference(api_client, "fulltext_search_max_results", 1)
    try:
        body = get(
            api_client,
            f"/ct/codelists/{visit_uid}/terms",
            search="follow-up",
            search_mode="fulltext",
        )
        assert len(body["items"]) == 1
        assert "follow-up" in names(body)[0].lower()
        severity = codelist_terms(
            api_client,
            search="severity",
            search_fields="definition,sponsor_preferred_name",
            search_mode="fulltext",
        )
        assert severity["items"] == []
    finally:
        set_preference(api_client, "fulltext_search_max_results", 200)


def test_codelist_terms_submission_value_is_the_one_of_the_codelist(api_client):
    # MILDFU2 is the submission value of a term of another codelist
    body = codelist_terms(
        api_client,
        search="MILDFU2",
        search_mode="fulltext",
        search_fields="submission_value",
    )
    assert body["items"] == []

    body = get(
        api_client,
        f"/ct/codelists/{visit_uid}/terms",
        search="MILDFU2",
        search_mode="fulltext",
        search_fields="submission_value",
    )
    # The other submission values of the codelist are close (typos are tolerated): the exact one is the best
    assert names(body)[0] == "Mild follow-up 2"
    assert set(names(body)) <= {name for name, _ in VISIT_TERMS}


def test_codelist_terms_fulltext_tolerates_typos_in_the_submission_value(api_client):
    body = codelist_terms(
        api_client,
        search="MODERAT",
        search_mode="fulltext",
        search_fields="submission_value",
    )
    assert names(body) == ["Moderate"]


def test_codelist_terms_semantic_ranks_the_terms_of_the_codelist(api_client):
    body = get(
        api_client,
        f"/ct/codelists/{history_uid}/terms",
        search="Parkinson disease",
        search_mode="semantic",
    )
    # Created after Alzheimer's disease: the order is not the one of the creation
    assert names(body) == ["Parkinson's Disease", "Alzheimer's Disease"]
    scores = [item["score"] for item in body["items"]]
    assert all(0 <= score <= 1 for score in scores)
    assert scores == sorted(scores, reverse=True)


def test_codelist_terms_semantic_returns_the_best_terms_of_the_codelist_only(
    api_client,
):
    # Few terms of the codelist are among the nearest of all the terms: the codelist must be searched itself
    set_preference(api_client, "semantic_search_max_results", 2)
    try:
        body = codelist_terms(
            api_client, search="Parkinson disease", search_mode="semantic"
        )
    finally:
        set_preference(api_client, "semantic_search_max_results", 50)
    assert len(body["items"]) == 2
    assert set(names(body)) <= {"Mild", "Moderate", "Severe"}


def test_codelist_terms_by_submission_value_and_by_name(api_client):
    for scope in (
        {"codelist_submission_value": "SEVGRADE"},
        {"codelist_name": "Severity Grade"},
        {"codelist_uid": severity_uid},
    ):
        for search_mode in ("contains", "fulltext", "semantic"):
            body = get(
                api_client,
                CODELIST_TERMS,
                search="mild",
                search_mode=search_mode,
                **scope,
            )
            assert "Mild" in names(body), (scope, search_mode)
            assert all(
                name in {"Mild", "Moderate", "Severe"} for name in names(body)
            ), (scope, search_mode)


def test_codelist_terms_search_with_filters_sort_and_pagination(api_client):
    body = codelist_terms(
        api_client,
        search="severity",
        search_fields="nci_preferred_name",
        sort_by=json.dumps({"sponsor_preferred_name": False}),
        page_size=2,
        page_number=1,
        total_count=True,
    )
    assert names(body) == ["Severe", "Moderate"]
    assert body["total"] == 3

    body = codelist_terms(
        api_client,
        search="severity",
        search_fields="nci_preferred_name",
        filters=json.dumps({"submission_value": {"v": ["MILD"]}}),
    )
    assert names(body) == ["Mild"]


def test_codelist_terms_a_field_that_cannot_be_searched_is_refused(api_client):
    response = api_client.get(
        f"/ct/codelists/{severity_uid}/terms",
        params={"search": "mild", "search_fields": "name_status"},
    )
    assert_response_status_code(response, 400)
    assert "name_status" in response.json()["message"]


def test_codelist_terms_without_search_have_no_score(api_client):
    body = codelist_terms(api_client, total_count=True)
    assert body["total"] == 3
    assert all("score" not in item for item in body["items"])


def test_synonyms_are_kept_when_the_attributes_are_edited(api_client):
    codelist_uid = TestUtils.create_ct_codelist(
        catalogue_name="SDTM CT",
        name="Synonyms Edit",
        sponsor_preferred_name="Synonyms Edit",
        submission_value="SYNEDIT",
        library_name="Sponsor",
        approve=True,
        extensible=True,
    ).codelist_uid
    term = TestUtils.create_ct_term(
        codelist_uid=codelist_uid,
        sponsor_preferred_name="Zygomatic",
        submission_value="ZYGO",
        approve=False,
    )
    set_synonyms(term.term_uid, ["Cheekbone"])

    response = api_client.patch(
        f"/ct/terms/{term.term_uid}/attributes",
        json={"definition": "Edited definition", "change_description": "Edit"},
    )
    assert_response_status_code(response, 200)
    assert response.json()["synonyms"] == ["Cheekbone"]

    body = get(api_client, TERMS, search="cheekbone")
    assert names(body) == ["Zygomatic"]
    assert body["items"][0]["attributes"]["definition"] == "Edited definition"
    assert body["items"][0]["attributes"]["synonyms"] == ["Cheekbone"]
