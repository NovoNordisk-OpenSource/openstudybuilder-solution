"""
Tests for the search of the listings of the Activities library: activities, activity instances (classic and
full-text search on the name), activity groups, subgroups and item classes (classic search only).
Requires Neo4j 2026.09+ (Cypher 25 SEARCH clause).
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

log = logging.getLogger(__name__)

ACTIVITIES = "/concepts/activities/activities"
INSTANCES = "/concepts/activities/activity-instances"
GROUPS = "/concepts/activities/activity-groups"
SUBGROUPS = "/concepts/activities/activity-sub-groups"
ITEM_CLASSES = "/activity-item-classes"


def create_indexes():
    for name, label in (
        ("activity_fulltext_index", "ActivityValue"),
        ("activity_instance_fulltext_index", "ActivityInstanceValue"),
    ):
        db.cypher_query(f"""
            CREATE FULLTEXT INDEX {name} IF NOT EXISTS
            FOR (n:{label}) ON EACH [n.name]
            OPTIONS {{indexConfig: {{`fulltext.analyzer`: 'classic'}}}}
            """)
    db.cypher_query("CALL db.awaitIndexes(300)")


@pytest.fixture(scope="module")
def api_client(test_data):
    yield TestClient(app)


@pytest.fixture(scope="module")
def test_data():
    inject_and_clear_db("activity-search-modes.api")
    inject_base_data()
    create_indexes()

    cardio = TestUtils.create_activity_group(
        name="Cardiovascular", definition="The heart and the vessels"
    )
    neuro = TestUtils.create_activity_group(name="Neurology")
    pressure = TestUtils.create_activity_subgroup(
        name="Blood pressure", definition="Pulse and tension"
    )
    cognition = TestUtils.create_activity_subgroup(name="Cognition")

    activities = {}
    for name, abbreviation, definition, group, subgroup in (
        (
            "Systolic blood pressure",
            "SBP",
            "Pressure when the heart beats",
            cardio,
            pressure,
        ),
        (
            "Diastolic blood pressure",
            "DBP",
            "Pressure between two heart beats",
            cardio,
            pressure,
        ),
        (
            "Alzheimer's disease assessment",
            "ADA",
            "Assessment of memory",
            neuro,
            cognition,
        ),
    ):
        activities[name] = TestUtils.create_activity(
            name=name,
            abbreviation=abbreviation,
            definition=definition,
            activity_groups=[group.uid],
            activity_subgroups=[subgroup.uid],
        )

    findings = TestUtils.create_activity_instance_class(name="Findings class")
    other_class = TestUtils.create_activity_instance_class(name="Events class")
    for name, topic_code, instance_class, activity, group, subgroup in (
        (
            "Systolic blood pressure measurement",
            "SYSBP",
            findings,
            "Systolic blood pressure",
            cardio,
            pressure,
        ),
        (
            "Diastolic blood pressure measurement",
            "DIABP",
            findings,
            "Diastolic blood pressure",
            cardio,
            pressure,
        ),
        (
            "Alzheimer's disease questionnaire",
            "ADQ",
            other_class,
            "Alzheimer's disease assessment",
            neuro,
            cognition,
        ),
    ):
        TestUtils.create_activity_instance(
            activity_instance_class_uid=instance_class.uid,
            name=name,
            name_sentence_case=name,
            topic_code=topic_code,
            activities=[activities[activity].uid],
            activity_groups=[group.uid],
            activity_subgroups=[subgroup.uid],
        )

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
    for order, (name, label) in enumerate(
        (("Test code", "TESTCD"), ("Result value", "RESULT")), start=1
    ):
        TestUtils.create_activity_item_class(
            name=name,
            label=label,
            order=order,
            activity_instance_classes=[
                {
                    "uid": findings.uid,
                    "mandatory": True,
                    "is_adam_param_specific_enabled": False,
                    "is_additional_optional": False,
                    "is_default_linked": False,
                }
            ],
            role_uid=role_term.term_uid,
            data_type_uid=data_type_term.term_uid,
        )
    db.cypher_query("CALL db.awaitIndexes(300)")


def get(api_client, url, expected_status=200, **params):
    response = api_client.get(url, params=params)
    assert_response_status_code(response, expected_status)
    return response.json()


def names(body):
    return [item["name"] for item in body["items"]]


# ---------------------------------------------------------------------------
# Listings with classic search only: groups, subgroups, item classes
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("url", "search", "expected", "opt_in", "opt_in_search", "opt_in_expected"),
    [
        (GROUPS, "cardio", "Cardiovascular", "definition", "vessels", "Cardiovascular"),
        (
            SUBGROUPS,
            "pressure",
            "Blood pressure",
            "definition",
            "tension",
            "Blood pressure",
        ),
        (ITEM_CLASSES, "test", "Test code", "label", "TESTCD", "Test code"),
    ],
)
def test_classic_search_of_the_listings_without_fulltext(
    api_client, url, search, expected, opt_in, opt_in_search, opt_in_expected
):
    assert names(get(api_client, url, search=search)) == [expected]
    body = get(api_client, url, search=opt_in_search, search_fields=opt_in)
    if opt_in_expected:
        assert names(body) == [opt_in_expected]
    # The opt-in field is not searched by default
    assert get(api_client, url, search=opt_in_search)["items"] == []


@pytest.mark.parametrize("url", [GROUPS, SUBGROUPS, ITEM_CLASSES])
@pytest.mark.parametrize("mode", ["fulltext", "semantic"])
def test_ranked_modes_are_not_supported_by_the_classic_listings(api_client, url, mode):
    body = get(api_client, url, expected_status=400, search="a", search_mode=mode)
    assert mode in body["message"]


def test_word_search_of_groups(api_client):
    assert get(api_client, GROUPS, search="cardio", search_mode="word")["items"] == []
    body = get(api_client, GROUPS, search="cardiovascular", search_mode="word")
    assert names(body) == ["Cardiovascular"]


# ---------------------------------------------------------------------------
# Activities
# ---------------------------------------------------------------------------


def test_activities_contains_searches_the_name_by_default(api_client):
    body = get(api_client, ACTIVITIES, search="blood pressure")
    assert set(names(body)) == {"Systolic blood pressure", "Diastolic blood pressure"}
    assert all("score" not in item for item in body["items"])
    assert get(api_client, ACTIVITIES, search="heart beats")["items"] == []


def test_activities_contains_searches_the_requested_fields(api_client):
    body = get(api_client, ACTIVITIES, search="heart", search_fields="definition")
    assert set(names(body)) == {"Systolic blood pressure", "Diastolic blood pressure"}
    body = get(api_client, ACTIVITIES, search="DBP", search_fields="abbreviation")
    assert names(body) == ["Diastolic blood pressure"]
    body = get(api_client, ACTIVITIES, search="memory", search_fields="name,definition")
    assert names(body) == ["Alzheimer's disease assessment"]


def test_activities_word_matches_whole_words_only(api_client):
    assert (
        get(api_client, ACTIVITIES, search="press", search_mode="word")["items"] == []
    )
    body = get(api_client, ACTIVITIES, search="pressure", search_mode="word")
    assert len(body["items"]) == 2


def test_activities_fulltext_tolerates_typos_and_possessives(api_client):
    for text in ("Alzeimer", "Alzheimers disease", "alzhei"):
        body = get(api_client, ACTIVITIES, search=text, search_mode="fulltext")
        assert names(body) == ["Alzheimer's disease assessment"], text


def test_activities_fulltext_orders_by_score_and_returns_it(api_client):
    body = get(
        api_client, ACTIVITIES, search="systolic pressure", search_mode="fulltext"
    )
    scores = [item["score"] for item in body["items"]]
    assert scores
    assert scores == sorted(scores, reverse=True)
    assert names(body)[0] == "Systolic blood pressure"


def test_activities_fulltext_only_searches_the_name(api_client):
    body = get(
        api_client,
        ACTIVITIES,
        expected_status=400,
        search="heart",
        search_mode="fulltext",
        search_fields="definition",
    )
    assert "definition" in body["message"]


def test_activities_semantic_is_not_supported(api_client):
    body = get(
        api_client,
        ACTIVITIES,
        expected_status=400,
        search="heart",
        search_mode="semantic",
    )
    assert "semantic" in body["message"]


@pytest.mark.parametrize("mode", ["contains", "fulltext"])
def test_activities_search_is_anded_with_the_filters_and_the_scope(api_client, mode):
    body = get(
        api_client,
        ACTIVITIES,
        search="pressure",
        search_mode=mode,
        filters=json.dumps({"abbreviation": {"v": ["SBP"]}}),
    )
    assert names(body) == ["Systolic blood pressure"]
    body = get(
        api_client,
        ACTIVITIES,
        search="pressure",
        search_mode=mode,
        **{"activity_group_names[]": ["Neurology"]},
    )
    assert body["items"] == []


def test_activities_search_with_pagination_and_total_count(api_client):
    for mode in ("contains", "fulltext"):
        body = get(
            api_client,
            ACTIVITIES,
            search="pressure",
            search_mode=mode,
            page_size=1,
            page_number=2,
            total_count=True,
        )
        assert len(body["items"]) == 1
        assert body["total"] == 2


def test_activities_explicit_sorting_overrides_the_score(api_client):
    body = get(
        api_client,
        ACTIVITIES,
        search="blood pressure",
        search_mode="fulltext",
        sort_by=json.dumps({"name": False}),
    )
    # Descending
    assert names(body) == ["Systolic blood pressure", "Diastolic blood pressure"]


def test_activities_a_field_that_cannot_be_searched_is_refused(api_client):
    body = get(
        api_client,
        ACTIVITIES,
        expected_status=400,
        search="x",
        search_fields="activity_groupings",
    )
    assert "activity_groupings" in body["message"]


def test_activities_without_search_have_no_score(api_client):
    body = get(api_client, ACTIVITIES, total_count=True)
    assert body["total"] == 3
    assert all("score" not in item for item in body["items"])


# ---------------------------------------------------------------------------
# Activity instances
# ---------------------------------------------------------------------------


def test_instances_contains_searches_the_name_by_default(api_client):
    body = get(api_client, INSTANCES, search="blood pressure")
    assert set(names(body)) == {
        "Systolic blood pressure measurement",
        "Diastolic blood pressure measurement",
    }
    assert get(api_client, INSTANCES, search="SYSBP")["items"] == []
    body = get(api_client, INSTANCES, search="SYSBP", search_fields="topic_code")
    assert names(body) == ["Systolic blood pressure measurement"]


def test_instances_fulltext_tolerates_typos(api_client):
    body = get(api_client, INSTANCES, search="Alzeimer", search_mode="fulltext")
    assert names(body) == ["Alzheimer's disease questionnaire"]
    assert body["items"][0]["score"] > 0


def test_instances_fulltext_does_not_return_activities(api_client):
    # "assessment" is in the name of an activity, not of an instance
    body = get(api_client, INSTANCES, search="assessment", search_mode="fulltext")
    assert body["items"] == []


def test_the_parents_of_an_instance_are_facet_filters_not_searches(api_client):
    schema = get(api_client, INSTANCES + "/table-schema")
    fields = {field["key"]: field for field in schema["fields"]}
    for key in ("activity_name", "activity_instance_class.name"):
        assert fields[key]["filter"] == "facet"
        assert fields[key]["search"] == "none"
    assert "activity_name" not in schema["search"]["opt_in_fields"]
    get(
        api_client,
        INSTANCES,
        expected_status=400,
        search="x",
        search_fields="activity_name",
    )


def test_instances_search_combined_with_the_facet_filters(api_client):
    class_filter = json.dumps(
        {"activity_instance_class.name": {"v": ["Findings class"]}}
    )
    body = get(
        api_client,
        INSTANCES,
        search="pressure",
        search_mode="fulltext",
        filters=class_filter,
    )
    assert len(body["items"]) == 2
    body = get(api_client, INSTANCES, search="alzheimer", filters=class_filter)
    assert body["items"] == []
    body = get(
        api_client,
        INSTANCES,
        search="pressure",
        filters=json.dumps({"activity_name": {"v": ["Diastolic blood pressure"]}}),
    )
    assert names(body) == ["Diastolic blood pressure measurement"]


# ---------------------------------------------------------------------------
# Table schemas
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("url", "fulltext"),
    [
        (ACTIVITIES, True),
        (INSTANCES, True),
        (GROUPS, False),
        (SUBGROUPS, False),
        (ITEM_CLASSES, False),
    ],
)
def test_table_schemas(api_client, url, fulltext):
    schema = get(api_client, url + "/table-schema")
    modes = {mode["mode"]: mode for mode in schema["search"]["modes"]}
    assert schema["search"]["default_fields"] == ["name"]
    assert ("fulltext" in modes) is fulltext
    assert "semantic" not in modes
    if fulltext:
        assert modes["fulltext"]["fields"] == ["name"]
        assert modes["fulltext"]["ranked"] is True
