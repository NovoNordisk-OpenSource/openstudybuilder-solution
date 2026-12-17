"""Template lifecycle cascades must skip pre-instances that were deleted.

Deleting a draft pre-instance relabels its root `Deleted<label>` but keeps the
CREATED_FROM edge to the template. Inactivate, reactivate and cascade approve
used to inflate that node through neomodel and fail with 500.
"""

from typing import Any

import pytest
from fastapi.testclient import TestClient

from clinical_mdr_api.main import app
from clinical_mdr_api.tests.integration.utils.api import (
    inject_and_clear_db,
    inject_base_data,
)
from clinical_mdr_api.tests.integration.utils.utils import TestUtils
from clinical_mdr_api.tests.utils.checks import assert_response_status_code

SYNTAX_TYPES = ["endpoint", "objective", "criteria", "footnote", "activity-instruction"]


@pytest.fixture(scope="module")
def api_client():
    inject_and_clear_db("template-cascade-with-deleted-pre-instance.api")
    inject_base_data()
    TestUtils.create_template_parameter("TextValue")
    yield TestClient(app)


@pytest.fixture(scope="module")
def shared_data(api_client):
    criteria_type_codelist = TestUtils.create_ct_codelist(
        name="Criteria Type", submission_value="CRITRTP", extensible=True, approve=True
    )
    footnote_type_codelist = TestUtils.create_ct_codelist(
        name="Footnote Type", submission_value="FTNTTP", extensible=True, approve=True
    )
    group = TestUtils.create_activity_group(name="test activity group")
    subgroup = TestUtils.create_activity_subgroup(name="test activity subgroup")
    activity = TestUtils.create_activity(
        name="test activity",
        library_name="Sponsor",
        activity_groups=[group.uid],
        activity_subgroups=[subgroup.uid],
    )
    return {
        "criteria_type_uid": TestUtils.create_ct_term(
            sponsor_preferred_name="INCLUSION CRITERIA",
            codelist_uid=criteria_type_codelist.codelist_uid,
        ).term_uid,
        "footnote_type_uid": TestUtils.create_ct_term(
            sponsor_preferred_name="Schedule of Activities",
            codelist_uid=footnote_type_codelist.codelist_uid,
        ).term_uid,
        "activities": {
            "activity_uids": [activity.uid],
            "activity_group_uids": [group.uid],
            "activity_subgroup_uids": [subgroup.uid],
        },
    }


def _create_draft_pre_instance(syntax_type: str, shared_data: dict[str, Any]):
    """A draft (so deletable) pre-instance of a fresh, approved template."""
    activities = shared_data["activities"]
    if syntax_type == "endpoint":
        template = TestUtils.create_endpoint_template(library_name="Sponsor")
        return TestUtils.create_endpoint_pre_instance(template.uid, approve=False)
    if syntax_type == "objective":
        template = TestUtils.create_objective_template(library_name="Sponsor")
        return TestUtils.create_objective_pre_instance(template.uid, approve=False)
    if syntax_type == "criteria":
        template = TestUtils.create_criteria_template(
            type_uid=shared_data["criteria_type_uid"], library_name="Sponsor"
        )
        return TestUtils.create_criteria_pre_instance(template.uid, approve=False)
    if syntax_type == "footnote":
        template = TestUtils.create_footnote_template(
            type_uid=shared_data["footnote_type_uid"],
            library_name="Sponsor",
            **activities,
        )
        return TestUtils.create_footnote_pre_instance(
            template.uid, approve=False, **activities
        )
    template = TestUtils.create_activity_instruction_template(
        library_name="Sponsor", **activities
    )
    return TestUtils.create_activity_instruction_pre_instance(
        template.uid, approve=False, **activities
    )


@pytest.fixture
def template_with_deleted_pre_instance(api_client, shared_data, request):
    syntax_type = request.param
    pre_instance = _create_draft_pre_instance(syntax_type, shared_data)
    response = api_client.delete(f"/{syntax_type}-pre-instances/{pre_instance.uid}")
    assert_response_status_code(response, 204)
    return syntax_type, pre_instance.template_uid


@pytest.mark.parametrize(
    "template_with_deleted_pre_instance", SYNTAX_TYPES, indirect=True
)
def test_inactivate_and_reactivate_template(
    api_client, template_with_deleted_pre_instance
):
    syntax_type, template_uid = template_with_deleted_pre_instance
    url = f"/{syntax_type}-templates/{template_uid}/activations"

    assert_response_status_code(api_client.delete(url), 200)
    assert_response_status_code(api_client.post(url), 200)


@pytest.mark.parametrize(
    "template_with_deleted_pre_instance", SYNTAX_TYPES, indirect=True
)
def test_cascade_approve_new_template_version(
    api_client, template_with_deleted_pre_instance
):
    syntax_type, template_uid = template_with_deleted_pre_instance
    url = f"/{syntax_type}-templates/{template_uid}"
    name = api_client.get(url).json()["name"]
    response = api_client.post(
        f"{url}/versions", json={"name": name, "change_description": "new version"}
    )
    assert_response_status_code(response, 201)

    response = api_client.post(f"{url}/approvals?cascade=true")

    assert_response_status_code(response, 201)
