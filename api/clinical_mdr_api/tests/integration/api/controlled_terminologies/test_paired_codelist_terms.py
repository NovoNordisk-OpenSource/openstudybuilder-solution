"""
Tests for paired codelist terms endpoint, and its search (search_mode contains, word, fulltext and semantic).
The ranked search modes require Neo4j 2026.09+ (Cypher 25 SEARCH clause) and the embedding model to be available.
"""

import json
import logging

import pytest
from fastapi.testclient import TestClient
from neomodel import db

from clinical_mdr_api.main import app
from clinical_mdr_api.models.controlled_terminologies.ct_codelist import CTCodelist
from clinical_mdr_api.models.controlled_terminologies.ct_term import CTTerm
from clinical_mdr_api.services.controlled_terminologies.ct_codelist import (
    CTCodelistService,
)
from clinical_mdr_api.tests.integration.utils.api import (
    inject_and_clear_db,
    inject_base_data,
)
from clinical_mdr_api.tests.integration.utils.utils import TestUtils
from clinical_mdr_api.tests.utils.checks import assert_response_status_code
from common.config import settings

log = logging.getLogger(__name__)

# Global variables shared between fixtures and tests
names_codelist: CTCodelist
codes_codelist: CTCodelist
unpaired_codelist: CTCodelist
term_a: CTTerm
term_b: CTTerm
term_c: CTTerm
severity_names_uid: str
severity_codes_uid: str

CATALOGUE = "SDTM CT"
OTHER_CATALOGUE = "CDASH CT"
URL = "/ct/paired-codelists"

# Terms of the severity pair of codelists, searched by the tests of the search:
# (sponsor preferred name, submission value in the names codelist, in the codes codelist,
#  concept id, NCI preferred name, definition). A term can be in one codelist of the pair only.
SEVERITY_TERMS = (
    (
        "Mild",
        "MILD",
        "GRADE1",
        "C-MILD1",
        "Mild severity",
        "Does not interfere with daily activities",
    ),
    (
        "Moderate",
        "MODERATE",
        "GRADE2",
        "C-MODER1",
        "Moderate severity",
        "Interferes somewhat with daily activities",
    ),
    (
        "Severe",
        "SEVERE",
        "GRADE3",
        "C-SEVER1",
        "Severe severity",
        "Prevents any daily activities",
    ),
    ("Mildly Elevated", "MILDELEV", None, "C-MELEV1", "Elevated", "Slightly raised"),
    ("Ungraded", None, "GRADENG", "C-UNGRD1", "Ungraded", "Grade not assessed"),
)
SEVERITY_NAMES = {name for name, *_ in SEVERITY_TERMS}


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


def create_severity_codelists():
    """
    A pair of codelists whose terms have a submission value in each codelist, but one term only
    in the names codelist and one only in the codes codelist.
    An unpaired codelist of another catalogue holds a term matching the searches, and one of
    the terms of the pair with another submission value.
    """
    global severity_codes_uid, severity_names_uid
    severity_codes_uid = TestUtils.create_ct_codelist(
        catalogue_name=CATALOGUE,
        name="Severity Codes",
        sponsor_preferred_name="Severity Codes",
        submission_value="SEVCODES",
        library_name="Sponsor",
        approve=True,
        extensible=True,
    ).codelist_uid
    severity_names_uid = TestUtils.create_ct_codelist(
        catalogue_name=CATALOGUE,
        name="Severity Names",
        sponsor_preferred_name="Severity Names",
        submission_value="SEVNAMES",
        library_name="Sponsor",
        approve=True,
        extensible=True,
        paired_codes_codelist_uid=severity_codes_uid,
    ).codelist_uid
    # In another catalogue, where a term can have another submission value
    TestUtils.create_ct_catalogue(library="Sponsor", catalogue_name=OTHER_CATALOGUE)
    other_uid = TestUtils.create_ct_codelist(
        catalogue_name=OTHER_CATALOGUE,
        name="Visit Kind",
        sponsor_preferred_name="Visit Kind",
        submission_value="VISITKIND",
        library_name="Sponsor",
        approve=True,
        extensible=True,
    ).codelist_uid

    codelist_service = CTCodelistService()
    for order, term in enumerate(SEVERITY_TERMS, start=1):
        name, names_sv, codes_sv, concept_id, nci_name, definition = term
        created = TestUtils.create_ct_term(
            codelist_uid=severity_names_uid if names_sv else severity_codes_uid,
            sponsor_preferred_name=name,
            submission_value=names_sv or codes_sv,
            concept_id=concept_id,
            nci_preferred_name=nci_name,
            definition=definition,
            order=order,
            library_name="Sponsor",
            approve=True,
        )
        if names_sv and codes_sv:
            codelist_service.add_term(
                codelist_uid=severity_codes_uid,
                term_uid=created.term_uid,
                order=order,
                submission_value=codes_sv,
            )
        if name == "Moderate":
            codelist_service.add_term(
                codelist_uid=other_uid,
                term_uid=created.term_uid,
                order=2,
                submission_value="VISITMOD",
            )
    TestUtils.create_ct_term(
        catalogue_name=OTHER_CATALOGUE,
        codelist_uid=other_uid,
        sponsor_preferred_name="Mild follow-up",
        submission_value="MILDFU",
        order=1,
        library_name="Sponsor",
        approve=True,
    )


@pytest.fixture(scope="module")
def api_client(test_data):
    """Create FastAPI test client
    using the database name set in the `test_data` fixture"""
    yield TestClient(app)


@pytest.fixture(scope="module")
def test_data():
    """Initialize test data:
    - A names codelist paired with a codes codelist
    - 3 terms in the names codelist
    - Same 3 terms added to the codes codelist with different submission values
    - An unpaired codelist for the 400 error test
    """
    db_name = "ct-paired-codelist-terms.api"
    inject_and_clear_db(db_name)
    inject_base_data(inject_unit_subset=False)

    # Create the two codelists that will be paired
    global codes_codelist
    codes_codelist = TestUtils.create_ct_codelist(
        catalogue_name=CATALOGUE,
        name="Codes CL",
        sponsor_preferred_name="Codes CL",
        submission_value="CODES_CL",
        library_name="Sponsor",
        approve=True,
        extensible=True,
    )
    global names_codelist
    names_codelist = TestUtils.create_ct_codelist(
        catalogue_name=CATALOGUE,
        name="Names CL",
        sponsor_preferred_name="Names CL",
        submission_value="NAMES_CL",
        library_name="Sponsor",
        approve=True,
        extensible=True,
        paired_codes_codelist_uid=codes_codelist.codelist_uid,
    )

    # Create terms in the names codelist
    global term_a
    term_a = TestUtils.create_ct_term(
        codelist_uid=names_codelist.codelist_uid,
        sponsor_preferred_name="Term A",
        submission_value="NAME_A",
        order=1,
        library_name="Sponsor",
        approve=True,
    )
    global term_b
    term_b = TestUtils.create_ct_term(
        codelist_uid=names_codelist.codelist_uid,
        sponsor_preferred_name="Term B",
        submission_value="NAME_B",
        order=2,
        library_name="Sponsor",
        approve=True,
    )
    global term_c
    term_c = TestUtils.create_ct_term(
        codelist_uid=names_codelist.codelist_uid,
        sponsor_preferred_name="Term C",
        submission_value="NAME_C",
        order=3,
        library_name="Sponsor",
        approve=True,
    )

    # Add the same terms to the codes codelist with different submission values
    codelist_service = CTCodelistService()
    codelist_service.add_term(
        codelist_uid=codes_codelist.codelist_uid,
        term_uid=term_a.term_uid,
        order=1,
        submission_value="CODE_A",
    )
    codelist_service.add_term(
        codelist_uid=codes_codelist.codelist_uid,
        term_uid=term_b.term_uid,
        order=2,
        submission_value="CODE_B",
    )
    codelist_service.add_term(
        codelist_uid=codes_codelist.codelist_uid,
        term_uid=term_c.term_uid,
        order=3,
        submission_value="CODE_C",
    )

    # Create an unpaired codelist for the 400 error test
    global unpaired_codelist
    unpaired_codelist = TestUtils.create_ct_codelist(
        catalogue_name=CATALOGUE,
        sponsor_preferred_name="Unpaired CL",
        submission_value="UNPAIRED_CL",
        library_name="Sponsor",
        approve=True,
    )

    create_indexes()
    create_severity_codelists()
    db.cypher_query("CALL db.awaitIndexes(300)")

    yield


def test_get_paired_terms_from_names_codelist(api_client):
    """Requesting paired terms using the names codelist UID should return
    all terms with both name and code submission values."""
    response = api_client.get(f"{URL}/{names_codelist.codelist_uid}/terms")
    assert_response_status_code(response, 200)

    res = response.json()
    terms = res["items"]
    assert len(terms) == 3

    # Default sort is by order ascending
    assert terms[0]["term_uid"] == term_a.term_uid
    assert terms[1]["term_uid"] == term_b.term_uid
    assert terms[2]["term_uid"] == term_c.term_uid

    assert terms[0]["name_submission_value"] == "NAME_A"
    assert terms[0]["code_submission_value"] == "CODE_A"
    assert terms[1]["name_submission_value"] == "NAME_B"
    assert terms[1]["code_submission_value"] == "CODE_B"
    assert terms[2]["name_submission_value"] == "NAME_C"
    assert terms[2]["code_submission_value"] == "CODE_C"

    assert terms[0]["sponsor_preferred_name"] == "Term A"
    assert terms[1]["sponsor_preferred_name"] == "Term B"
    assert terms[2]["sponsor_preferred_name"] == "Term C"


def test_get_paired_terms_from_codes_codelist(api_client):
    """Requesting paired terms using the codes codelist UID should return
    the same results as requesting from the names codelist."""
    response = api_client.get(f"{URL}/{codes_codelist.codelist_uid}/terms")
    assert_response_status_code(response, 200)

    terms = response.json()["items"]
    assert len(terms) == 3

    assert terms[0]["name_submission_value"] == "NAME_A"
    assert terms[0]["code_submission_value"] == "CODE_A"
    assert terms[1]["name_submission_value"] == "NAME_B"
    assert terms[1]["code_submission_value"] == "CODE_B"
    assert terms[2]["name_submission_value"] == "NAME_C"
    assert terms[2]["code_submission_value"] == "CODE_C"


def test_get_paired_terms_returns_400_for_unpaired_codelist(api_client):
    """Requesting paired terms for a codelist without a paired codelist
    should return a 400 error."""
    response = api_client.get(f"{URL}/{unpaired_codelist.codelist_uid}/terms")
    assert_response_status_code(response, 400)


def test_get_paired_terms_pagination(api_client):
    """Pagination should work correctly on the paired terms endpoint."""
    response = api_client.get(
        f"{URL}/{names_codelist.codelist_uid}/terms",
        params={"page_size": 2, "page_number": 1},
    )
    assert_response_status_code(response, 200)

    res = response.json()
    assert len(res["items"]) == 2
    assert res["items"][0]["term_uid"] == term_a.term_uid
    assert res["items"][1]["term_uid"] == term_b.term_uid

    response = api_client.get(
        f"{URL}/{names_codelist.codelist_uid}/terms",
        params={"page_size": 2, "page_number": 2},
    )
    assert_response_status_code(response, 200)

    res = response.json()
    assert len(res["items"]) == 1
    assert res["items"][0]["term_uid"] == term_c.term_uid


def test_get_paired_terms_total_count(api_client):
    """The total_count parameter should return the total number of items."""
    response = api_client.get(
        f"{URL}/{names_codelist.codelist_uid}/terms",
        params={"page_size": 2, "page_number": 1, "total_count": True},
    )
    assert_response_status_code(response, 200)

    res = response.json()
    assert len(res["items"]) == 2
    assert res["total"] == 3


@pytest.mark.parametrize(
    "wildcard, expected_term",
    [
        ("Term B", "term_b"),
        ("CODE_C", "term_c"),
        ("NAME_A", "term_a"),
    ],
)
def test_the_wildcard_filter_searches_the_returned_fields(
    api_client, wildcard, expected_term
):
    response = api_client.get(
        f"{URL}/{names_codelist.codelist_uid}/terms",
        params={"filters": json.dumps({"*": {"v": [wildcard]}}), "total_count": True},
    )
    assert_response_status_code(response, 200)

    res = response.json()
    expected_uid = {
        "term_a": term_a,
        "term_b": term_b,
        "term_c": term_c,
    }[expected_term].term_uid
    assert [item["term_uid"] for item in res["items"]] == [expected_uid]
    assert res["total"] == 1


def test_get_paired_terms_sort_by_name(api_client):
    """Sorting by sponsor_preferred_name descending should reverse the order."""
    response = api_client.get(
        f"{URL}/{names_codelist.codelist_uid}/terms",
        params={"sort_by": '{"sponsor_preferred_name": false}'},
    )
    assert_response_status_code(response, 200)

    terms = response.json()["items"]
    assert terms[0]["sponsor_preferred_name"] == "Term C"
    assert terms[1]["sponsor_preferred_name"] == "Term B"
    assert terms[2]["sponsor_preferred_name"] == "Term A"


# ---------------------------------------------------------------------------
# The search
# ---------------------------------------------------------------------------


def search_terms(api_client, codelist_uid=None, **params):
    response = api_client.get(
        f"{URL}/{codelist_uid or severity_names_uid}/terms", params=params
    )
    assert_response_status_code(response, 200)
    return response.json()


def names(body):
    return [item["sponsor_preferred_name"] for item in body["items"]]


def set_preference(api_client, key, value):
    response = api_client.patch("/admin/global-preferences", json={key: value})
    assert_response_status_code(response, 200)


def test_without_search_the_terms_of_both_codelists_are_returned_in_order(
    api_client,
):
    body = search_terms(api_client, total_count=True)
    assert names(body) == [name for name, *_ in SEVERITY_TERMS]
    assert body["total"] == len(SEVERITY_TERMS)
    by_name = {item["sponsor_preferred_name"]: item for item in body["items"]}
    assert by_name["Mildly Elevated"]["code_submission_value"] is None
    assert by_name["Ungraded"]["name_submission_value"] is None
    assert by_name["Ungraded"]["code_submission_value"] == "GRADENG"
    assert all(item["score"] is None for item in body["items"])


def test_contains_searches_the_sponsor_preferred_name_by_default(api_client):
    body = search_terms(api_client, search="ILD")
    # Ordered as without search, the term of the other codelist is not a term of the pair
    assert names(body) == ["Mild", "Mildly Elevated"]
    assert all(item["score"] is None for item in body["items"])
    assert search_terms(api_client, search="severity")["items"] == []


@pytest.mark.parametrize("search_mode", ["contains", "fulltext"])
def test_the_search_is_the_same_from_either_codelist(api_client, search_mode):
    from_names = search_terms(api_client, search="mild", search_mode=search_mode)
    from_codes = search_terms(
        api_client,
        codelist_uid=severity_codes_uid,
        search="mild",
        search_mode=search_mode,
    )
    assert names(from_names) == names(from_codes)
    assert set(names(from_names)) == {"Mild", "Mildly Elevated"}


def test_word_matches_whole_words_only(api_client):
    assert names(search_terms(api_client, search="mild", search_mode="word")) == [
        "Mild"
    ]
    body = search_terms(
        api_client,
        search="daily",
        search_mode="word",
        search_fields="definition",
    )
    assert names(body) == ["Mild", "Moderate", "Severe"]


def test_contains_searches_the_submission_value_of_each_codelist(api_client):
    # Opt-in fields: not searched by default
    assert search_terms(api_client, search="GRADE1")["items"] == []

    body = search_terms(
        api_client, search="grade", search_fields="code_submission_value"
    )
    assert names(body) == ["Mild", "Moderate", "Severe", "Ungraded"]
    body = search_terms(
        api_client, search="MILD", search_fields="name_submission_value"
    )
    assert names(body) == ["Mild", "Mildly Elevated"]
    body = search_terms(
        api_client,
        search="GRADE3",
        search_fields="name_submission_value,code_submission_value",
    )
    assert names(body) == ["Severe"]


def test_contains_searches_the_requested_fields(api_client):
    body = search_terms(api_client, search="c-moder", search_fields="concept_id")
    assert names(body) == ["Moderate"]
    body = search_terms(
        api_client, search="severity", search_fields="nci_preferred_name"
    )
    assert names(body) == ["Mild", "Moderate", "Severe"]
    body = search_terms(
        api_client,
        search="raised",
        search_fields="sponsor_preferred_name,definition",
    )
    assert names(body) == ["Mildly Elevated"]


def test_the_submission_value_in_another_codelist_is_not_searched(api_client):
    # VISITMOD is the submission value of Moderate in a codelist that is not of the pair
    for search_mode in ("contains", "word", "fulltext"):
        body = search_terms(
            api_client,
            search="VISITMOD",
            search_mode=search_mode,
            search_fields="name_submission_value,code_submission_value",
        )
        assert body["items"] == [], search_mode


def test_fulltext_ranks_the_terms_best_first(api_client):
    body = search_terms(api_client, search="mild", search_mode="fulltext")
    assert names(body) == ["Mild", "Mildly Elevated"]
    scores = [item["score"] for item in body["items"]]
    assert all(score > 0 for score in scores)
    assert scores == sorted(scores, reverse=True)


def test_fulltext_tolerates_typos(api_client):
    body = search_terms(api_client, search="Moderat", search_mode="fulltext")
    assert names(body)[0] == "Moderate"
    assert set(names(body)) <= SEVERITY_NAMES


def test_fulltext_searches_the_submission_value_of_each_codelist(api_client):
    body = search_terms(
        api_client,
        search="GRADENG",
        search_mode="fulltext",
        search_fields="code_submission_value",
    )
    # A term of the codes codelist only. The other codes are close (typos are tolerated): the exact one is the best
    assert names(body)[0] == "Ungraded"
    assert set(names(body)) <= SEVERITY_NAMES

    body = search_terms(
        api_client,
        search="GRADENG",
        search_mode="fulltext",
        search_fields="name_submission_value",
    )
    assert body["items"] == []

    body = search_terms(
        api_client,
        search="MILDELEV",
        search_mode="fulltext",
        search_fields="name_submission_value",
    )
    # A term of the names codelist only
    assert names(body)[0] == "Mildly Elevated"


def test_fulltext_explicit_sorting_overrides_the_score_order(api_client):
    body = search_terms(
        api_client,
        search="mild",
        search_mode="fulltext",
        sort_by=json.dumps({"sponsor_preferred_name": False}),
    )
    assert names(body) == ["Mildly Elevated", "Mild"]
    assert all(item["score"] > 0 for item in body["items"])


def test_fulltext_with_pagination_and_total_count(api_client):
    params = {
        "search": "daily activities",
        "search_mode": "fulltext",
        "search_fields": "definition",
        "page_size": 2,
        "total_count": True,
    }
    first = search_terms(api_client, page_number=1, **params)
    second = search_terms(api_client, page_number=2, **params)
    assert first["total"] == 3
    assert len(first["items"]) == 2
    assert len(second["items"]) == 1
    assert set(names(first) + names(second)) == {"Mild", "Moderate", "Severe"}
    scores = [item["score"] for item in first["items"] + second["items"]]
    assert scores == sorted(scores, reverse=True)


def test_semantic_ranks_the_terms_of_both_codelists(api_client):
    body = search_terms(api_client, search="Severe", search_mode="semantic")
    assert names(body)[0] == "Severe"
    # All the terms of the pair are compared, including those of one codelist only
    assert set(names(body)) == SEVERITY_NAMES
    scores = [item["score"] for item in body["items"]]
    assert all(0 <= score <= 1.0001 for score in scores)
    assert scores == sorted(scores, reverse=True)


def test_semantic_keeps_the_best_terms_of_the_pair_only(api_client):
    set_preference(api_client, "semantic_search_max_results", 2)
    try:
        body = search_terms(api_client, search="Severe", search_mode="semantic")
    finally:
        set_preference(api_client, "semantic_search_max_results", 50)
    assert len(body["items"]) == 2
    assert names(body)[0] == "Severe"


def test_search_is_anded_with_the_filters(api_client):
    body = search_terms(
        api_client,
        search="mild",
        operator="or",
        filters=json.dumps({"name_submission_value": {"v": ["MILD"]}}),
    )
    assert names(body) == ["Mild"]
    body = search_terms(
        api_client,
        search="mild",
        search_mode="fulltext",
        filters=json.dumps({"name_submission_value": {"v": ["MILDELEV"]}}),
    )
    assert names(body) == ["Mildly Elevated"]


@pytest.mark.parametrize("search_mode", ["contains", "word", "fulltext", "semantic"])
def test_a_field_that_cannot_be_searched_is_refused(api_client, search_mode):
    response = api_client.get(
        f"{URL}/{severity_names_uid}/terms",
        params={
            "search": "mild",
            "search_mode": search_mode,
            "search_fields": "name_status",
        },
    )
    assert_response_status_code(response, 400)
    assert "name_status" in response.json()["message"]


def test_semantic_only_searches_the_name(api_client):
    response = api_client.get(
        f"{URL}/{severity_names_uid}/terms",
        params={
            "search": "MILD",
            "search_mode": "semantic",
            "search_fields": "name_submission_value",
        },
    )
    assert_response_status_code(response, 400)
    assert "name_submission_value" in response.json()["message"]


def test_the_search_of_an_unpaired_codelist_is_refused(api_client):
    response = api_client.get(
        f"{URL}/{unpaired_codelist.codelist_uid}/terms",
        params={"search": "mild", "search_mode": "fulltext"},
    )
    assert_response_status_code(response, 400)


def test_table_schema(api_client):
    response = api_client.get(f"{URL}/terms/table-schema")
    assert_response_status_code(response, 200)

    body = response.json()
    assert body["search"]["default_fields"] == ["sponsor_preferred_name"]
    assert body["search"]["opt_in_fields"] == [
        "concept_id",
        "nci_preferred_name",
        "definition",
        "code_submission_value",
        "name_submission_value",
    ]
    assert body["search"]["score_field"] == "score"
    modes = {mode["mode"]: mode for mode in body["search"]["modes"]}
    assert set(modes) == {"contains", "word", "fulltext", "semantic"}
    assert modes["semantic"] == {
        "mode": "semantic",
        "enabled": settings.embedding_enabled,
        "ranked": True,
        "fields": ["sponsor_preferred_name"],
    }
    assert set(modes["fulltext"]["fields"]) == {
        "sponsor_preferred_name",
        "concept_id",
        "nci_preferred_name",
        "definition",
        "code_submission_value",
        "name_submission_value",
    }
    assert modes["contains"]["ranked"] is False
    fields = {field["key"]: field for field in body["fields"]}
    assert fields["name_submission_value"]["semantic"] is False
    assert fields["order"]["filter"] == "facet"
