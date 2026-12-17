"""
Tests for the search of the codelists listing inside a CT package and a sponsor CT package,
as done by the CT packages and the sponsor pages of the library.
The semantic mode in a package is tested in test_codelist_semantic_search.py.
"""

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

cdisc_package_name: str
sponsor_package_name: str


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
    inject_and_clear_db("ct-codelist-search-packages.api")
    inject_base_data(inject_unit_subset=False)
    create_fulltext_index()

    global cdisc_package_name, sponsor_package_name
    cdisc_package_name = "SDTM CT 2020-03-27"
    TestUtils.create_ct_package(
        catalogue="SDTM CT",
        name=cdisc_package_name,
        approve_elements=False,
        effective_date=datetime(2020, 3, 27, tzinfo=UTC),
    )
    sponsor_package_name = TestUtils.create_sponsor_ct_package(
        extends_package=cdisc_package_name, effective_date=date.today()
    ).name
    db.cypher_query("CALL db.awaitIndexes(300)")


def scopes():
    return {
        "cdisc package": {"package": cdisc_package_name},
        "sponsor package": {"package": sponsor_package_name, "is_sponsor": True},
        "sponsor package of a library": {
            "package": sponsor_package_name,
            "is_sponsor": True,
            "library_name": "Sponsor",
        },
    }


def get(api_client, **params):
    response = api_client.get(
        URL, params={k: urllib.parse.unquote_plus(str(v)) for k, v in params.items()}
    )
    assert_response_status_code(response, 200)
    return response.json()["items"]


@pytest.mark.parametrize(
    "scope", ["cdisc package", "sponsor package", "sponsor package of a library"]
)
@pytest.mark.parametrize("search_mode", ["contains", "word", "fulltext"])
def test_search_is_limited_to_the_package(api_client, scope, search_mode):
    params = scopes()[scope]
    package_codelists = get(api_client, page_size=0, **params)
    assert package_codelists
    target = package_codelists[0]

    found = get(
        api_client,
        search=target["name"]["name"],
        search_mode=search_mode,
        page_size=0,
        **params,
    )

    package_uids = {item["codelist_uid"] for item in package_codelists}
    assert target["codelist_uid"] in {item["codelist_uid"] for item in found}
    assert {item["codelist_uid"] for item in found} <= package_uids


@pytest.mark.parametrize("scope", ["cdisc package", "sponsor package"])
def test_search_in_a_package_with_total_count_and_pagination(api_client, scope):
    params = scopes()[scope]
    response = api_client.get(
        URL,
        params={
            "search": "CTCodelist",
            "page_size": 2,
            "total_count": True,
            **params,
        },
    )
    assert_response_status_code(response, 200)
    body = response.json()
    assert len(body["items"]) <= 2
    assert body["total"] >= len(body["items"])


@pytest.mark.parametrize("scope", ["cdisc package", "sponsor package"])
def test_a_search_without_match_in_a_package(api_client, scope):
    for search_mode in ("contains", "word", "fulltext"):
        assert (
            get(
                api_client,
                search="zzzzzzzzzz",
                search_mode=search_mode,
                **scopes()[scope],
            )
            == []
        )
