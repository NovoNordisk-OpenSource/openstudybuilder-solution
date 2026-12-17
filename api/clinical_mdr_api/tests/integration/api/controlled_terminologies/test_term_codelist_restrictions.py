"""
Tests for the restriction of the codelists of the terms listing (GET /ct/terms), as done when picking
a codelist by searching its terms in the activity instance creation forms:
- `only_response_codelists`: the codelists valid for items, linked from an activity item class
  by HAS_VALID_CODELIST_FOR_ITEMS
- `only_ordinal_codelists`: the ordinal codelists
The `codelists` of each term are restricted to the matching ones, and the terms in none of them
are not returned nor counted. It is combined with the search, the filters, the sorting,
the pagination and the scopes of the listing.
Requires Neo4j 2026.09+ (Cypher 25 SEARCH clause) and the embedding model for the ranked searches.
"""

import json
import logging
from datetime import UTC, date, datetime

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

URL = "/ct/terms"
SEARCH = "Quokka"

# submission value -> (name, is ordinal, valid for items)
CODELISTS = {
    "RESPORD": ("Quokka Response Ordinal", True, True),
    "RESPNOM": ("Quokka Response Nominal", False, True),
    "PLAINORD": ("Quokka Plain Ordinal", True, False),
    "PLAIN": ("Quokka Plain", False, False),
}
# term name -> (submission value of the term, submission values of its codelists).
# A term has the same submission value in all the codelists of a catalogue
TERMS = {
    "Quokka All": ("QALL", ("RESPORD", "RESPNOM", "PLAINORD", "PLAIN")),
    "Quokka Ordinal": ("QORD", ("PLAINORD", "PLAIN")),
    "Quokka Response": ("QRESP", ("RESPNOM", "PLAIN")),
    "Quokka None": ("QNONE", ("PLAIN",)),
}
RESTRICTED_TERMS = {
    "only_response_codelists": {
        "Quokka All": {"RESPORD", "RESPNOM"},
        "Quokka Response": {"RESPNOM"},
    },
    "only_ordinal_codelists": {
        "Quokka All": {"RESPORD", "PLAINORD"},
        "Quokka Ordinal": {"PLAINORD"},
    },
    "both": {"Quokka All": {"RESPORD"}},
}
FLAGS = {
    "only_response_codelists": {"only_response_codelists": True},
    "only_ordinal_codelists": {"only_ordinal_codelists": True},
    "both": {"only_response_codelists": True, "only_ordinal_codelists": True},
}

codelist_uids: dict[str, str]
cdisc_package_name: str
sponsor_package_name: str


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


@pytest.fixture(scope="module")
def api_client(test_data):
    yield TestClient(app)


@pytest.fixture(scope="module")
def test_data():
    inject_and_clear_db("ct-term-codelist-restrictions.api")
    inject_base_data(inject_unit_subset=False)
    create_indexes()
    client = TestClient(app)

    global codelist_uids, cdisc_package_name, sponsor_package_name

    # CDISC codelists of a package, one of them valid for items
    cdisc_package_name = "SDTM CT 2020-03-27"
    TestUtils.create_ct_package(
        catalogue="SDTM CT",
        name=cdisc_package_name,
        approve_elements=False,
        effective_date=datetime(2020, 3, 27, tzinfo=UTC),
    )
    cdisc_response_codelist_uid = db.cypher_query(
        """
        MATCH (:CTPackage {name: $package})-[:CONTAINS_CODELIST]->(:CTPackageCodelist)
            -[:CONTAINS_ATTRIBUTES]->(:CTCodelistAttributesValue)
            <-[:HAS_VERSION]-(:CTCodelistAttributesRoot)<-[:HAS_ATTRIBUTES_ROOT]-(root:CTCodelistRoot)
        RETURN root.uid ORDER BY root.uid LIMIT 1
        """,
        {"package": cdisc_package_name},
    )[0][0][0]

    codelist_uids = {}
    for submission_value, (name, is_ordinal, _) in CODELISTS.items():
        codelist_uids[submission_value] = TestUtils.create_ct_codelist(
            catalogue_name="SDTM CT",
            name=name,
            sponsor_preferred_name=name,
            submission_value=submission_value,
            library_name="Sponsor",
            approve=True,
            extensible=True,
            is_ordinal=is_ordinal,
        ).codelist_uid

    for name, (submission_value, (first_codelist, *others)) in TERMS.items():
        term = TestUtils.create_ct_term(
            codelist_uid=codelist_uids[first_codelist],
            sponsor_preferred_name=name,
            submission_value=submission_value,
        )
        for codelist in others:
            response = client.post(
                f"/ct/codelists/{codelist_uids[codelist]}/terms",
                json={"term_uid": term.term_uid, "submission_value": submission_value},
            )
            assert_response_status_code(response, 201)

    # The codelists of the role and data type of the activity item class are not valid for items
    data_type_codelist = TestUtils.create_ct_codelist(
        name="DATATYPE", submission_value="DATATYPE", extensible=True, approve=True
    )
    data_type_term = TestUtils.create_ct_term(
        sponsor_preferred_name="Data type", codelist_uid=data_type_codelist.codelist_uid
    )
    role_codelist = TestUtils.create_ct_codelist(
        name="ROLE", submission_value="ROLE", extensible=True, approve=True
    )
    role_term = TestUtils.create_ct_term(
        sponsor_preferred_name="Role", codelist_uid=role_codelist.codelist_uid
    )
    activity_instance_class = TestUtils.create_activity_instance_class(
        name="Activity Instance Class with response codelists"
    )
    TestUtils.create_activity_item_class(
        name="Activity item class with response codelists",
        order=1,
        role_uid=role_term.term_uid,
        data_type_uid=data_type_term.term_uid,
        activity_instance_classes=[
            {
                "uid": activity_instance_class.uid,
                "mandatory": True,
                "is_adam_param_specific_enabled": False,
                "is_additional_optional": False,
                "is_default_linked": False,
            }
        ],
        valid_codelist_uids=[
            codelist_uids[submission_value]
            for submission_value, (_, _, valid) in CODELISTS.items()
            if valid
        ]
        + [cdisc_response_codelist_uid],
    )

    sponsor_package_name = TestUtils.create_sponsor_ct_package(
        extends_package=cdisc_package_name, effective_date=date.today()
    ).name
    db.cypher_query("CALL db.awaitIndexes(300)")


def get(api_client, **params):
    response = api_client.get(URL, params=params)
    assert_response_status_code(response, 200)
    return response.json()


def codelists_by_term_name(body):
    """term name -> submission values of its codelists"""
    return {
        item["name"]["sponsor_preferred_name"]: {
            codelist["codelist_submission_value"] for codelist in item["codelists"]
        }
        for item in body["items"]
    }


def names(body):
    return [item["name"]["sponsor_preferred_name"] for item in body["items"]]


def restricted_codelist_uids(
    only_response_codelists=False, only_ordinal_codelists=False
):
    """The uids of the codelists matching the restrictions, as found in the database"""
    result, _ = db.cypher_query(
        """
        MATCH (root:CTCodelistRoot)-[:HAS_NAME_ROOT]->(:CTCodelistNameRoot)-[:LATEST]->(name:CTCodelistNameValue)
        WHERE (NOT $response OR EXISTS { MATCH (root)<-[:HAS_VALID_CODELIST_FOR_ITEMS]-() })
            AND (NOT $ordinal OR name.is_ordinal = true)
        RETURN DISTINCT root.uid
        """,
        {"response": only_response_codelists, "ordinal": only_ordinal_codelists},
    )
    return {uid for (uid,) in result}


def codelist_uids_by_term_uid(body):
    return {
        item["term_uid"]: [codelist["codelist_uid"] for codelist in item["codelists"]]
        for item in body["items"]
    }


def assert_restriction_of_the_listing(api_client, flags, **params):
    """
    The restricted listing is the unrestricted one, with only the matching codelists for each term,
    without the terms left without codelist
    """
    matching = restricted_codelist_uids(**flags)
    unrestricted = codelist_uids_by_term_uid(get(api_client, page_size=0, **params))
    expected = {
        term_uid: [uid for uid in uids if uid in matching]
        for term_uid, uids in unrestricted.items()
    }
    expected = {term_uid: uids for term_uid, uids in expected.items() if uids}

    body = get(api_client, page_size=0, total_count=True, **params, **flags)
    assert codelist_uids_by_term_uid(body) == expected
    assert body["total"] == len(expected)
    return body


def test_the_codelists_are_not_restricted_by_default(api_client):
    for flags in (
        {},
        {"only_response_codelists": False, "only_ordinal_codelists": False},
    ):
        body = get(api_client, search=SEARCH, page_size=0, total_count=True, **flags)
        assert codelists_by_term_name(body) == {
            name: set(codelists) for name, (_, codelists) in TERMS.items()
        }
        assert body["total"] == len(TERMS)


@pytest.mark.parametrize("restriction", list(FLAGS))
def test_the_codelists_of_the_terms_are_restricted(api_client, restriction):
    body = get(
        api_client, search=SEARCH, page_size=0, total_count=True, **FLAGS[restriction]
    )
    assert codelists_by_term_name(body) == RESTRICTED_TERMS[restriction]
    # The terms in no matching codelist are not returned
    assert "Quokka None" not in names(body)
    assert body["total"] == len(RESTRICTED_TERMS[restriction])


def test_the_restricted_codelists_keep_their_properties(api_client):
    body = get(api_client, search="Quokka All", **FLAGS["only_ordinal_codelists"])
    (item,) = body["items"]
    assert sorted(
        (
            codelist["codelist_uid"],
            codelist["codelist_name"],
            codelist["codelist_submission_value"],
            codelist["submission_value"],
        )
        for codelist in item["codelists"]
    ) == sorted(
        [
            (codelist_uids["RESPORD"], "Quokka Response Ordinal", "RESPORD", "QALL"),
            (codelist_uids["PLAINORD"], "Quokka Plain Ordinal", "PLAINORD", "QALL"),
        ]
    )


@pytest.mark.parametrize("restriction", list(FLAGS))
def test_the_whole_listing_is_restricted(api_client, restriction):
    body = assert_restriction_of_the_listing(api_client, FLAGS[restriction])
    assert body["items"]


@pytest.mark.parametrize("search_mode", ["contains", "word", "fulltext", "semantic"])
@pytest.mark.parametrize("restriction", list(FLAGS))
def test_combined_with_the_search(api_client, search_mode, restriction):
    body = assert_restriction_of_the_listing(
        api_client, FLAGS[restriction], search=SEARCH, search_mode=search_mode
    )
    # The semantic search also returns the nearest terms that do not contain the search string
    quokka_terms = {
        name: codelists
        for name, codelists in codelists_by_term_name(body).items()
        if name.startswith(SEARCH)
    }
    assert quokka_terms == RESTRICTED_TERMS[restriction]
    if search_mode != "semantic":
        assert body["total"] == len(RESTRICTED_TERMS[restriction])


@pytest.mark.parametrize("search_mode", ["contains", "fulltext", "semantic"])
def test_pagination_sorting_and_total_count(api_client, search_mode):
    pages = [
        get(
            api_client,
            search=SEARCH,
            search_mode=search_mode,
            sort_by=json.dumps({"name.sponsor_preferred_name": True}),
            page_number=page_number,
            page_size=1,
            total_count=True,
            only_ordinal_codelists=True,
        )
        for page_number in (1, 2, 3)
    ]
    assert [names(page) for page in pages] == [
        ["Quokka All"],
        ["Quokka Ordinal"],
        [],
    ]
    # The last page gives the exact total of the restricted terms
    assert pages[1]["total"] == 2

    body = get(
        api_client,
        search=SEARCH,
        search_mode=search_mode,
        sort_by=json.dumps({"name.sponsor_preferred_name": False}),
        page_size=10,
        total_count=True,
        only_ordinal_codelists=True,
    )
    assert names(body) == ["Quokka Ordinal", "Quokka All"]
    assert body["total"] == 2


def test_combined_with_the_filters(api_client):
    body = get(
        api_client,
        search=SEARCH,
        filters=json.dumps({"name.sponsor_preferred_name": {"v": ["Quokka Response"]}}),
        total_count=True,
        only_response_codelists=True,
    )
    assert codelists_by_term_name(body) == {"Quokka Response": {"RESPNOM"}}
    assert body["total"] == 1

    body = get(
        api_client,
        search=SEARCH,
        filters=json.dumps({"name.sponsor_preferred_name": {"v": ["Quokka Ordinal"]}}),
        total_count=True,
        only_response_codelists=True,
    )
    assert body["items"] == []
    assert body["total"] == 0


def test_combined_with_a_codelist(api_client):
    # The terms of the plain codelist are listed with their ordinal codelists, not with the plain one
    body = get(
        api_client,
        codelist_uid=codelist_uids["PLAIN"],
        total_count=True,
        only_ordinal_codelists=True,
    )
    assert codelists_by_term_name(body) == RESTRICTED_TERMS["only_ordinal_codelists"]
    assert body["total"] == 2


def test_in_a_package(api_client):
    body = assert_restriction_of_the_listing(
        api_client,
        FLAGS["only_response_codelists"],
        package=cdisc_package_name,
    )
    assert len(body["items"]) == 1


@pytest.mark.parametrize("restriction", list(FLAGS))
def test_in_a_sponsor_package(api_client, restriction):
    assert_restriction_of_the_listing(
        api_client,
        FLAGS[restriction],
        package=sponsor_package_name,
        is_sponsor=True,
    )
    body = get(
        api_client,
        package=sponsor_package_name,
        is_sponsor=True,
        search=SEARCH,
        page_size=0,
        **FLAGS[restriction],
    )
    assert codelists_by_term_name(body) == RESTRICTED_TERMS[restriction]


def test_strict_boolean(api_client):
    for flag in FLAGS["both"]:
        response = api_client.get(URL, params={flag: "yes"})
        assert_response_status_code(response, 400)


def test_the_sponsor_listing_returns_each_term_once(api_client):
    body = get(
        api_client,
        package=sponsor_package_name,
        is_sponsor=True,
        page_size=0,
        total_count=True,
    )
    term_uids = [item["term_uid"] for item in body["items"]]
    assert term_uids
    assert len(term_uids) == len(set(term_uids))
    assert body["total"] == len(set(term_uids))
