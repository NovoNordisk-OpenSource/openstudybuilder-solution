"""
Tests for /studies/{study_uid}/study-cohorts endpoints
"""

import logging
from typing import Any
from unittest import mock

import pytest
from fastapi.testclient import TestClient

from clinical_mdr_api.domains.study_selections.study_selection_cohort import (
    StudyCohortType,
)
from clinical_mdr_api.main import app
from clinical_mdr_api.models.study_selections.study import Study
from clinical_mdr_api.models.study_selections.study_selection import StudySelectionArm
from clinical_mdr_api.tests.integration.utils.api import (
    inject_and_clear_db,
    inject_base_data,
)
from clinical_mdr_api.tests.integration.utils.utils import TestUtils
from clinical_mdr_api.tests.utils.checks import assert_response_status_code

log = logging.getLogger(__name__)

# Global variables shared between fixtures and tests
study: Study
study_arm: StudySelectionArm
test_data_dict: dict[str, Any]


@pytest.fixture(scope="module")
def api_client(test_data):
    """Create FastAPI test client
    using the database name set in the `test_data` fixture"""
    client = TestClient(app)
    yield client


@pytest.fixture(scope="module")
def test_data():
    """Initialize test data"""
    db_name = "studycohortapi"
    inject_and_clear_db(db_name)

    global study, test_data_dict
    study, test_data_dict = inject_base_data()
    global study_arm
    study_arm = TestUtils.create_study_arm(
        study_uid=study.uid,
        name="test_arm",
        short_name="test_arm",
    )

    yield


@pytest.mark.order("last")
def test_integrity_checks_for_all_studies(api_client):
    """
    Test integrity checks for all available studies in the database.

    This test should always be executed at the END to check the health of the remaining database.
    It validates that all studies in the database pass integrity checks after all other tests have run.
    """
    TestUtils.run_integrity_checks_for_all_studies(api_client)


def test_cohort_modify_actions_on_locked_study(api_client):
    response = api_client.post(
        f"/studies/{study.uid}/study-cohorts",
        json={
            "name": "Cohort_Name_1",
            "short_name": "Cohort_Short_Name_1",
            "code": "Cohort_code_1",
        },
    )
    assert_response_status_code(response, 201)

    # get all cohorts
    response = api_client.get(
        f"/studies/{study.uid}/study-cohort/audit-trail/",
    )
    res = response.json()
    assert_response_status_code(response, 200)
    old_res = res
    cohort_uid = res[0]["cohort_uid"]

    # update study title to be able to lock it
    response = api_client.patch(
        f"/studies/{study.uid}",
        json={"current_metadata": {"study_description": {"study_title": "new title"}}},
    )
    assert_response_status_code(response, 200)

    # Lock
    response = api_client.post(
        f"/studies/{study.uid}/locks",
        json={
            "change_description": "Lock 1",
            "reason_for_change_uid": test_data_dict["reason_for_lock_terms"][
                0
            ].term_uid,
        },
    )
    assert_response_status_code(response, 201)

    response = api_client.post(
        f"/studies/{study.uid}/study-cohorts",
        json={
            "name": "Cohort_Name_2",
            "short_name": "Cohort_Short_Name_2",
            "code": "Cohort_code_2",
        },
    )
    assert_response_status_code(response, 400)
    res = response.json()
    assert res["message"] == f"Study with UID '{study.uid}' is locked."
    # edit cohort
    response = api_client.patch(
        f"/studies/{study.uid}/study-cohorts/{cohort_uid}",
        json={
            "name": "New_cohort_Name_1",
        },
    )
    assert_response_status_code(response, 400)
    res = response.json()
    assert res["message"] == f"Study with UID '{study.uid}' is locked."

    # get all history when was locked
    response = api_client.get(
        f"/studies/{study.uid}/study-cohort/audit-trail/",
    )
    assert_response_status_code(response, 200)
    res = response.json()
    assert old_res == res

    # test cannot delete
    response = api_client.delete(f"/studies/{study.uid}/study-cohorts/{cohort_uid}")
    assert_response_status_code(response, 400)
    assert response.json()["message"] == f"Study with UID '{study.uid}' is locked."


def test_study_cohort_study_value_version(api_client):
    # Unlock -- Study remain unlocked
    response = api_client.post(
        f"/studies/{study.uid}/unlocks",
        json={
            "change_description": "Unlock",
            "reason_for_change_uid": test_data_dict["reason_for_unlock_terms"][
                0
            ].term_uid,
        },
    )
    assert_response_status_code(response, 201)

    response = api_client.post(
        f"/studies/{study.uid}/study-branch-arms",
        json={
            "name": "BranchArm_Name_1",
            "short_name": "BranchArm_Short_Name_1",
            "code": "BranchArm_code_1",
            "description": "desc...",
            "randomization_group": "Randomization_Group_1",
            "number_of_subjects": 1,
            "arm_uid": study_arm.arm_uid,
        },
    )
    assert_response_status_code(response, 201)
    res = response.json()
    branch_arm = res

    response = api_client.post(
        f"/studies/{study.uid}/study-cohorts",
        json={
            "name": "Cohort_Name_2",
            "short_name": "Cohort_Short_Name_2",
            "code": "Cohort_code_2",
            "cohort_type": "STUDY_BRANCHING",
            "branch_arm_uids": [
                branch_arm["branch_arm_uid"],
            ],
        },
    )
    assert_response_status_code(response, 201)
    res = response.json()
    cohort = res

    before_unlock_arms = api_client.get(f"/studies/{study.uid}/study-arms").json()
    before_unlock_branch_arms = api_client.get(
        f"/studies/{study.uid}/study-branch-arms"
    ).json()
    before_unlock_cohorts = api_client.get(f"/studies/{study.uid}/study-cohorts").json()

    # Lock
    response = api_client.post(
        f"/studies/{study.uid}/locks",
        json={
            "change_description": "Lock 1",
            "reason_for_change_uid": test_data_dict["reason_for_lock_terms"][
                0
            ].term_uid,
        },
    )
    assert_response_status_code(response, 201)
    # Unlock -- Study remain unlocked
    response = api_client.post(
        f"/studies/{study.uid}/unlocks",
        json={
            "change_description": "Unlock",
            "reason_for_change_uid": test_data_dict["reason_for_unlock_terms"][
                0
            ].term_uid,
        },
    )
    assert_response_status_code(response, 201)

    # edit arm
    response = api_client.patch(
        f"/studies/{study.uid}/study-arms/{study_arm.arm_uid}",
        json={
            "name": "New_Arm_Name_1",
        },
    )
    assert_response_status_code(response, 200)
    response.json()

    # edit branch arm
    response = api_client.patch(
        f"/studies/{study.uid}/study-branch-arms/{branch_arm['branch_arm_uid']}",
        json={
            "name": "New_Branch_Arm_Name_1",
        },
    )
    assert_response_status_code(response, 200)
    response.json()

    # edit cohort
    response = api_client.patch(
        f"/studies/{study.uid}/study-cohorts/{cohort['cohort_uid']}",
        json={
            "name": "New_cohort_Name_2",
        },
    )
    assert_response_status_code(response, 200)
    response.json()

    # get all
    for i, _ in enumerate(before_unlock_arms["items"]):
        before_unlock_arms["items"][i]["study_version"] = mock.ANY
    assert (
        before_unlock_arms
        == api_client.get(
            f"/studies/{study.uid}/study-arms?study_value_version=2"
        ).json()
    )
    for i, _ in enumerate(before_unlock_branch_arms["items"]):
        before_unlock_branch_arms["items"][i]["study_version"] = mock.ANY
    assert (
        before_unlock_branch_arms
        == api_client.get(
            f"/studies/{study.uid}/study-branch-arms?study_value_version=2"
        ).json()
    )
    for i, _ in enumerate(before_unlock_cohorts["items"]):
        before_unlock_cohorts["items"][i]["study_version"] = mock.ANY
        if before_unlock_cohorts["items"][i]["branch_arm_roots"]:
            for ith_branch, _ in enumerate(
                before_unlock_cohorts["items"][i]["branch_arm_roots"]
            ):
                before_unlock_cohorts["items"][i]["branch_arm_roots"][ith_branch][
                    "study_version"
                ] = mock.ANY
    assert (
        before_unlock_cohorts
        == api_client.get(
            f"/studies/{study.uid}/study-cohorts?study_value_version=2"
        ).json()
    )


@pytest.mark.parametrize(
    "export_format",
    [
        pytest.param("text/csv"),
        pytest.param("text/xml"),
        pytest.param(
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        ),
    ],
)
def test_get_study_cohorts_csv_xml_excel(api_client, export_format):
    url = f"/studies/{study.uid}/study-cohorts"
    exported_data = TestUtils.verify_exported_data_format(
        api_client, export_format, url
    )
    if export_format == "text/csv":
        assert "study_version" in str(exported_data.read())
        assert "LATEST" in str(exported_data.read())


def test_study_cohort_type_default_create_and_edit(api_client):
    new_study = TestUtils.create_study()

    response = api_client.post(
        f"/studies/{new_study.uid}/study-cohorts",
        json={"name": "Cohort default", "short_name": "CDEF"},
    )
    assert_response_status_code(response, 201)
    assert response.json()["cohort_type"] == "GENERAL"

    response = api_client.post(
        f"/studies/{new_study.uid}/study-cohorts",
        json={
            "name": "Cohort branching",
            "short_name": "CBR",
            "cohort_type": "STUDY_BRANCHING",
        },
    )
    assert_response_status_code(response, 201)
    cohort = response.json()
    assert cohort["cohort_type"] == "STUDY_BRANCHING"

    # Omitting cohort_type on patch keeps the current value
    response = api_client.patch(
        f"/studies/{new_study.uid}/study-cohorts/{cohort['cohort_uid']}",
        json={"name": "Cohort renamed"},
    )
    assert_response_status_code(response, 200)
    assert response.json()["cohort_type"] == "STUDY_BRANCHING"

    response = api_client.patch(
        f"/studies/{new_study.uid}/study-cohorts/{cohort['cohort_uid']}",
        json={"cohort_type": "GENERAL"},
    )
    assert_response_status_code(response, 200)
    assert response.json()["cohort_type"] == "GENERAL"


def test_study_cohort_type_invalid_value(api_client):
    new_study = TestUtils.create_study()
    response = api_client.post(
        f"/studies/{new_study.uid}/study-cohorts",
        json={
            "name": "Bad",
            "short_name": "BAD",
            "cohort_type": "Study Branching Cohort",
        },
    )
    assert_response_status_code(response, 400)


def test_study_cohort_can_link_to_arms_and_branch_arms_for_any_type(api_client):
    new_study = TestUtils.create_study()
    arm = TestUtils.create_study_arm(
        study_uid=new_study.uid, name="Arm T", short_name="ArmT"
    )
    branch_arm = TestUtils.create_study_branch_arm(
        study_uid=new_study.uid,
        name="Branch T",
        short_name="BranchT",
        study_arm_uid=arm.arm_uid,
    )
    url = f"/studies/{new_study.uid}/study-cohorts"

    for cohort_type in ("GENERAL", "STUDY_BRANCHING"):
        response = api_client.post(
            url,
            json={
                "name": f"{cohort_type} C",
                "short_name": cohort_type[:2],
                "cohort_type": cohort_type,
                "arm_uids": [arm.arm_uid],
                "branch_arm_uids": [branch_arm.branch_arm_uid],
            },
        )
        assert_response_status_code(response, 201)
        assert response.json()["cohort_type"] == cohort_type


def test_study_branch_arm_can_link_to_any_cohort_type(api_client):
    new_study = TestUtils.create_study()
    arm = TestUtils.create_study_arm(
        study_uid=new_study.uid, name="Arm L", short_name="ArmL"
    )
    general_cohort = TestUtils.create_study_cohort(
        study_uid=new_study.uid, name="Gen", short_name="Gen"
    )

    response = api_client.post(
        f"/studies/{new_study.uid}/study-branch-arms",
        json={
            "name": "BA gen",
            "short_name": "BAG",
            "arm_uid": arm.arm_uid,
            "study_cohort_uid": general_cohort.cohort_uid,
        },
    )
    assert_response_status_code(response, 201)


def test_study_cohort_edit_keeps_population_links(api_client):
    new_study = TestUtils.create_study()
    response = api_client.post(
        f"/studies/{new_study.uid}/study-design-populations",
        json={"name": "Branching population", "population_type": "STUDY_BRANCHING"},
    )
    assert_response_status_code(response, 201)
    population_uid = response.json()["uid"]
    cohort = TestUtils.create_study_cohort(
        study_uid=new_study.uid,
        name="Linked cohort",
        short_name="LC",
        cohort_type=StudyCohortType.STUDY_BRANCHING,
        design_population_uid=population_uid,
    )

    response = api_client.patch(
        f"/studies/{new_study.uid}/study-cohorts/{cohort.cohort_uid}",
        json={"description": "Edited"},
    )
    assert_response_status_code(response, 200)
    assert response.json()["design_population"] == {
        "uid": population_uid,
        "name": "Branching population",
    }

    response = api_client.get(f"/studies/{new_study.uid}/study-cohorts")
    assert_response_status_code(response, 200)
    assert response.json()["items"][0]["design_population"] == {
        "uid": population_uid,
        "name": "Branching population",
    }

    response = api_client.get(
        f"/studies/{new_study.uid}/study-design-populations/{population_uid}"
    )
    assert_response_status_code(response, 200)
    assert response.json()["study_cohorts"] == [
        {"uid": cohort.cohort_uid, "name": cohort.name}
    ]
