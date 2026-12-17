"""
Tests for the restriction of the codelists listing to the response codelists
(`only_response_codelists` of GET /ct/codelists): the codelists valid for items,
linked from an activity item class by HAS_VALID_CODELIST_FOR_ITEMS.
It is combined with the search, the filters and the scopes of the listing,
as done by the activity instance creation forms.
"""

import json
import logging
import urllib.parse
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

log = logging.getLogger(__name__)

URL = "/ct/codelists"

# submission value -> (sponsor preferred name, is ordinal, valid for items)
SPONSOR_CODELISTS = {
    "SEVRESP": ("Severity Response", True, True),
    "OUTRESP": ("Outcome Response", False, True),
    "SEVGRADE": ("Severity Grade", True, False),
    "OUTGRADE": ("Outcome Grade", False, False),
}
SPONSOR_RESPONSE_CODELISTS = {
    submission_value
    for submission_value, (_, _, valid) in SPONSOR_CODELISTS.items()
    if valid
}

cdisc_package_name: str
sponsor_package_name: str
cdisc_response_codelist_uid: str
cdisc_other_codelist_uids: set[str]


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
    inject_and_clear_db("ct-codelist-only-response-codelists.api")
    inject_base_data(inject_unit_subset=False)
    create_fulltext_index()

    global cdisc_package_name, sponsor_package_name
    global cdisc_response_codelist_uid, cdisc_other_codelist_uids

    # CDISC codelists of a package, created before the sponsor codelists
    # so that they are not part of the sponsor package scope of the Sponsor library
    cdisc_package_name = "SDTM CT 2020-03-27"
    TestUtils.create_ct_package(
        catalogue="SDTM CT",
        name=cdisc_package_name,
        approve_elements=False,
        effective_date=datetime(2020, 3, 27, tzinfo=UTC),
    )
    package_codelist_uids = sorted(
        uid
        for (uid,) in db.cypher_query(
            """
            MATCH (:CTPackage {name: $package})-[:CONTAINS_CODELIST]->(:CTPackageCodelist)
                -[:CONTAINS_ATTRIBUTES]->(:CTCodelistAttributesValue)
                <-[:HAS_VERSION]-(:CTCodelistAttributesRoot)<-[:HAS_ATTRIBUTES_ROOT]-(root:CTCodelistRoot)
            RETURN DISTINCT root.uid
            """,
            {"package": cdisc_package_name},
        )[0]
    )
    assert len(package_codelist_uids) > 1
    cdisc_response_codelist_uid = package_codelist_uids[0]
    cdisc_other_codelist_uids = set(package_codelist_uids[1:])

    sponsor_codelist_uids = {}
    for submission_value, (name, is_ordinal, _) in SPONSOR_CODELISTS.items():
        sponsor_codelist_uids[submission_value] = TestUtils.create_ct_codelist(
            catalogue_name="SDTM CT",
            name=name,
            sponsor_preferred_name=name,
            submission_value=submission_value,
            library_name="Sponsor",
            approve=True,
            extensible=True,
            is_ordinal=is_ordinal,
        ).codelist_uid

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
            sponsor_codelist_uids[submission_value]
            for submission_value in sorted(SPONSOR_RESPONSE_CODELISTS)
        ]
        + [cdisc_response_codelist_uid],
    )

    sponsor_package_name = TestUtils.create_sponsor_ct_package(
        extends_package=cdisc_package_name, effective_date=date.today()
    ).name
    db.cypher_query("CALL db.awaitIndexes(300)")


def get(api_client, **params):
    response = api_client.get(
        URL, params={k: urllib.parse.unquote_plus(str(v)) for k, v in params.items()}
    )
    assert_response_status_code(response, 200)
    return response.json()


def submission_values(body):
    return {item["attributes"]["submission_value"] for item in body["items"]}


def uids(body):
    return {item["codelist_uid"] for item in body["items"]}


def response_codelist_uids():
    result, _ = db.cypher_query("""
        MATCH (root:CTCodelistRoot)<-[:HAS_VALID_CODELIST_FOR_ITEMS]-()
        RETURN DISTINCT root.uid
        """)
    return {uid for (uid,) in result}


def test_only_the_response_codelists_are_returned(api_client):
    body = get(
        api_client,
        only_response_codelists=True,
        page_size=0,
        total_count=True,
    )
    assert uids(body) == response_codelist_uids()
    assert cdisc_response_codelist_uid in uids(body)
    assert submission_values(body) >= SPONSOR_RESPONSE_CODELISTS
    assert not {"SEVGRADE", "OUTGRADE", "DATATYPE", "ROLE"} & submission_values(body)
    assert body["total"] == len(response_codelist_uids())


def test_all_the_codelists_are_returned_by_default(api_client):
    for params in ({}, {"only_response_codelists": False}):
        body = get(api_client, page_size=0, total_count=True, **params)
        assert set(SPONSOR_CODELISTS) <= submission_values(body)
        assert body["total"] > len(response_codelist_uids())


def test_strict_boolean(api_client):
    response = api_client.get(URL, params={"only_response_codelists": "yes"})
    assert_response_status_code(response, 400)


@pytest.mark.parametrize(
    ("page_number", "page_size", "expected_count"),
    [
        # A full page: the total is not taken from the count of all the codelists
        (1, 2, 2),
        (1, 10, 2),
        (2, 1, 1),
    ],
)
def test_total_count_of_the_response_codelists_of_a_library(
    api_client, page_number, page_size, expected_count
):
    body = get(
        api_client,
        only_response_codelists=True,
        library_name="Sponsor",
        page_number=page_number,
        page_size=page_size,
        total_count=True,
    )
    assert len(body["items"]) == expected_count
    assert submission_values(body) <= SPONSOR_RESPONSE_CODELISTS
    assert body["total"] == len(SPONSOR_RESPONSE_CODELISTS)


@pytest.mark.parametrize("search_mode", ["contains", "word", "fulltext"])
def test_combined_with_the_search(api_client, search_mode):
    body = get(
        api_client,
        search="severity",
        search_mode=search_mode,
        only_response_codelists=True,
        total_count=True,
    )
    assert submission_values(body) == {"SEVRESP"}
    assert body["total"] == 1

    # Without the restriction, the other codelist is found too
    body = get(api_client, search="severity", search_mode=search_mode)
    assert {"SEVRESP", "SEVGRADE"} <= submission_values(body)


def test_combined_with_the_search_and_the_ordinal_filter(api_client):
    ordinal = json.dumps({"name.is_ordinal": {"v": [True]}})
    body = get(
        api_client,
        only_response_codelists=True,
        filters=ordinal,
        library_name="Sponsor",
        total_count=True,
    )
    assert submission_values(body) == {"SEVRESP"}
    assert body["total"] == 1

    body = get(
        api_client,
        search="outcome",
        only_response_codelists=True,
        filters=ordinal,
    )
    assert body["items"] == []


def test_combined_with_the_search_in_a_library_without_response_codelist(
    api_client,
):
    body = get(
        api_client,
        search="severity",
        search_mode="fulltext",
        only_response_codelists=True,
        library_name="CDISC",
        total_count=True,
    )
    assert body["items"] == []
    assert body["total"] == 0


def test_in_a_package(api_client):
    body = get(
        api_client,
        package=cdisc_package_name,
        only_response_codelists=True,
        page_size=0,
        total_count=True,
    )
    assert uids(body) == {cdisc_response_codelist_uid}
    assert body["total"] == 1

    all_codelists = get(api_client, package=cdisc_package_name, page_size=0)
    assert cdisc_other_codelist_uids <= uids(all_codelists)


@pytest.mark.parametrize("library_name", [None, "Sponsor"])
def test_in_a_sponsor_package(api_client, library_name):
    params = {"package": sponsor_package_name, "is_sponsor": True}
    if library_name:
        params["library_name"] = library_name
    all_codelists = uids(get(api_client, page_size=0, **params))
    assert all_codelists

    body = get(
        api_client,
        only_response_codelists=True,
        page_size=0,
        total_count=True,
        **params,
    )
    assert uids(body)
    assert uids(body) <= response_codelist_uids() & all_codelists
    assert uids(body) == response_codelist_uids() & all_codelists
    assert body["total"] == len(uids(body))


@pytest.mark.parametrize("search_mode", ["contains", "fulltext"])
def test_in_a_sponsor_package_combined_with_the_search(api_client, search_mode):
    body = get(
        api_client,
        package=sponsor_package_name,
        is_sponsor=True,
        search="severity",
        search_mode=search_mode,
        only_response_codelists=True,
        page_size=0,
    )
    assert submission_values(body) <= {"SEVRESP"}
    assert "SEVGRADE" not in submission_values(body)
