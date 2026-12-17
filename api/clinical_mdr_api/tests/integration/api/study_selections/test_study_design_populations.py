"""
Tests for /studies/{study_uid}/study-design-populations endpoints
"""

# pylint: disable=unused-argument
# pylint: disable=redefined-outer-name
# pylint: disable=too-many-arguments

# pytest fixture functions have other fixture functions as arguments,
# which pylint interprets as unused arguments

import logging
from datetime import UTC, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient
from neomodel import db

from clinical_mdr_api.domains.study_selections.study_selection_cohort import (
    StudyCohortType,
)
from clinical_mdr_api.main import app
from clinical_mdr_api.models.projects.project import Project
from clinical_mdr_api.models.study_selections.study import Study
from clinical_mdr_api.tests.integration.utils.api import (
    inject_and_clear_db,
    inject_base_data,
)
from clinical_mdr_api.tests.integration.utils.factory_controlled_terminology import (
    get_catalogue_name_library_name,
)
from clinical_mdr_api.tests.integration.utils.utils import (
    TestUtils,
)
from clinical_mdr_api.tests.utils.checks import assert_response_status_code

log = logging.getLogger(__name__)

study: Study
project: Project
test_data_dict: dict[str, Any]
inclusion_criteria_template_uid: str
activity_instance_prerequisites: dict[str, Any]


@pytest.fixture(scope="module")
def api_client(test_data):
    """Create FastAPI test client
    using the database name set in the `test_data` fixture"""
    yield TestClient(app)


@pytest.fixture(scope="module")
def test_data():
    """Initialize test data"""
    db_name = "studydesignpopulationapi"
    inject_and_clear_db(db_name)

    global study, test_data_dict
    study, test_data_dict = inject_base_data()

    clinical_programme = TestUtils.create_clinical_programme(name="Test CP")
    global project
    project = TestUtils.create_project(
        name="Test project",
        project_number="1234",
        description="Base project",
        clinical_programme_uid=clinical_programme.uid,
    )

    ct_codelist = TestUtils.create_ct_codelist(
        sponsor_preferred_name="Criteria Type CL",
        catalogue_name="SDTM CT",
        submission_value="CRITRTP",
        extensible=True,
        approve=True,
    )
    ct_term_inclusion_criteria = TestUtils.create_ct_term(
        sponsor_preferred_name="INCLUSION CRITERIA",
        nci_preferred_name="Inclusion Criteria",
        catalogue_name="SDTM CT",
        codelist_uid=ct_codelist.codelist_uid,
        submission_value="Inclusion",
        effective_date=datetime(2020, 3, 25, tzinfo=UTC),
    )
    get_catalogue_name_library_name(use_test_utils=True)

    global inclusion_criteria_template_uid
    inclusion_criteria_template_uid = TestUtils.create_criteria_template(
        type_uid=ct_term_inclusion_criteria.term_uid
    ).uid

    global activity_instance_prerequisites
    activity_instance_prerequisites = (
        TestUtils.create_study_activity_instance_prerequisites(count=4)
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


def _create_population(api_client, study_uid: str, **overrides) -> dict[str, Any]:
    payload = {
        "group_id": "POP01",
        "name": "Full Analysis Set",
        "definition": "All randomised subjects",
        "notes": "Primary population",
    }
    payload.update(overrides)
    response = api_client.post(
        f"/studies/{study_uid}/study-design-populations",
        json=payload,
    )
    assert_response_status_code(response, 201)
    return response.json()


def test_study_design_population_create(api_client):
    new_study = TestUtils.create_study(project_number=project.project_number)

    res = _create_population(api_client, new_study.uid)
    assert res["uid"]
    assert res["group_id"] == "POP01"
    assert res["name"] == "Full Analysis Set"
    assert res["definition"] == "All randomised subjects"
    assert res["notes"] == "Primary population"


def test_study_design_population_get_all(api_client):
    new_study = TestUtils.create_study(project_number=project.project_number)
    created = _create_population(api_client, new_study.uid, group_id="POP-A")

    response = api_client.get(
        f"/studies/{new_study.uid}/study-design-populations",
    )
    assert_response_status_code(response, 200)
    res = response.json()
    assert res["total"] >= 0
    uids = [item["uid"] for item in res["items"]]
    assert created["uid"] in uids


def test_study_design_population_get_specific(api_client):
    new_study = TestUtils.create_study(project_number=project.project_number)
    created = _create_population(api_client, new_study.uid, group_id="POP-B")

    response = api_client.get(
        f"/studies/{new_study.uid}/study-design-populations/{created['uid']}",
    )
    assert_response_status_code(response, 200)
    res = response.json()
    assert res["uid"] == created["uid"]
    assert res["group_id"] == "POP-B"


def test_study_design_population_get_specific_not_found(api_client):
    new_study = TestUtils.create_study(project_number=project.project_number)

    response = api_client.get(
        f"/studies/{new_study.uid}/study-design-populations/NON_EXISTENT_UID",
    )
    assert_response_status_code(response, 404)


def test_study_design_population_get_specific_for_locked_study_version(api_client):
    """Both the list and single-item GET must be able to retrieve a population
    as it existed in a specific locked study version (finding: study_value_version
    parity with study-criteria's single-item GET)."""
    new_study = TestUtils.create_study(project_number=project.project_number)
    created = _create_population(api_client, new_study.uid, group_id="POP-V1")

    locked_version = TestUtils.lock_and_unlock_study(
        new_study.uid,
        reason_for_lock_term_uid=test_data_dict["reason_for_lock_terms"][0].term_uid,
        reason_for_unlock_term_uid=test_data_dict["reason_for_unlock_terms"][
            0
        ].term_uid,
    )

    response = api_client.patch(
        f"/studies/{new_study.uid}/study-design-populations/{created['uid']}",
        json={"group_id": "POP-V2"},
    )
    assert_response_status_code(response, 200)

    # Latest (draft) reflects the edit.
    response = api_client.get(
        f"/studies/{new_study.uid}/study-design-populations/{created['uid']}",
    )
    assert_response_status_code(response, 200)
    assert response.json()["group_id"] == "POP-V2"

    # The locked version snapshot still reflects the original value, both for
    # the single-item GET and the list GET.
    response = api_client.get(
        f"/studies/{new_study.uid}/study-design-populations/{created['uid']}"
        f"?study_value_version={locked_version}",
    )
    assert_response_status_code(response, 200)
    assert response.json()["group_id"] == "POP-V1"

    response = api_client.get(
        f"/studies/{new_study.uid}/study-design-populations"
        f"?study_value_version={locked_version}",
    )
    assert_response_status_code(response, 200)
    items_by_uid = {item["uid"]: item for item in response.json()["items"]}
    assert items_by_uid[created["uid"]]["group_id"] == "POP-V1"


def test_study_design_population_edit(api_client):
    new_study = TestUtils.create_study(project_number=project.project_number)
    created = _create_population(api_client, new_study.uid)

    response = api_client.patch(
        f"/studies/{new_study.uid}/study-design-populations/{created['uid']}",
        json={"name": "Updated name", "notes": "Updated notes"},
    )
    assert_response_status_code(response, 200)
    res = response.json()
    assert res["name"] == "Updated name"
    assert res["notes"] == "Updated notes"
    assert res["is_activity_instance_updated"] is False
    assert res["group_id"] == created["group_id"]
    assert res["definition"] == created["definition"]


def test_study_design_population_delete(api_client):
    new_study = TestUtils.create_study(project_number=project.project_number)
    created = _create_population(api_client, new_study.uid)

    response = api_client.delete(
        f"/studies/{new_study.uid}/study-design-populations/{created['uid']}",
    )
    assert_response_status_code(response, 204)

    response = api_client.get(
        f"/studies/{new_study.uid}/study-design-populations",
    )
    assert_response_status_code(response, 200)
    uids = [item["uid"] for item in response.json()["items"]]
    assert created["uid"] not in uids


def test_study_design_population_audit_trail(api_client):
    new_study = TestUtils.create_study(project_number=project.project_number)
    created = _create_population(api_client, new_study.uid)
    api_client.patch(
        f"/studies/{new_study.uid}/study-design-populations/{created['uid']}",
        json={"name": "Name v2"},
    )

    response = api_client.get(
        f"/studies/{new_study.uid}/study-design-populations/{created['uid']}/audit-trail",
    )
    assert_response_status_code(response, 200)
    item_history = response.json()
    assert len(item_history) >= 2
    assert all(entry["study_uid"] == new_study.uid for entry in item_history)

    response = api_client.get(
        f"/studies/{new_study.uid}/study-design-populations/audit-trail",
    )
    assert_response_status_code(response, 200)
    all_history = response.json()
    assert any(entry["uid"] == created["uid"] for entry in all_history)


def test_study_design_population_link_and_unlink_criteria(api_client):
    new_study = TestUtils.create_study(project_number=project.project_number)
    population = _create_population(api_client, new_study.uid, group_id="POP-LINK")
    criteria = TestUtils.create_study_criteria(
        study_uid=new_study.uid,
        criteria_template_uid=inclusion_criteria_template_uid,
    )

    response = api_client.patch(
        f"/studies/{new_study.uid}/study-criteria/{criteria.study_criteria_uid}/study-design-populations",
        json={"study_design_population_uids": [population["uid"]]},
    )
    assert_response_status_code(response, 200)
    assert population["uid"] in response.json()["study_design_population_uids"]

    population_url = (
        f"/studies/{new_study.uid}/study-design-populations/{population['uid']}"
    )
    response = api_client.get(population_url)
    assert_response_status_code(response, 200)
    assert [c["study_criteria_uid"] for c in response.json()["inclusion_criteria"]] == [
        criteria.study_criteria_uid
    ]
    assert response.json()["inclusion_criteria"][0]["name_plain"]
    assert response.json()["exclusion_criteria"] == []

    response = api_client.get(
        f"/studies/{new_study.uid}/study-design-populations?page_size=0"
    )
    assert_response_status_code(response, 200)
    assert len(response.json()["items"][0]["inclusion_criteria"]) == 1

    response = api_client.patch(
        f"/studies/{new_study.uid}/study-criteria/{criteria.study_criteria_uid}/study-design-populations",
        json={"study_design_population_uids": []},
    )
    assert_response_status_code(response, 200)
    assert response.json()["study_design_population_uids"] == []

    response = api_client.get(population_url)
    assert response.json()["inclusion_criteria"] == []


def test_study_design_population_delete_clears_criteria_link(api_client):
    """Regression: deleting a population must not leave a stale uid on a criterion."""
    new_study = TestUtils.create_study(project_number=project.project_number)
    population = _create_population(api_client, new_study.uid, group_id="POP-STALE")
    criteria = TestUtils.create_study_criteria(
        study_uid=new_study.uid,
        criteria_template_uid=inclusion_criteria_template_uid,
    )

    api_client.patch(
        f"/studies/{new_study.uid}/study-criteria/{criteria.study_criteria_uid}/study-design-populations",
        json={"study_design_population_uids": [population["uid"]]},
    )

    response = api_client.delete(
        f"/studies/{new_study.uid}/study-design-populations/{population['uid']}",
    )
    assert_response_status_code(response, 204)

    response = api_client.get(
        f"/studies/{new_study.uid}/study-criteria/{criteria.study_criteria_uid}",
    )
    assert_response_status_code(response, 200)
    assert population["uid"] not in response.json()["study_design_population_uids"]


def test_study_design_population_create_requires_at_least_one_field(api_client):
    """POST with an all-null / empty body must be rejected (finding #10)."""
    new_study = TestUtils.create_study(project_number=project.project_number)

    response = api_client.post(
        f"/studies/{new_study.uid}/study-design-populations",
        json={},
    )
    assert_response_status_code(response, 400)


def test_study_design_population_order_assigned_and_reindexed_on_delete(api_client):
    """Order is set sequentially on create and reindexed on delete (finding #8)."""
    new_study = TestUtils.create_study(project_number=project.project_number)

    first = _create_population(api_client, new_study.uid, group_id="POP-ORDER-1")
    second = _create_population(api_client, new_study.uid, group_id="POP-ORDER-2")
    third = _create_population(api_client, new_study.uid, group_id="POP-ORDER-3")

    response = api_client.get(f"/studies/{new_study.uid}/study-design-populations")
    assert_response_status_code(response, 200)
    items_by_uid = {item["uid"]: item for item in response.json()["items"]}
    assert items_by_uid[first["uid"]]["order"] == 1
    assert items_by_uid[second["uid"]]["order"] == 2
    assert items_by_uid[third["uid"]]["order"] == 3

    response = api_client.delete(
        f"/studies/{new_study.uid}/study-design-populations/{second['uid']}",
    )
    assert_response_status_code(response, 204)

    response = api_client.get(f"/studies/{new_study.uid}/study-design-populations")
    assert_response_status_code(response, 200)
    items_by_uid = {item["uid"]: item for item in response.json()["items"]}
    assert first["uid"] in items_by_uid
    assert second["uid"] not in items_by_uid
    assert items_by_uid[first["uid"]]["order"] == 1
    assert items_by_uid[third["uid"]]["order"] == 2


def test_study_design_population_reorder(api_client):
    """Explicitly moving a population to a new order shifts the others accordingly."""
    new_study = TestUtils.create_study(project_number=project.project_number)

    first = _create_population(api_client, new_study.uid, group_id="POP-REORDER-1")
    second = _create_population(api_client, new_study.uid, group_id="POP-REORDER-2")
    third = _create_population(api_client, new_study.uid, group_id="POP-REORDER-3")

    # Move the first population to the last position.
    response = api_client.patch(
        f"/studies/{new_study.uid}/study-design-populations/{first['uid']}/order",
        json={"new_order": 3},
    )
    assert_response_status_code(response, 200)
    assert response.json()["order"] == 3

    response = api_client.get(f"/studies/{new_study.uid}/study-design-populations")
    assert_response_status_code(response, 200)
    items_by_uid = {item["uid"]: item for item in response.json()["items"]}
    assert items_by_uid[second["uid"]]["order"] == 1
    assert items_by_uid[third["uid"]]["order"] == 2
    assert items_by_uid[first["uid"]]["order"] == 3

    # Move it back to the first position.
    response = api_client.patch(
        f"/studies/{new_study.uid}/study-design-populations/{first['uid']}/order",
        json={"new_order": 1},
    )
    assert_response_status_code(response, 200)
    assert response.json()["order"] == 1

    response = api_client.get(f"/studies/{new_study.uid}/study-design-populations")
    assert_response_status_code(response, 200)
    items_by_uid = {item["uid"]: item for item in response.json()["items"]}
    assert items_by_uid[first["uid"]]["order"] == 1
    assert items_by_uid[second["uid"]]["order"] == 2
    assert items_by_uid[third["uid"]]["order"] == 3


def test_study_design_population_reorder_out_of_range(api_client):
    """New order below 1 or above the total population count is rejected."""
    new_study = TestUtils.create_study(project_number=project.project_number)

    first = _create_population(api_client, new_study.uid, group_id="POP-RANGE-1")
    _create_population(api_client, new_study.uid, group_id="POP-RANGE-2")

    response = api_client.patch(
        f"/studies/{new_study.uid}/study-design-populations/{first['uid']}/order",
        json={"new_order": 0},
    )
    assert_response_status_code(response, 400)

    response = api_client.patch(
        f"/studies/{new_study.uid}/study-design-populations/{first['uid']}/order",
        json={"new_order": 5},
    )
    assert_response_status_code(response, 400)


def test_study_design_population_reorder_not_found(api_client):
    new_study = TestUtils.create_study(project_number=project.project_number)
    _create_population(api_client, new_study.uid, group_id="POP-NF-1")

    response = api_client.patch(
        f"/studies/{new_study.uid}/study-design-populations/StudyDesignPopulation_999999/order",
        json={"new_order": 1},
    )
    assert_response_status_code(response, 404)


def test_study_design_population_link_rejects_stale_uid(api_client):
    """Linking a criterion to a nonexistent population must raise, not silently drop (finding #2)."""
    new_study = TestUtils.create_study(project_number=project.project_number)
    criteria = TestUtils.create_study_criteria(
        study_uid=new_study.uid,
        criteria_template_uid=inclusion_criteria_template_uid,
    )

    response = api_client.patch(
        f"/studies/{new_study.uid}/study-criteria/{criteria.study_criteria_uid}/study-design-populations",
        json={"study_design_population_uids": ["StudyDesignPopulation_999999"]},
    )
    assert_response_status_code(response, 404)


def test_study_criteria_set_and_clear_identifier(api_client):
    """The criterion identifier can be set and cleared."""
    new_study = TestUtils.create_study(project_number=project.project_number)
    criteria = TestUtils.create_study_criteria(
        study_uid=new_study.uid,
        criteria_template_uid=inclusion_criteria_template_uid,
    )

    response = api_client.patch(
        f"/studies/{new_study.uid}/study-criteria/{criteria.study_criteria_uid}/identifier",
        json={"identifier": "IC-01"},
    )
    assert_response_status_code(response, 200)
    assert response.json()["identifier"] == "IC-01"

    response = api_client.get(
        f"/studies/{new_study.uid}/study-criteria/{criteria.study_criteria_uid}",
    )
    assert_response_status_code(response, 200)
    assert response.json()["identifier"] == "IC-01"

    response = api_client.patch(
        f"/studies/{new_study.uid}/study-criteria/{criteria.study_criteria_uid}/identifier",
        json={"identifier": None},
    )
    assert_response_status_code(response, 200)
    assert response.json()["identifier"] is None


def test_study_criteria_identifier_preserved_when_linking_population(api_client):
    """Regression: linking a population must not wipe the identifier and vice-versa."""
    new_study = TestUtils.create_study(project_number=project.project_number)
    population = _create_population(api_client, new_study.uid, group_id="POP-IDENT")
    criteria = TestUtils.create_study_criteria(
        study_uid=new_study.uid,
        criteria_template_uid=inclusion_criteria_template_uid,
    )

    api_client.patch(
        f"/studies/{new_study.uid}/study-criteria/{criteria.study_criteria_uid}/identifier",
        json={"identifier": "IC-42"},
    )

    response = api_client.patch(
        f"/studies/{new_study.uid}/study-criteria/{criteria.study_criteria_uid}/study-design-populations",
        json={"study_design_population_uids": [population["uid"]]},
    )
    assert_response_status_code(response, 200)
    assert response.json()["identifier"] == "IC-42"
    assert population["uid"] in response.json()["study_design_population_uids"]


def _patch_criteria_populations(api_client, study_uid, criteria_uid, population_uids):
    return api_client.patch(
        f"/studies/{study_uid}/study-criteria/{criteria_uid}/study-design-populations",
        json={"study_design_population_uids": population_uids},
    )


def test_study_design_population_type_defaults_to_general(api_client):
    new_study = TestUtils.create_study(project_number=project.project_number)
    res = _create_population(api_client, new_study.uid)
    assert res["population_type"] == "GENERAL"
    assert res["study_cohorts"] == []


def test_study_design_population_type_create_and_edit(api_client):
    new_study = TestUtils.create_study(project_number=project.project_number)
    res = _create_population(
        api_client, new_study.uid, population_type="STUDY_BRANCHING"
    )
    assert res["population_type"] == "STUDY_BRANCHING"

    # Omitting population_type on patch keeps the current value
    response = api_client.patch(
        f"/studies/{new_study.uid}/study-design-populations/{res['uid']}",
        json={"name": "Renamed"},
    )
    assert_response_status_code(response, 200)
    assert response.json()["population_type"] == "STUDY_BRANCHING"

    response = api_client.patch(
        f"/studies/{new_study.uid}/study-design-populations/{res['uid']}",
        json={"population_type": "GENERAL"},
    )
    assert_response_status_code(response, 200)
    assert response.json()["population_type"] == "GENERAL"


def test_study_design_population_type_invalid_value(api_client):
    new_study = TestUtils.create_study(project_number=project.project_number)
    response = api_client.post(
        f"/studies/{new_study.uid}/study-design-populations",
        json={"name": "Pop", "population_type": "General Study Design Population"},
    )
    assert_response_status_code(response, 400)


def test_study_cohort_link_design_population(api_client):
    new_study = TestUtils.create_study(project_number=project.project_number)
    population_1 = _create_population(
        api_client, new_study.uid, population_type="STUDY_BRANCHING"
    )
    population_2 = _create_population(
        api_client, new_study.uid, population_type="STUDY_BRANCHING", name="Other"
    )
    cohort = TestUtils.create_study_cohort(
        study_uid=new_study.uid,
        name="Cohort 1",
        short_name="C1",
        cohort_type=StudyCohortType.STUDY_BRANCHING,
        design_population_uid=population_1["uid"],
    )
    assert cohort.design_population.uid == population_1["uid"]
    cohort_url = f"/studies/{new_study.uid}/study-cohorts/{cohort.cohort_uid}"
    population_url = (
        f"/studies/{new_study.uid}/study-design-populations/{population_1['uid']}"
    )

    response = api_client.get(population_url)
    assert_response_status_code(response, 200)
    assert response.json()["study_cohorts"] == [
        {"uid": cohort.cohort_uid, "name": cohort.name}
    ]

    # Omitting design_population_uid keeps the link
    response = api_client.patch(cohort_url, json={"name": "Renamed"})
    assert_response_status_code(response, 200)
    assert response.json()["design_population"]["uid"] == population_1["uid"]

    # The link survives editing the population
    response = api_client.patch(population_url, json={"name": "Edited population"})
    assert_response_status_code(response, 200)
    assert response.json()["study_cohorts"] == [
        {"uid": cohort.cohort_uid, "name": "Renamed"}
    ]
    response = api_client.get(cohort_url)
    assert response.json()["design_population"]["uid"] == population_1["uid"]

    # Replace the link
    response = api_client.patch(
        cohort_url, json={"design_population_uid": population_2["uid"]}
    )
    assert_response_status_code(response, 200)
    assert response.json()["design_population"]["uid"] == population_2["uid"]
    response = api_client.get(population_url)
    assert response.json()["study_cohorts"] == []

    # Null clears the link
    response = api_client.patch(cohort_url, json={"design_population_uid": None})
    assert_response_status_code(response, 200)
    assert response.json()["design_population"] is None


def _create_response_terms(count: int, suffix: str = "") -> tuple[str, list[str]]:
    codelist = TestUtils.create_ct_codelist(
        name=f"Response CL{suffix}",
        sponsor_preferred_name=f"Response CL{suffix}",
        catalogue_name="SDTM CT",
        submission_value=f"RESPCL{suffix}",
        extensible=True,
        approve=True,
        codelist_type="Response",
    )
    term_uids = [
        TestUtils.create_ct_term(
            sponsor_preferred_name=f"Response{suffix} {idx}",
            nci_preferred_name=f"Response{suffix} {idx}",
            catalogue_name="SDTM CT",
            codelist_uid=codelist.codelist_uid,
            submission_value=f"RESP{suffix}{idx}",
        ).term_uid
        for idx in range(count)
    ]
    return codelist.codelist_uid, term_uids


def _attach_response_item(
    activity_instance_uid: str,
    codelist_uid: str,
    term_uids: list[str],
    codelist_only: bool = False,
) -> None:
    """Gives the activity instance an activity item whose class has the codelist
    as a valid codelist for items, with the given terms selected from it, or
    with only the codelist selected."""
    db.cypher_query(
        """
        MATCH (:ActivityInstanceRoot {uid: $activity_instance_uid})
            -[:LATEST_FINAL]->(aiv:ActivityInstanceValue)
        MATCH (cl:CTCodelistRoot {uid: $codelist_uid})
        MERGE (aic:ActivityItemClassRoot {uid: "ResponseItemClass"})
        MERGE (aic)-[:LATEST]->(:ActivityItemClassValue {name: "ResponseItemClass"})
        MERGE (aic)-[:HAS_VALID_CODELIST_FOR_ITEMS]->(cl)
        CREATE (item:ActivityItem {
            is_adam_param_specific: false,
            is_activity_instance_id_specific: false
        })
        CREATE (aic)-[:HAS_ACTIVITY_ITEM]->(item)
        CREATE (aiv)-[:CONTAINS_ACTIVITY_ITEM]->(item)
        FOREACH (_ IN CASE WHEN $codelist_only THEN [1] ELSE [] END |
            CREATE (item)-[:HAS_CODELIST]->(cl))
        WITH item, cl
        UNWIND $term_uids AS term_uid
        MATCH (term:CTTermRoot {uid: term_uid})
        CREATE (item)-[:HAS_CT_TERM]->(ctx:CTTermContext)
        CREATE (ctx)-[:HAS_SELECTED_TERM]->(term)
        CREATE (ctx)-[:HAS_SELECTED_CODELIST]->(cl)
        """,
        {
            "activity_instance_uid": activity_instance_uid,
            "codelist_uid": codelist_uid,
            "term_uids": term_uids,
            "codelist_only": codelist_only,
        },
    )


def test_study_cohort_data_response_value(api_client):
    new_study = TestUtils.create_study(project_number=project.project_number)
    instance_uids = activity_instance_prerequisites["activity_instance_uids"][:2]
    codelist_uid, term_uids = _create_response_terms(3)
    _attach_response_item(instance_uids[0], codelist_uid, term_uids[:2])

    population = _create_population(
        api_client,
        new_study.uid,
        population_type="STUDY_BRANCHING",
        activity_instance_uid=instance_uids[0],
    )
    population_url = (
        f"/studies/{new_study.uid}/study-design-populations/{population['uid']}"
    )

    # Only the terms of the activity items of the instance are selectable
    response = api_client.get(f"{population_url}/data-response-values")
    assert_response_status_code(response, 200)
    assert {term["term_uid"] for term in response.json()} == set(term_uids[:2])

    # An item selecting only the codelist offers all the terms of the codelist
    codelist_only_uid, codelist_only_terms = _create_response_terms(3, suffix="Only")
    _attach_response_item(instance_uids[1], codelist_only_uid, [], codelist_only=True)
    codelist_only_population = _create_population(
        api_client,
        new_study.uid,
        population_type="STUDY_BRANCHING",
        name="Codelist only",
        activity_instance_uid=instance_uids[1],
    )
    response = api_client.get(
        f"/studies/{new_study.uid}/study-design-populations/"
        f"{codelist_only_population['uid']}/data-response-values"
    )
    assert_response_status_code(response, 200)
    assert {term["term_uid"] for term in response.json()} == set(codelist_only_terms)

    # A population without activity instance offers no terms
    no_instance = _create_population(
        api_client, new_study.uid, population_type="STUDY_BRANCHING", name="No SAI"
    )
    response = api_client.get(
        f"/studies/{new_study.uid}/study-design-populations/{no_instance['uid']}"
        "/data-response-values"
    )
    assert_response_status_code(response, 200)
    assert response.json() == []

    # The value requires a population, and must be one of its selectable terms
    cohorts_url = f"/studies/{new_study.uid}/study-cohorts"
    response = api_client.post(
        cohorts_url,
        json={
            "name": "C0",
            "short_name": "C0",
            "data_response_value_uid": term_uids[0],
        },
    )
    assert_response_status_code(response, 400)
    for invalid_population_uid, term_uid in (
        (population["uid"], term_uids[2]),
        (no_instance["uid"], term_uids[0]),
    ):
        response = api_client.post(
            cohorts_url,
            json={
                "name": "C0",
                "short_name": "C0",
                "cohort_type": "STUDY_BRANCHING",
                "design_population_uid": invalid_population_uid,
                "data_response_value_uid": term_uid,
            },
        )
        assert_response_status_code(response, 400)

    cohort = TestUtils.create_study_cohort(
        study_uid=new_study.uid,
        name="Cohort 1",
        short_name="C1",
        cohort_type=StudyCohortType.STUDY_BRANCHING,
        design_population_uid=population["uid"],
        data_response_value_uid=term_uids[0],
    )
    assert cohort.data_response_value_uid == term_uids[0]
    assert cohort.data_response_value_name
    cohort_url = f"{cohorts_url}/{cohort.cohort_uid}"

    response = api_client.get(cohort_url)
    assert_response_status_code(response, 200)
    assert response.json()["data_response_value_uid"] == term_uids[0]
    assert response.json()["data_response_value_name"]

    # Omitting the value keeps it, also when the cohort is edited
    response = api_client.patch(cohort_url, json={"name": "Renamed"})
    assert_response_status_code(response, 200)
    assert response.json()["data_response_value_uid"] == term_uids[0]

    response = api_client.patch(
        cohort_url, json={"data_response_value_uid": term_uids[1]}
    )
    assert_response_status_code(response, 200)
    assert response.json()["data_response_value_uid"] == term_uids[1]

    # Removing the population while the value is set is rejected
    response = api_client.patch(cohort_url, json={"design_population_uid": None})
    assert_response_status_code(response, 400)

    # Changing to an instance without the term is rejected unless confirmed
    response = api_client.patch(
        population_url, json={"activity_instance_uid": instance_uids[1]}
    )
    assert_response_status_code(response, 400)

    response = api_client.get(
        f"{population_url}/data-response-value-conflicts",
        params={"activity_instance_uid": instance_uids[1]},
    )
    assert_response_status_code(response, 200)
    assert [c["cohort_uid"] for c in response.json()] == [cohort.cohort_uid]

    response = api_client.get(
        f"{population_url}/data-response-value-conflicts",
        params={"activity_instance_uid": instance_uids[0]},
    )
    assert_response_status_code(response, 200)
    assert response.json() == []

    # Confirming clears the value of the linked cohorts
    response = api_client.patch(
        population_url,
        params={"clear_data_response_values": True},
        json={"activity_instance_uid": instance_uids[1]},
    )
    assert_response_status_code(response, 200)
    assert response.json()["activity_instance"]["uid"] == instance_uids[1]
    response = api_client.get(cohort_url)
    assert_response_status_code(response, 200)
    assert response.json()["data_response_value_uid"] is None
    assert response.json()["design_population"]["uid"] == population["uid"]


def test_deleting_population_clears_data_response_value_of_cohorts(api_client):
    new_study = TestUtils.create_study(project_number=project.project_number)
    instance_uid = activity_instance_prerequisites["activity_instance_uids"][0]
    codelist_uid, term_uids = _create_response_terms(1, suffix="DEL")
    _attach_response_item(instance_uid, codelist_uid, term_uids)
    population = _create_population(
        api_client,
        new_study.uid,
        population_type="STUDY_BRANCHING",
        activity_instance_uid=instance_uid,
    )
    cohort = TestUtils.create_study_cohort(
        study_uid=new_study.uid,
        name="Cohort Del",
        short_name="CDel",
        cohort_type=StudyCohortType.STUDY_BRANCHING,
        design_population_uid=population["uid"],
        data_response_value_uid=term_uids[0],
    )
    response = api_client.delete(
        f"/studies/{new_study.uid}/study-design-populations/{population['uid']}"
    )
    assert_response_status_code(response, 204)

    rows, _ = db.cypher_query(
        "MATCH (:StudyRoot {uid: $study_uid})-[:LATEST]->(:StudyValue)"
        "-[:HAS_STUDY_COHORT]->(c:StudyCohort {uid: $uid}) "
        "RETURN size([(c)-[:HAS_DATA_RESPONSE_VALUE]->(x) | x]), "
        "size([(c)-[:STUDY_COHORT_HAS_DESIGN_POPULATION]->(p) | p])",
        {"uid": cohort.cohort_uid, "study_uid": new_study.uid},
    )
    assert rows[0] == [0, 0]


def test_changing_factor_instance_requires_confirmation_to_clear_level_values(
    api_client,
):
    new_study = TestUtils.create_study(project_number=project.project_number)
    instance_uid, other_uid = activity_instance_prerequisites["activity_instance_uids"][
        1:3
    ]
    codelist_uid, term_uids = _create_response_terms(1, suffix="CHG")
    _attach_response_item(instance_uid, codelist_uid, term_uids)

    for kind in ("subgroup", "stratification"):
        response = api_client.post(
            f"/studies/{new_study.uid}/study-{kind}-factors",
            json={
                "name": "Factor",
                "short_name": "F",
                "activity_instance_uid": instance_uid,
            },
        )
        assert_response_status_code(response, 201)
        factor_url = (
            f"/studies/{new_study.uid}/study-{kind}-factors/"
            f"{response.json()[f'{kind}_factor_uid']}"
        )
        response = api_client.post(
            f"/studies/{new_study.uid}/study-{kind}-levels",
            json={
                "name": "Level",
                "short_name": "L",
                f"{kind}_factor_uid": response.json()[f"{kind}_factor_uid"],
                "data_response_value_uid": term_uids[0],
            },
        )
        assert_response_status_code(response, 201)
        level_url = (
            f"/studies/{new_study.uid}/study-{kind}-levels/"
            f"{response.json()[f'{kind}_level_uid']}"
        )

        response = api_client.get(
            f"{factor_url}/data-response-value-conflicts",
            params={"activity_instance_uid": other_uid},
        )
        assert_response_status_code(response, 200)
        assert [item["selection_name"] for item in response.json()] == ["Level"]
        response = api_client.get(
            f"{factor_url}/data-response-value-conflicts",
            params={"activity_instance_uid": instance_uid},
        )
        assert response.json() == []

        response = api_client.patch(
            factor_url, json={"activity_instance_uid": other_uid}
        )
        assert_response_status_code(response, 400)
        assert "clear_data_response_values" in response.json()["message"]
        assert (
            api_client.get(level_url).json()["data_response_value_uid"] == term_uids[0]
        )

        response = api_client.patch(
            factor_url,
            json={"activity_instance_uid": other_uid},
            params={"clear_data_response_values": True},
        )
        assert_response_status_code(response, 200)
        assert api_client.get(level_url).json()["data_response_value_uid"] is None


def test_study_cohort_design_population_link_rejected_for_general(api_client):
    new_study = TestUtils.create_study(project_number=project.project_number)
    general = _create_population(api_client, new_study.uid)
    response = api_client.post(
        f"/studies/{new_study.uid}/study-cohorts",
        json={
            "name": "Cohort G",
            "short_name": "CG",
            "code": "CG",
            "design_population_uid": general["uid"],
        },
    )
    assert_response_status_code(response, 400)
    assert "Only a Study Branching Cohort" in response.json()["message"]


def test_study_branching_cohort_rejected_for_general_population(api_client):
    new_study = TestUtils.create_study(project_number=project.project_number)
    general = _create_population(api_client, new_study.uid)
    response = api_client.post(
        f"/studies/{new_study.uid}/study-cohorts",
        json={
            "name": "Cohort B",
            "short_name": "CB",
            "code": "CB",
            "cohort_type": "STUDY_BRANCHING",
            "design_population_uid": general["uid"],
        },
    )
    assert_response_status_code(response, 400)
    assert "Only a Study Branching Design Population" in response.json()["message"]


def test_general_cohort_rejected_for_study_branching_population(api_client):
    new_study = TestUtils.create_study(project_number=project.project_number)
    population = _create_population(
        api_client, new_study.uid, population_type="STUDY_BRANCHING"
    )
    response = api_client.post(
        f"/studies/{new_study.uid}/study-cohorts",
        json={
            "name": "Cohort GB",
            "short_name": "CGB",
            "code": "CGB",
            "cohort_type": "GENERAL",
            "design_population_uid": population["uid"],
        },
    )
    assert_response_status_code(response, 400)
    assert "Only a Study Branching Cohort" in response.json()["message"]


def test_study_cohort_design_population_link_unknown_population(api_client):
    new_study = TestUtils.create_study(project_number=project.project_number)
    response = api_client.post(
        f"/studies/{new_study.uid}/study-cohorts",
        json={
            "name": "Cohort U",
            "short_name": "CU",
            "code": "CU",
            "cohort_type": "STUDY_BRANCHING",
            "design_population_uid": "StudyDesignPopulation_999999",
        },
    )
    assert_response_status_code(response, 404)


def test_study_design_population_cohort_link_dropped_when_population_deleted(
    api_client,
):
    new_study = TestUtils.create_study(project_number=project.project_number)
    population = _create_population(
        api_client, new_study.uid, population_type="STUDY_BRANCHING"
    )
    cohort = TestUtils.create_study_cohort(
        study_uid=new_study.uid,
        name="Cohort D",
        short_name="CD",
        cohort_type=StudyCohortType.STUDY_BRANCHING,
        design_population_uid=population["uid"],
    )
    response = api_client.delete(
        f"/studies/{new_study.uid}/study-design-populations/{population['uid']}"
    )
    assert_response_status_code(response, 204)

    response = api_client.get(
        f"/studies/{new_study.uid}/study-cohorts/{cohort.cohort_uid}"
    )
    assert_response_status_code(response, 200)
    assert response.json()["design_population"] is None


def test_study_design_population_type_locked_while_linked_to_cohort(api_client):
    new_study = TestUtils.create_study(project_number=project.project_number)
    population = _create_population(
        api_client, new_study.uid, population_type="STUDY_BRANCHING"
    )
    TestUtils.create_study_cohort(
        study_uid=new_study.uid,
        name="Cohort L",
        short_name="CL",
        cohort_type=StudyCohortType.STUDY_BRANCHING,
        design_population_uid=population["uid"],
    )
    response = api_client.patch(
        f"/studies/{new_study.uid}/study-design-populations/{population['uid']}",
        json={"population_type": "GENERAL"},
    )
    assert_response_status_code(response, 400)


def test_study_design_population_defaults_to_no_activity_instance(api_client):
    new_study = TestUtils.create_study(project_number=project.project_number)
    population = _create_population(api_client, new_study.uid)
    assert population["activity_instance"] is None


def test_study_design_population_link_activity_instance(api_client):
    new_study = TestUtils.create_study(project_number=project.project_number)
    instance_uids = activity_instance_prerequisites["activity_instance_uids"][:2]
    assert len(instance_uids) == 2

    population = _create_population(
        api_client,
        new_study.uid,
        activity_instance_uid=instance_uids[0],
    )
    assert population["activity_instance"]["uid"] == instance_uids[0]
    first_name = population["activity_instance"]["name"]
    assert first_name

    url = f"/studies/{new_study.uid}/study-design-populations/{population['uid']}"

    # The link and the instance name are returned when reading the population back
    response = api_client.get(url)
    assert_response_status_code(response, 200)
    assert response.json()["activity_instance"]["uid"] == instance_uids[0]
    assert response.json()["activity_instance"]["name"] == first_name
    assert response.json()["study_cohorts"] == []
    assert response.json()["inclusion_criteria"] == []
    assert response.json()["exclusion_criteria"] == []

    # Omitting activity_instance_uid keeps the link
    response = api_client.patch(url, json={"name": "Renamed"})
    assert_response_status_code(response, 200)
    assert response.json()["activity_instance"]["uid"] == instance_uids[0]

    # Replace the link
    response = api_client.patch(url, json={"activity_instance_uid": instance_uids[1]})
    assert_response_status_code(response, 200)
    assert response.json()["activity_instance"]["uid"] == instance_uids[1]
    assert response.json()["activity_instance"]["name"]

    # Editing other fields does not wipe the activity instance link
    response = api_client.patch(url, json={"notes": "Edited"})
    assert_response_status_code(response, 200)
    assert response.json()["activity_instance"]["uid"] == instance_uids[1]

    # Null clears the link
    response = api_client.patch(url, json={"activity_instance_uid": None})
    assert_response_status_code(response, 200)
    assert response.json()["activity_instance"] is None


def test_study_design_population_activity_instance_must_be_categoric_findings(
    api_client,
):
    new_study = TestUtils.create_study(project_number=project.project_number)
    instance_uids = [
        activity_instance_prerequisites["other_class_activity_instance_uid"]
    ]
    response = api_client.post(
        f"/studies/{new_study.uid}/study-design-populations",
        json={"name": "Pop", "activity_instance_uid": instance_uids[0]},
    )
    assert_response_status_code(response, 400)
    assert "CategoricFindings" in response.json()["message"]

    population = _create_population(api_client, new_study.uid)
    response = api_client.patch(
        f"/studies/{new_study.uid}/study-design-populations/{population['uid']}",
        json={"activity_instance_uid": instance_uids[0]},
    )
    assert_response_status_code(response, 400)


def test_study_design_population_activity_instance_link_unknown_uid(api_client):
    new_study = TestUtils.create_study(project_number=project.project_number)
    response = api_client.post(
        f"/studies/{new_study.uid}/study-design-populations",
        json={
            "name": "Pop with unknown instance",
            "activity_instance_uid": "ActivityInstance_999999",
        },
    )
    assert_response_status_code(response, 404)
    assert "ActivityInstance_999999" in response.json()["message"]

    population = _create_population(api_client, new_study.uid)
    response = api_client.patch(
        f"/studies/{new_study.uid}/study-design-populations/{population['uid']}",
        json={"activity_instance_uid": "ActivityInstance_999999"},
    )
    assert_response_status_code(response, 404)


def test_study_criteria_can_link_only_general_populations(api_client):
    new_study = TestUtils.create_study(project_number=project.project_number)
    criteria = TestUtils.create_study_criteria(
        study_uid=new_study.uid,
        criteria_template_uid=inclusion_criteria_template_uid,
    )
    general_1 = _create_population(api_client, new_study.uid, group_id="G1")
    general_2 = _create_population(api_client, new_study.uid, group_id="G2")
    branching = _create_population(
        api_client, new_study.uid, group_id="B1", population_type="STUDY_BRANCHING"
    )

    # Many-to-many between criteria and general populations
    response = _patch_criteria_populations(
        api_client,
        new_study.uid,
        criteria.study_criteria_uid,
        [general_1["uid"], general_2["uid"]],
    )
    assert_response_status_code(response, 200)
    assert sorted(response.json()["study_design_population_uids"]) == sorted(
        [general_1["uid"], general_2["uid"]]
    )

    other_criteria = TestUtils.create_study_criteria(
        study_uid=new_study.uid,
        criteria_template_uid=inclusion_criteria_template_uid,
    )
    response = _patch_criteria_populations(
        api_client, new_study.uid, other_criteria.study_criteria_uid, [general_1["uid"]]
    )
    assert_response_status_code(response, 200)

    # Branching populations are rejected
    response = _patch_criteria_populations(
        api_client,
        new_study.uid,
        criteria.study_criteria_uid,
        [general_1["uid"], branching["uid"]],
    )
    assert_response_status_code(response, 400)


def _publish_new_instance_version(api_client, instance_uid: str) -> None:
    instance_url = f"/concepts/activities/activity-instances/{instance_uid}"
    response = api_client.post(f"{instance_url}/attributes/versions")
    assert_response_status_code(response, 201)
    response = api_client.patch(
        f"{instance_url}/attributes",
        json={
            "definition": "definition changed for the update flag test",
            "change_description": "Update flag test",
        },
    )
    assert_response_status_code(response, 200)
    response = api_client.post(f"{instance_url}/attributes/approvals")
    assert_response_status_code(response, 201)


def test_activity_instance_updated_flag_and_refresh(api_client):
    new_study = TestUtils.create_study(project_number=project.project_number)
    instance_uid = activity_instance_prerequisites["activity_instance_uids"][2]

    population = _create_population(
        api_client, new_study.uid, activity_instance_uid=instance_uid
    )
    factor_urls = []
    level_urls = []
    level_inputs = []
    for factor_type in ("subgroup", "stratification"):
        response = api_client.post(
            f"/studies/{new_study.uid}/study-{factor_type}-factors",
            json={
                "name": f"{factor_type} factor",
                "short_name": f"{factor_type[:3]}",
                "activity_instance_uid": instance_uid,
            },
        )
        assert_response_status_code(response, 201)
        factor_uid = response.json()[f"{factor_type}_factor_uid"]
        factor_urls.append(
            f"/studies/{new_study.uid}/study-{factor_type}-factors/{factor_uid}"
        )
        level_input = {
            "name": f"{factor_type} level",
            "short_name": "lvl",
            f"{factor_type}_factor_uid": factor_uid,
        }
        response = api_client.post(
            f"/studies/{new_study.uid}/study-{factor_type}-levels", json=level_input
        )
        assert_response_status_code(response, 201)
        level_urls.append(
            f"/studies/{new_study.uid}/study-{factor_type}-levels/"
            f"{response.json()[f'{factor_type}_level_uid']}"
        )
        level_inputs.append(
            (f"/studies/{new_study.uid}/study-{factor_type}-levels", level_input)
        )
    population_url = (
        f"/studies/{new_study.uid}/study-design-populations/{population['uid']}"
    )
    all_urls = [population_url, *factor_urls]

    def assert_flags(expected: bool):
        for url in all_urls:
            response = api_client.get(url)
            assert_response_status_code(response, 200)
            assert response.json()["is_activity_instance_updated"] is expected

    assert_flags(False)
    for url in factor_urls:
        assert api_client.get(url).json()["activity_instance_name"]

    # A new Final version of the activity instance makes the pinned one stale
    _publish_new_instance_version(api_client, instance_uid)
    assert_flags(True)

    # Editing anything but the instance link is rejected until it is updated
    for url in all_urls:
        response = api_client.patch(url, json={"name": "renamed while stale"})
        assert_response_status_code(response, 400)
        assert "newer version" in response.json()["message"]
    assert_flags(True)

    # Neither can the levels of a stale factor be added or edited
    for url in level_urls:
        response = api_client.patch(url, json={"name": "renamed while stale"})
        assert_response_status_code(response, 400)
    for url, level_input in level_inputs:
        response = api_client.post(url, json={**level_input, "name": "another"})
        assert_response_status_code(response, 400)

    # Re-submitting the same instance re-links the selection to the latest version
    for url in all_urls:
        response = api_client.patch(url, json={"activity_instance_uid": instance_uid})
        assert_response_status_code(response, 200)
    assert_flags(False)
    for url in level_urls:
        response = api_client.patch(url, json={"name": "renamed after update"})
        assert_response_status_code(response, 200)


def test_accepting_new_instance_version_clears_unoffered_data_response_values(
    api_client,
):
    new_study = TestUtils.create_study(project_number=project.project_number)
    instance_uid = activity_instance_prerequisites["activity_instance_uids"][3]
    codelist_uid, term_uids = _create_response_terms(2, suffix="ACC")
    _attach_response_item(instance_uid, codelist_uid, term_uids)

    population = _create_population(
        api_client,
        new_study.uid,
        population_type="STUDY_BRANCHING",
        activity_instance_uid=instance_uid,
    )
    population_url = (
        f"/studies/{new_study.uid}/study-design-populations/{population['uid']}"
    )
    cohort_uids = [
        TestUtils.create_study_cohort(
            study_uid=new_study.uid,
            name=f"Cohort {idx}",
            short_name=f"C{idx}",
            cohort_type=StudyCohortType.STUDY_BRANCHING,
            design_population_uid=population["uid"],
            data_response_value_uid=term_uid,
        ).cohort_uid
        for idx, term_uid in enumerate(term_uids)
    ]

    response = api_client.post(
        f"/studies/{new_study.uid}/study-subgroup-factors",
        json={
            "name": "Factor",
            "short_name": "F",
            "activity_instance_uid": instance_uid,
        },
    )
    assert_response_status_code(response, 201)
    factor_uid = response.json()["subgroup_factor_uid"]
    level_urls = []
    for idx, term_uid in enumerate(term_uids):
        response = api_client.post(
            f"/studies/{new_study.uid}/study-subgroup-levels",
            json={
                "name": f"Level {idx}",
                "short_name": f"L{idx}",
                "subgroup_factor_uid": factor_uid,
                "data_response_value_uid": term_uid,
            },
        )
        assert_response_status_code(response, 201)
        level_urls.append(
            f"/studies/{new_study.uid}/study-subgroup-levels/"
            f"{response.json()['subgroup_level_uid']}"
        )

    # The new version only offers the first term. The hand-made items would
    # make the instance versioning endpoints fail, so they are removed first.
    db.cypher_query(
        """
        MATCH (:ActivityInstanceRoot {uid: $uid})-[:LATEST_FINAL]->(:ActivityInstanceValue)
            -[:CONTAINS_ACTIVITY_ITEM]->(item:ActivityItem)
        DETACH DELETE item
        """,
        {"uid": instance_uid},
    )
    _publish_new_instance_version(api_client, instance_uid)
    _attach_response_item(instance_uid, codelist_uid, term_uids[:1])

    # The cohorts of the stale population cannot be edited until it is updated
    cohort_url = f"/studies/{new_study.uid}/study-cohorts/{cohort_uids[0]}"
    assert api_client.get(cohort_url).json()["is_design_population_updated"] is True
    response = api_client.patch(
        cohort_url,
        json={"name": "renamed while stale"},
    )
    assert_response_status_code(response, 400)
    assert "newer version" in response.json()["message"]

    response = api_client.patch(
        f"/studies/{new_study.uid}/study-subgroup-factors/{factor_uid}",
        json={"activity_instance_uid": instance_uid},
    )
    assert_response_status_code(response, 200)
    values = [
        api_client.get(url).json()["data_response_value_uid"] for url in level_urls
    ]
    assert values == [term_uids[0], None]

    response = api_client.patch(
        population_url, json={"activity_instance_uid": instance_uid}
    )
    assert_response_status_code(response, 200)
    values = [
        api_client.get(f"/studies/{new_study.uid}/study-cohorts/{uid}").json()[
            "data_response_value_uid"
        ]
        for uid in cohort_uids
    ]
    assert values == [term_uids[0], None]
    assert api_client.get(cohort_url).json()["is_design_population_updated"] is False
