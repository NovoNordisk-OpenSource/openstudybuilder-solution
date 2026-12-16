"""
Integration tests for the Papillons copies of the consumer API library endpoints:

  - `GET /v1/papillons/ct/codelists`             (same as `GET /v1/library/ct/codelists`)
  - `GET /v1/papillons/ct/codelist-terms`        (same as `GET /v1/library/ct/codelist-terms`)
  - `GET /v1/papillons/activities`               (same as `GET /v1/library/activities`)
  - `GET /v1/papillons/activity-instances`       (same as `GET /v1/library/activity-instances`)
  - `GET /v1/papillons/activity-item-classes`    (same as `GET /v1/library/activity-item-classes`)

Rule PAP-005: a Papillons library endpoint takes the same query parameters, with the
same defaults, as its Library endpoint and returns the same items in the same order and
shape; only the paths in the pagination links differ.
"""

import logging
from typing import Any

import pytest
from fastapi.testclient import TestClient

from clinical_mdr_api.models.biomedical_concepts.activity_item_class import (
    ActivityInstanceClassRelInput,
    NonStandardVariableInput,
)
from clinical_mdr_api.tests.integration.utils.api import inject_base_data
from clinical_mdr_api.tests.integration.utils.utils import TestUtils
from consumer_api.consumer_api import app
from consumer_api.tests.utils import assert_response_status_code, set_db

log = logging.getLogger(__name__)

BASE_URL = "/v1"

CODELIST_SUBMISSION_VALUE = "CT Codelist"
CODELIST_UID = "C66737"

# Library path -> Papillons path
ENDPOINTS = {
    "/library/ct/codelists": "/papillons/ct/codelists",
    "/library/ct/codelist-terms": "/papillons/ct/codelist-terms",
    "/library/activities": "/papillons/activities",
    "/library/activity-instances": "/papillons/activity-instances",
    "/library/activity-item-classes": "/papillons/activity-item-classes",
}

# Operation ids of the Library endpoints before STORY-0012; they must not change.
LIBRARY_OPERATION_IDS = {
    "/library/ct/codelists": "get_codelists_v1_library_ct_codelists_get",
    "/library/ct/codelist-terms": "get_codelist_terms_v1_library_ct_codelist_terms_get",
    "/library/activities": "get_library_activities_v1_library_activities_get",
    "/library/activity-instances": "get_library_activity_instances_v1_library_activity_instances_get",
    "/library/activity-item-classes": "get_library_activity_item_classes_v1_library_activity_item_classes_get",
}

# Placeholder replaced by the uid of a seeded Final activity
ACTIVITY_UID_PLACEHOLDER = "<activity_uid>"

# Global variables shared between fixtures and tests
seeded_activity_uid: str


@pytest.fixture(scope="module")
def api_client(test_data):
    """Create FastAPI test client
    using the database name set in the `test_data` fixture"""
    yield TestClient(app)


@pytest.fixture(scope="module")
def test_data():
    """Initialize test data: codelists and terms (Final and Draft names), activities in two
    statuses with a group and subgroup, activity instances (one with activity items), and a
    regular and a Non-Standard Variable activity item class."""
    db_name = "consumer-api-v1-papillons-library"
    set_db(db_name)
    inject_base_data(inject_unit_dimension=True)
    TestUtils.create_study_fields_ct_data()

    global seeded_activity_uid

    activity_instance_class = TestUtils.create_activity_instance_class(
        name="Papillons activity instance class"
    )
    aic_rel = ActivityInstanceClassRelInput(
        uid=activity_instance_class.uid,  # type: ignore[arg-type]
        mandatory=True,
        is_adam_param_specific_enabled=False,
        is_additional_optional=False,
        is_default_linked=False,
    )

    role_codelist = TestUtils.create_ct_codelist(
        name="ROLE", submission_value="ROLE", extensible=True, approve=True
    )
    role_term = TestUtils.create_ct_term(
        sponsor_preferred_name="Papillons role",
        codelist_uid=role_codelist.codelist_uid,
    )
    data_type_codelist = TestUtils.create_ct_codelist(
        name="DATATYPE", submission_value="DATATYPE", extensible=True, approve=True
    )
    data_type_term = TestUtils.create_ct_term(
        sponsor_preferred_name="Papillons data type",
        codelist_uid=data_type_codelist.codelist_uid,
    )

    regular_item_class = TestUtils.create_activity_item_class(
        name="Papillons regular item class",
        order=1,
        activity_instance_classes=[aic_rel],
        role_uid=role_term.term_uid,
        data_type_uid=data_type_term.term_uid,
    )
    TestUtils.create_activity_item_class(
        name="PAPNSV1",
        order=2,
        activity_instance_classes=[aic_rel],
        role_uid=role_term.term_uid,
        data_type_uid=data_type_term.term_uid,
        non_standard_variable=NonStandardVariableInput(
            code="PAPNSV1", is_multiple=False, length=8, is_cdisc_defined=False
        ),
    )

    activity_group = TestUtils.create_activity_group("Papillons Activity Group")
    activity_subgroup = TestUtils.create_activity_subgroup(
        "Papillons Activity Sub Group"
    )

    for idx in range(3):
        activity = TestUtils.create_activity(
            f"Papillons Activity {idx + 1:02d}",
            activity_groups=[activity_group.uid],
            activity_subgroups=[activity_subgroup.uid],
            approve=True,
        )
        if idx == 0:
            seeded_activity_uid = activity.uid
        TestUtils.create_activity_instance(
            name=f"Papillons activity instance {idx} - Final",
            activity_instance_class_uid=activity_instance_class.uid,  # type: ignore[arg-type]
            name_sentence_case=f"papillons activity instance {idx} - final",
            topic_code=f"PAP TC {idx} final",
            adam_param_code=f"pap_adam_param_code_{idx}_final",
            is_required_for_activity=True,
            activities=[activity.uid],
            activity_subgroups=[activity_subgroup.uid],
            activity_groups=[activity_group.uid],
            activity_items=[],
            approve=True,
        )
        TestUtils.create_activity_instance(
            name=f"Papillons activity instance {idx} - Draft",
            activity_instance_class_uid=activity_instance_class.uid,  # type: ignore[arg-type]
            name_sentence_case=f"papillons activity instance {idx} - draft",
            topic_code=f"PAP TC {idx} draft",
            adam_param_code=f"pap_adam_param_code_{idx}_draft",
            is_required_for_activity=True,
            activities=[activity.uid],
            activity_subgroups=[activity_subgroup.uid],
            activity_groups=[activity_group.uid],
            activity_items=[],
            approve=False,
        )
        TestUtils.create_activity(
            f"Papillons Activity Draft {idx + 1:02d}",
            activity_groups=[activity_group.uid],
            activity_subgroups=[activity_subgroup.uid],
            approve=False,
        )

    # One activity instance with a text activity item
    activity_with_items = TestUtils.create_activity(
        "Papillons Activity With Items",
        activity_groups=[activity_group.uid],
        activity_subgroups=[activity_subgroup.uid],
        approve=True,
    )
    TestUtils.create_activity_instance(
        name="Papillons activity instance with items",
        activity_instance_class_uid=activity_instance_class.uid,  # type: ignore[arg-type]
        name_sentence_case="papillons activity instance with items",
        topic_code="PAP TC with items",
        adam_param_code="pap_adam_param_with_items",
        is_required_for_activity=True,
        activities=[activity_with_items.uid],
        activity_subgroups=[activity_subgroup.uid],
        activity_groups=[activity_group.uid],
        activity_items=[
            {
                "activity_item_class_uid": regular_item_class.uid,
                "ct_terms": [],
                "unit_definition_uids": [],
                "is_adam_param_specific": False,
                "text_value": "Papillons text value",
            },
        ],
        approve=True,
    )


def _resolve(params: dict[str, Any]) -> dict[str, Any]:
    return {
        key: seeded_activity_uid if value == ACTIVITY_UID_PLACEHOLDER else value
        for key, value in params.items()
    }


def _get_ok(api_client: TestClient, path: str, params: dict[str, Any]):
    response = api_client.get(f"{BASE_URL}{path}", params=params)
    assert_response_status_code(response, 200)
    return response.json()


# (library path, query parameters, minimum number of items expected;
#  0 means the page must be empty, None means only the equality is checked)
EQUAL_CASES = [
    ("/library/ct/codelists", {}, 1),
    ("/library/ct/codelists", {"name_status": "Draft"}, 1),
    ("/library/ct/codelists", {"attributes_status": "Draft"}, None),
    (
        "/library/ct/codelists",
        {"name_status": "Final", "attributes_status": "Final"},
        1,
    ),
    ("/library/ct/codelist-terms", {}, 1),
    (
        "/library/ct/codelist-terms",
        {"codelist_submission_value": CODELIST_SUBMISSION_VALUE},
        10,
    ),
    ("/library/ct/codelist-terms", {"codelist_uid": CODELIST_UID}, 10),
    (
        "/library/ct/codelist-terms",
        {"codelist_uid": CODELIST_UID, "page_size": 4, "page_number": 2},
        4,
    ),
    ("/library/ct/codelist-terms", {"name_status": "Draft"}, None),
    ("/library/ct/codelist-terms", {"attributes_status": "Draft"}, None),
    ("/library/ct/codelist-terms", {"codelist_uid": "NONEXISTENT"}, 0),
    ("/library/activities", {}, 7),
    ("/library/activities", {"library": "Sponsor"}, 1),
    ("/library/activities", {"status": "Final"}, 4),
    ("/library/activities", {"status": "Draft"}, 3),
    ("/library/activities", {"sort_by": "uid", "sort_order": "desc"}, 7),
    ("/library/activities", {"page_size": 3, "page_number": 2}, 3),
    ("/library/activity-instances", {}, 7),
    ("/library/activity-instances", {"status": "Final"}, 4),
    ("/library/activity-instances", {"status": "Draft"}, 3),
    ("/library/activity-instances", {"activity_uid": ACTIVITY_UID_PLACEHOLDER}, 2),
    ("/library/activity-instances", {"sort_by": "uid", "sort_order": "desc"}, 7),
    ("/library/activity-item-classes", {}, 2),
    ("/library/activity-item-classes", {"is_nsv": "true"}, 1),
    ("/library/activity-item-classes", {"is_nsv": "false"}, 1),
    ("/library/activity-item-classes", {"status": "Final"}, 2),
    ("/library/activity-item-classes", {"sort_by": "name", "sort_order": "desc"}, 2),
]


@pytest.mark.parametrize(
    "library_path, params, min_items",
    [
        pytest.param(path, params, min_items, id=f"{path}-{params}")
        for path, params, min_items in EQUAL_CASES
    ],
)
def test_papillons_items_equal_library(
    api_client, library_path: str, params: dict[str, Any], min_items: int | None
):
    """PAP-005: the Papillons endpoint returns the same items, in the same order, as its
    Library endpoint for the same query."""
    params = _resolve(params)
    library_res = _get_ok(api_client, library_path, params)
    papillons_res = _get_ok(api_client, ENDPOINTS[library_path], params)

    TestUtils.assert_paginated_response_shape_ok(papillons_res, False)
    if min_items == 0:
        assert library_res["items"] == []
    elif min_items is not None:
        assert len(library_res["items"]) >= min_items
    assert papillons_res["items"] == library_res["items"]


# Library path -> filter used to check that the pagination links keep it
LINK_CASES = {
    "/library/ct/codelists": {"name_status": "Final"},
    "/library/ct/codelist-terms": {"codelist_uid": CODELIST_UID},
    "/library/activities": {"status": "Final"},
    "/library/activity-instances": {"status": "Final"},
    "/library/activity-item-classes": {"is_nsv": "false"},
}


@pytest.mark.parametrize("library_path", list(ENDPOINTS))
def test_papillons_pagination_links_use_papillons_path(api_client, library_path: str):
    """PAP-005: the pagination links of a Papillons endpoint point to the Papillons path and
    keep the filters; paging through them returns every item of the Library endpoint once.
    """
    papillons_path = ENDPOINTS[library_path]
    filters = LINK_CASES[library_path]

    expected = _get_ok(api_client, library_path, {**filters, "page_size": 1000})[
        "items"
    ]
    assert len(expected) > 0

    res = _get_ok(api_client, papillons_path, {**filters, "page_size": 1})
    for link in ("self", "prev", "next"):
        assert res[link].startswith(f"{BASE_URL}{papillons_path}?"), res[link]
        for key, value in filters.items():
            assert f"{key}={value}" in res[link], res[link]

    collected = list(res["items"])
    while res["items"]:
        response = api_client.get(res["next"])
        assert_response_status_code(response, 200)
        res = response.json()
        collected.extend(res["items"])

    assert collected == expected


@pytest.mark.parametrize("library_path", list(ENDPOINTS))
def test_papillons_invalid_page_size_is_400(api_client, library_path: str):
    """PAP-005: the Papillons endpoint validates `page_size` like its Library endpoint."""
    response = api_client.get(f"{BASE_URL}{ENDPOINTS[library_path]}?page_size=0")
    assert_response_status_code(response, 400)
    assert (
        response.json()["details"][0]["msg"]
        == "Input should be greater than or equal to 1"
    )


def test_papillons_routes_are_tagged_papillons(openapi_schema):
    """PAP-005: the five Papillons operations are in the `[V1] Papillons` group with the same
    parameters and response as their Library operations; the Library operations keep the
    `[V1] Library` group and their operation ids."""
    paths = openapi_schema["paths"]
    for library_path, papillons_path in ENDPOINTS.items():
        library_op = paths[f"{BASE_URL}{library_path}"]["get"]
        assert library_op["tags"] == ["[V1] Library"]
        assert library_op["operationId"] == LIBRARY_OPERATION_IDS[library_path]

        assert (
            f"{BASE_URL}{papillons_path}" in paths
        ), f"{BASE_URL}{papillons_path} is not in the OpenAPI schema"
        papillons_op = paths[f"{BASE_URL}{papillons_path}"]["get"]
        assert papillons_op["tags"] == ["[V1] Papillons"]
        assert papillons_op["operationId"] != library_op["operationId"]
        assert papillons_op["parameters"] == library_op["parameters"]
        assert papillons_op["responses"] == library_op["responses"]
        assert papillons_op["description"] == library_op["description"]
