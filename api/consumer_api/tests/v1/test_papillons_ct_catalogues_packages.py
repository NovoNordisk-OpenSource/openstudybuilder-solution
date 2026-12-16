"""
Integration tests for the Papillons CT catalogue and CT package lists:

  - `GET /v1/papillons/ct/catalogues` (rule PAP-006)
  - `GET /v1/papillons/ct/packages`   (rule PAP-007)
"""

import logging
from datetime import UTC, date, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient
from neomodel import db

from clinical_mdr_api.tests.integration.utils.api import inject_base_data
from clinical_mdr_api.tests.integration.utils.utils import TestUtils
from common.config import settings
from consumer_api.consumer_api import app
from consumer_api.tests.utils import assert_response_status_code, set_db

log = logging.getLogger(__name__)

BASE_URL = "/v1"
CATALOGUES_URL = f"{BASE_URL}/papillons/ct/catalogues"
PACKAGES_URL = f"{BASE_URL}/papillons/ct/packages"

SPONSOR_CATALOGUE = "PAPILLONS SPONSOR CT"
ORPHAN_CATALOGUE = "PAPILLONS ORPHAN CT"

CT_CATALOGUE_FIELDS = {"name", "library_name"}
CT_PACKAGE_FIELDS = {
    "uid",
    "catalogue_name",
    "name",
    "label",
    "description",
    "href",
    "registration_status",
    "source",
    "extends_package",
    "import_date",
    "effective_date",
    "author_username",
}

# Standard package made by `TestUtils.create_ct_package`: Date effective date and a naive
# (zone-less) import date, as older imports stored it.
SDTM_PACKAGE = "SDTM CT 2020-03-27"
# Standard package in the SDTM CT catalogue whose name sorts before every catalogue name, so that
# sorting by catalogue_name and sorting by name give different orders.
EARLY_NAMED_PACKAGE = "AAA PAPILLONS SORT CHECK 2023-01-01"
# Standard package made by `TestUtils.create_ct_package` with a zoned import date.
ADAM_PACKAGE = "ADAM CT 2021-06-25"
# Standard package stored as the CDISC import stores it: DateTime effective date and every
# optional property set.
DDF_PACKAGE = "DDF CT 2022-12-16"
DDF_PACKAGE_AUTHOR_ID = "papillons-test-author"
# Sponsor package made by the main API service, extending SDTM_PACKAGE.
SPONSOR_PACKAGE = f"{settings.sponsor_library_name} SDTM CT 2020-04-01"

STANDARD_PACKAGES = {SDTM_PACKAGE, ADAM_PACKAGE, DDF_PACKAGE, EARLY_NAMED_PACKAGE}
ALL_PACKAGES = STANDARD_PACKAGES | {SPONSOR_PACKAGE}

# Standard packages that `inject_base_data` makes (named after today's date), by catalogue;
# filled by the `test_data` fixture.
BASE_PACKAGES: dict[str, str] = {}


def _base(catalogue: str | None = None) -> set[str]:
    return {
        name
        for name, package_catalogue in BASE_PACKAGES.items()
        if catalogue is None or package_catalogue == catalogue
    }


@pytest.fixture(scope="module")
def api_client(test_data):
    """Create FastAPI test client
    using the database name set in the `test_data` fixture"""
    yield TestClient(app)


@pytest.fixture(scope="module")
def test_data():
    """Initialize test data: the CDISC catalogues made by `inject_base_data`, one catalogue in the
    Sponsor library, one catalogue without a library, three standard packages and one sponsor
    package."""
    db_name = "consumer-api-v1-papillons-ct"
    set_db(db_name)
    inject_base_data()
    rows, _ = db.cypher_query(
        "MATCH (catalogue:CTCatalogue)-[:CONTAINS_PACKAGE]->(package:CTPackage) "
        "RETURN package.name, catalogue.name"
    )
    BASE_PACKAGES.update({name: catalogue for name, catalogue in rows})

    TestUtils.create_ct_catalogue(
        library=settings.sponsor_library_name, catalogue_name=SPONSOR_CATALOGUE
    )
    db.cypher_query("CREATE (:CTCatalogue {name: $name})", {"name": ORPHAN_CATALOGUE})

    TestUtils.create_ct_package(
        number_of_codelists=1,
        catalogue=settings.sdtm_ct_catalogue_name,
        name=SDTM_PACKAGE,
        import_date=datetime(2020, 3, 30, 8, 0, 0),
        effective_date=datetime(2020, 3, 27),
    )
    TestUtils.create_ct_package(
        number_of_codelists=0,
        catalogue=settings.sdtm_ct_catalogue_name,
        name=EARLY_NAMED_PACKAGE,
        import_date=datetime(2023, 1, 2, 8, 0, 0, tzinfo=UTC),
        effective_date=datetime(2023, 1, 1),
    )
    TestUtils.create_ct_package(
        number_of_codelists=1,
        catalogue=settings.adam_ct_catalogue_name,
        name=ADAM_PACKAGE,
        import_date=datetime(2021, 6, 28, 9, 30, 0, tzinfo=UTC),
        effective_date=datetime(2021, 6, 25),
    )
    db.cypher_query(
        """
        MATCH (catalogue:CTCatalogue {name: $catalogue})
        CREATE (catalogue)-[:CONTAINS_PACKAGE]->(package:CTPackage)
        SET package.uid = $name,
            package.name = $name,
            package.label = "Controlled Terminology Package 52 Effective 2022-12-16",
            package.description = "DDF Controlled Terminology",
            package.href = "/mdr/ct/packages/ddfct-2022-12-16",
            package.registration_status = "Final",
            package.source = "This is the source",
            package.import_date = datetime("2022-12-20T10:00:00Z"),
            package.effective_date = datetime("2022-12-16T00:00:00Z"),
            package.author_id = $author_id
        """,
        {
            "catalogue": settings.ddf_ct_catalogue_name,
            "name": DDF_PACKAGE,
            "author_id": DDF_PACKAGE_AUTHOR_ID,
        },
    )
    TestUtils.create_sponsor_ct_package(
        extends_package=SDTM_PACKAGE, effective_date=date(2020, 4, 1)
    )


def _get_ok(api_client: TestClient, url: str, **params: Any) -> dict[str, Any]:
    response = api_client.get(url, params=params)
    assert_response_status_code(response, 200)
    return response.json()


def _page_through(api_client: TestClient, res: dict[str, Any]) -> list[dict[str, Any]]:
    collected = list(res["items"])
    while res["items"]:
        response = api_client.get(res["next"])
        assert_response_status_code(response, 200)
        res = response.json()
        collected.extend(res["items"])
    return collected


# ------- CT catalogues (PAP-006) -------


def test_ct_catalogues_fields_and_sorted_by_name(api_client):
    """PAP-006: one item per CT catalogue with its name and library name, sorted by name."""
    res = _get_ok(api_client, CATALOGUES_URL, page_size=1000)
    TestUtils.assert_paginated_response_shape_ok(res, False)

    rows, _ = db.cypher_query("""
        MATCH (catalogue:CTCatalogue)
        OPTIONAL MATCH (library:Library)-[:CONTAINS_CATALOGUE]->(catalogue)
        RETURN catalogue.name, library.name
        """)
    expected = {name: library_name for name, library_name in rows}
    assert {
        SPONSOR_CATALOGUE,
        ORPHAN_CATALOGUE,
        settings.sdtm_ct_catalogue_name,
    } <= set(expected)

    for item in res["items"]:
        assert set(item) == CT_CATALOGUE_FIELDS
    assert {item["name"]: item["library_name"] for item in res["items"]} == expected
    assert len(res["items"]) == len(expected)

    names = [item["name"] for item in res["items"]]
    assert names == sorted(names, key=str.lower)
    assert {item["name"]: item["library_name"] for item in res["items"]}[
        settings.sdtm_ct_catalogue_name
    ] == settings.cdisc_library_name


def test_ct_catalogues_catalogue_without_library_has_null_library_name(api_client):
    """PAP-006: a catalogue that no library contains has a null library name."""
    res = _get_ok(api_client, CATALOGUES_URL, page_size=1000)
    orphan = [item for item in res["items"] if item["name"] == ORPHAN_CATALOGUE]
    assert orphan == [{"name": ORPHAN_CATALOGUE, "library_name": None}]


def test_ct_catalogues_filter_library_name(api_client):
    """PAP-006: `library_name` keeps only that library's catalogues; the links keep it."""
    res = _get_ok(
        api_client, CATALOGUES_URL, library_name=settings.sponsor_library_name
    )
    assert res["items"] == [
        {"name": SPONSOR_CATALOGUE, "library_name": settings.sponsor_library_name}
    ]
    assert f"library_name={settings.sponsor_library_name}" in res["self"]

    res = _get_ok(api_client, CATALOGUES_URL, library_name=settings.cdisc_library_name)
    assert len(res["items"]) >= 4
    assert {item["library_name"] for item in res["items"]} == {
        settings.cdisc_library_name
    }


def test_ct_catalogues_unknown_library_empty_page(api_client):
    """PAP-006: an unknown library gives an empty page, not an error."""
    res = _get_ok(api_client, CATALOGUES_URL, library_name="NONEXISTENT")
    assert res["items"] == []


def test_ct_catalogues_pagination(api_client):
    """PAP-006: the list is paginated like the other consumer library lists."""
    expected = _get_ok(api_client, CATALOGUES_URL, page_size=1000)["items"]

    res = _get_ok(api_client, CATALOGUES_URL, page_size=2)
    assert len(res["items"]) == 2
    for link in ("self", "prev", "next"):
        assert res[link].startswith(f"{CATALOGUES_URL}?"), res[link]
    assert _page_through(api_client, res) == expected

    response = api_client.get(f"{CATALOGUES_URL}?page_size=0")
    assert_response_status_code(response, 400)


# ------- CT packages (PAP-007) -------


def _uids(res: dict[str, Any]) -> set[str]:
    return {item["uid"] for item in res["items"]}


def test_ct_packages_default_returns_standard_packages_only(api_client):
    """PAP-007: by default only standard packages (those that extend no package) are returned."""
    res = _get_ok(api_client, PACKAGES_URL)
    TestUtils.assert_paginated_response_shape_ok(res, False)
    assert _uids(res) == STANDARD_PACKAGES | _base()
    assert all(item["extends_package"] is None for item in res["items"])


def test_ct_packages_sponsor_only(api_client):
    """PAP-007: `sponsor_only` returns only sponsor packages, and wins over `standards_only`."""
    for params in (
        {"sponsor_only": "true"},
        {"sponsor_only": "true", "standards_only": "true"},
        {"sponsor_only": "true", "standards_only": "false"},
    ):
        res = _get_ok(api_client, PACKAGES_URL, **params)
        assert _uids(res) == {SPONSOR_PACKAGE}, params
        assert res["items"][0]["extends_package"] == SDTM_PACKAGE
        assert "sponsor_only=true" in res["self"]


def test_ct_packages_standards_only_false_returns_all_with_fields(api_client):
    """PAP-007: `standards_only=false` returns standard and sponsor packages, each with the
    fields of the main API's CT package."""
    res = _get_ok(api_client, PACKAGES_URL, standards_only="false")
    assert _uids(res) == ALL_PACKAGES | _base()
    for item in res["items"]:
        assert set(item) == CT_PACKAGE_FIELDS
        for field in (
            "uid",
            "catalogue_name",
            "name",
            "import_date",
            "effective_date",
            "author_username",
        ):
            assert item[field] is not None, f"{item['uid']}: {field} is None"
        assert datetime.fromisoformat(item["import_date"]).tzinfo is not None
        assert date.fromisoformat(item["effective_date"])

    by_uid = {item["uid"]: item for item in res["items"]}

    assert by_uid[DDF_PACKAGE] == {
        "uid": DDF_PACKAGE,
        "catalogue_name": settings.ddf_ct_catalogue_name,
        "name": DDF_PACKAGE,
        "label": "Controlled Terminology Package 52 Effective 2022-12-16",
        "description": "DDF Controlled Terminology",
        "href": "/mdr/ct/packages/ddfct-2022-12-16",
        "registration_status": "Final",
        "source": "This is the source",
        "extends_package": None,
        "import_date": by_uid[DDF_PACKAGE]["import_date"],
        "effective_date": "2022-12-16",
        "author_username": DDF_PACKAGE_AUTHOR_ID,
    }
    assert datetime.fromisoformat(by_uid[DDF_PACKAGE]["import_date"]) == datetime(
        2022, 12, 20, 10, 0, 0, tzinfo=UTC
    )

    # A naive import date is read as UTC
    assert by_uid[SDTM_PACKAGE]["catalogue_name"] == settings.sdtm_ct_catalogue_name
    assert by_uid[SDTM_PACKAGE]["effective_date"] == "2020-03-27"
    assert datetime.fromisoformat(by_uid[SDTM_PACKAGE]["import_date"]) == datetime(
        2020, 3, 30, 8, 0, 0, tzinfo=UTC
    )
    assert by_uid[ADAM_PACKAGE]["effective_date"] == "2021-06-25"
    assert datetime.fromisoformat(by_uid[ADAM_PACKAGE]["import_date"]) == datetime(
        2021, 6, 28, 9, 30, 0, tzinfo=UTC
    )

    sponsor = by_uid[SPONSOR_PACKAGE]
    assert sponsor["catalogue_name"] == settings.sdtm_ct_catalogue_name
    assert sponsor["extends_package"] == SDTM_PACKAGE
    assert sponsor["effective_date"] == "2020-04-01"
    # The author id is resolved to the username of its User node
    assert sponsor["author_username"] == "unknown-user@example.com"


def test_ct_packages_filter_catalogue_name(api_client):
    """PAP-007: `catalogue_name` keeps one catalogue's packages; the links keep it."""
    res = _get_ok(
        api_client,
        PACKAGES_URL,
        catalogue_name=settings.sdtm_ct_catalogue_name,
        standards_only="false",
    )
    assert _uids(res) == {SDTM_PACKAGE, SPONSOR_PACKAGE, EARLY_NAMED_PACKAGE} | _base(
        settings.sdtm_ct_catalogue_name
    )
    assert "catalogue_name=SDTM%20CT" in res["self"] or (
        "catalogue_name=SDTM+CT" in res["self"]
    )
    assert "standards_only=false" in res["self"]

    res = _get_ok(
        api_client, PACKAGES_URL, catalogue_name=settings.adam_ct_catalogue_name
    )
    assert _uids(res) == {ADAM_PACKAGE} | _base(settings.adam_ct_catalogue_name)


def test_ct_packages_unknown_catalogue_empty_page(api_client):
    """PAP-007: an unknown catalogue gives an empty page, not an error."""
    res = _get_ok(api_client, PACKAGES_URL, catalogue_name="NONEXISTENT")
    assert res["items"] == []


@pytest.mark.parametrize("sort_order", ["asc", "desc"])
@pytest.mark.parametrize("sort_by", ["name", "effective_date", "catalogue_name"])
def test_ct_packages_sorting(api_client, sort_by: str, sort_order: str):
    """PAP-007: packages are sorted by name, effective_date or catalogue_name."""
    res = _get_ok(
        api_client,
        PACKAGES_URL,
        standards_only="false",
        sort_by=sort_by,
        sort_order=sort_order,
    )
    assert _uids(res) == ALL_PACKAGES | _base()
    values = [item[sort_by] for item in res["items"]]
    assert values == sorted(values, key=str.lower, reverse=sort_order == "desc")
    assert f"sort_by={sort_by}" in res["self"]
    assert f"sort_order={sort_order}" in res["self"]


def test_ct_packages_default_sort_is_name(api_client):
    """PAP-007: without `sort_by`, packages are sorted by ascending name."""
    res = _get_ok(api_client, PACKAGES_URL, standards_only="false")
    names = [item["name"] for item in res["items"]]
    assert names == sorted(names, key=str.lower)


def test_ct_packages_pagination(api_client):
    """PAP-007: the list is paginated; the links keep the filters."""
    expected = _get_ok(api_client, PACKAGES_URL, standards_only="false")["items"]

    res = _get_ok(api_client, PACKAGES_URL, standards_only="false", page_size=1)
    assert len(res["items"]) == 1
    for link in ("self", "prev", "next"):
        assert res[link].startswith(f"{PACKAGES_URL}?"), res[link]
        assert "standards_only=false" in res[link]
    assert _page_through(api_client, res) == expected


def test_ct_packages_invalid_sort_by_is_400(api_client):
    """PAP-007: an unknown sort field is rejected."""
    response = api_client.get(f"{PACKAGES_URL}?sort_by=unknown_field")
    assert_response_status_code(response, 400)


def test_ct_packages_invalid_page_size_is_400(api_client):
    """PAP-007: `page_size` is validated like the other consumer library lists."""
    response = api_client.get(f"{PACKAGES_URL}?page_size=0")
    assert_response_status_code(response, 400)
    assert (
        response.json()["details"][0]["msg"]
        == "Input should be greater than or equal to 1"
    )


def test_ct_packages_sort_by_catalogue_name_differs_from_name(api_client):
    """PAP-007: sorting by catalogue_name orders by the catalogue, not by the package name."""
    by_catalogue = _get_ok(
        api_client, PACKAGES_URL, standards_only="false", sort_by="catalogue_name"
    )["items"]
    by_name = _get_ok(api_client, PACKAGES_URL, standards_only="false", sort_by="name")[
        "items"
    ]
    assert by_name[0]["name"] == EARLY_NAMED_PACKAGE
    assert by_catalogue[0]["catalogue_name"] == settings.adam_ct_catalogue_name
    assert [item["uid"] for item in by_catalogue] != [item["uid"] for item in by_name]
