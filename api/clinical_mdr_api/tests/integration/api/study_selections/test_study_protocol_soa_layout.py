from collections.abc import Iterable
from typing import Any, ClassVar

import pytest
from neomodel import db
from starlette.testclient import TestClient

from clinical_mdr_api.domains.study_selections.study_selection_base import SoAItemType
from clinical_mdr_api.models.study_selections.study_protocol_soa_layout import (
    PROTOCOL_SOA_CUSTOM_ROW_REF_TYPE,
)
from clinical_mdr_api.services.studies.study import StudyService
from clinical_mdr_api.services.studies.study_flowchart import SOA_CHECK_MARK
from clinical_mdr_api.tests.fixtures.database import TempDatabasePopulated
from clinical_mdr_api.tests.integration.utils.factory_soa import SoATestDataMinimal
from clinical_mdr_api.tests.utils.checks import (
    assert_response_status_code,
    parse_json_response,
)


class SoATestDataWithFootnotes(SoATestDataMinimal):
    FOOTNOTES: ClassVar[dict[str, list[dict[str, Any]]]] = {
        "PK footnote": [
            {"type": SoAItemType.STUDY_ACTIVITY_SUBGROUP.value, "name": "PK"},
        ],
        "Weight footnote": [
            {
                "type": SoAItemType.STUDY_ACTIVITY_SCHEDULE.value,
                "visit": "V2",
                "activity": "Weight",
            },
        ],
    }


@pytest.fixture(scope="module")
def soa_test_data(temp_database_populated: TempDatabasePopulated) -> SoATestDataMinimal:
    return SoATestDataWithFootnotes(project=temp_database_populated.project)


def get_body_rows(
    api_client: TestClient, study_uid: str, **params: Any
) -> list[dict[str, Any]]:
    response = api_client.get(
        f"/studies/{study_uid}/flowchart", params={"layout": "protocol", **params}
    )
    table = parse_json_response(response, assert_status=200)
    return table["rows"][table["num_header_rows"] :]


def first_ref(row: dict[str, Any]) -> dict[str, Any]:
    return (row["cells"][0].get("refs") or [{}])[0]


def row_named(rows: list[dict[str, Any]], name: str) -> dict[str, Any]:
    return next(row for row in rows if row["cells"][0]["text"] == name)


def crosses(row: dict[str, Any]) -> list[str]:
    return [cell["text"] for cell in row["cells"][1:]]


def texts(rows: Iterable[dict[str, Any]]) -> list[str]:
    return [row["cells"][0]["text"] for row in rows]


# Selection endpoint and visibility flag of each kind of row
_VISIBILITY_FLAGS = {
    SoAItemType.STUDY_SOA_GROUP.value: (
        "study-soa-groups",
        "show_soa_group_in_protocol_flowchart",
    ),
    SoAItemType.STUDY_ACTIVITY_GROUP.value: (
        "study-activity-groups",
        "show_activity_group_in_protocol_flowchart",
    ),
    SoAItemType.STUDY_ACTIVITY_SUBGROUP.value: (
        "study-activity-subgroups",
        "show_activity_subgroup_in_protocol_flowchart",
    ),
    SoAItemType.STUDY_ACTIVITY.value: (
        "study-activities",
        "show_activity_in_protocol_flowchart",
    ),
}


def set_shown(
    api_client: TestClient, study_uid: str, row: dict[str, Any], shown: bool
) -> None:
    ref = first_ref(row)
    path, field = _VISIBILITY_FLAGS[ref["type"]]
    response = api_client.patch(
        f"/studies/{study_uid}/{path}/{ref['uid']}", json={field: shown}
    )
    assert_response_status_code(response, 200)


def test_protocol_soa_include_hidden(
    api_client: TestClient, soa_test_data: SoATestDataMinimal
):
    """
    The test data shows no SoA group heading and hides Acetaminophen, whose cross
    rolls up onto its subgroup:
        PK Sampling > PK (X at V1)
        General > Body Measurements > Weight (X at V1 and V2)
    """
    study_uid = soa_test_data.study.uid
    initial = get_body_rows(api_client, study_uid)
    assert texts(initial) == [
        "PK Sampling",
        "PK",
        "General",
        "Body Measurements",
        "Weight",
    ]
    assert crosses(row_named(initial, "PK")) == [SOA_CHECK_MARK, ""]

    # The rows hidden by the flags are kept in place, flagged, their crosses still rolled up
    rows = get_body_rows(api_client, study_uid, include_hidden=True)
    assert texts(row for row in rows if not row["hide"]) == texts(initial)
    acetaminophen = row_named(rows, "Acetaminophen")
    assert acetaminophen["hide"] is True
    assert crosses(acetaminophen) == [SOA_CHECK_MARK, ""]
    assert crosses(row_named(rows, "PK")) == [SOA_CHECK_MARK, ""]
    soa_group_rows = [
        row
        for row in rows
        if first_ref(row).get("type") == SoAItemType.STUDY_SOA_GROUP.value
    ]
    assert soa_group_rows
    assert all(row["hide"] for row in soa_group_rows)

    # Hiding a heading hides that row only, the rows beneath it stay
    body_measurements = row_named(initial, "Body Measurements")
    set_shown(api_client, study_uid, body_measurements, False)
    assert texts(get_body_rows(api_client, study_uid)) == [
        "PK Sampling",
        "PK",
        "General",
        "Weight",
    ]
    rows = get_body_rows(api_client, study_uid, include_hidden=True)
    assert row_named(rows, "Body Measurements")["hide"] is True
    assert row_named(rows, "Weight")["hide"] is False

    # Showing a hidden activity
    set_shown(api_client, study_uid, acetaminophen, True)
    assert "Acetaminophen" in texts(get_body_rows(api_client, study_uid))

    # In the HTML too, with the level of each row
    def get_html(**params: Any) -> str:
        response = api_client.get(
            f"/studies/{study_uid}/flowchart.html",
            params={"layout": "protocol", "include_uids": True, **params},
        )
        assert_response_status_code(response, 200)
        return response.text

    html = get_html(include_hidden=True)
    assert html.count('class="soa-row-hidden"') == len(soa_group_rows) + 1
    assert 'object-level="3"' in html
    assert "Body Measurements" in html
    html = get_html()
    assert "soa-row-hidden" not in html
    assert "Body Measurements" not in html

    # The hidden rows of the Detailed and Operational SoA are always shown
    for layout in ("detailed", "operational"):
        assert "soa-row-hidden" not in get_html(layout=layout, include_hidden=True)

    # The visible rows are in the same order with the hidden ones as without them
    pk_sampling_uid = first_ref(row_named(initial, "PK Sampling"))["uid"]
    general_uid = first_ref(row_named(initial, "General"))["uid"]
    put_order(api_client, study_uid, general_uid, pk_sampling_uid)
    rows = get_body_rows(api_client, study_uid, include_hidden=True)
    assert texts(row for row in rows if not row["hide"]) == texts(
        get_body_rows(api_client, study_uid)
    )
    put_order(api_client, study_uid)

    set_shown(api_client, study_uid, acetaminophen, False)
    set_shown(api_client, study_uid, body_measurements, True)
    assert get_body_rows(api_client, study_uid) == initial


def layout_fields() -> tuple[int, int]:
    """Protocol SoA layout StudyTextFields in the module database, and their audit entries"""
    rows, _ = db.cypher_query("""
        MATCH (field:StudyTextField)
        WHERE field.field_name STARTS WITH 'protocol_soa_'
        OPTIONAL MATCH (action:StudyAction)-[:BEFORE|AFTER]->(field)
        RETURN count(DISTINCT field), count(action)
        """)
    return rows[0][0], rows[0][1]


def put_order(api_client: TestClient, study_uid: str, *uids: str):
    response = api_client.put(
        f"/studies/{study_uid}/protocol-soa-row-order", json={"uids": list(uids)}
    )
    return parse_json_response(response, assert_status=200)


def test_protocol_soa_row_order(
    api_client: TestClient, soa_test_data: SoATestDataMinimal
):
    study_uid = soa_test_data.study.uid
    initial = get_body_rows(api_client, study_uid)
    detailed = get_body_rows(api_client, study_uid, layout="detailed")
    pk_sampling_uid = first_ref(row_named(initial, "PK Sampling"))["uid"]
    general_uid = first_ref(row_named(initial, "General"))["uid"]

    response = api_client.get("/studies/Study_000000/protocol-soa-row-order")
    assert_response_status_code(response, 404)
    response = api_client.get(f"/studies/{study_uid}/protocol-soa-row-order")
    assert parse_json_response(response, assert_status=200) == {"uids": []}

    # Saved in one StudyTextField updated in place, not in the study fields audit trail
    _, audits = layout_fields()
    put_order(api_client, study_uid, general_uid)
    fields, _ = layout_fields()
    put_order(api_client, study_uid, pk_sampling_uid)
    assert layout_fields() == (fields, audits)

    # A row moves together with the rows beneath it, duplicates are dropped
    assert put_order(
        api_client, study_uid, general_uid, pk_sampling_uid, general_uid
    ) == {"uids": [general_uid, pk_sampling_uid]}
    assert texts(get_body_rows(api_client, study_uid)) == [
        "General",
        "Body Measurements",
        "Weight",
        "PK Sampling",
        "PK",
    ]
    # The order of the study selections, followed by the Detailed SoA, is untouched
    assert get_body_rows(api_client, study_uid, layout="detailed") == detailed

    # Only rows of the study can be ordered
    response = api_client.put(
        f"/studies/{study_uid}/protocol-soa-row-order",
        json={"uids": ["StudyActivity_999999"]},
    )
    assert_response_status_code(response, 400)

    put_order(api_client, study_uid)
    assert get_body_rows(api_client, study_uid) == initial


def test_protocol_soa_layout_footnotes(
    api_client: TestClient, soa_test_data: SoATestDataMinimal
):
    """Footnote symbols are assigned in the order of the rows as laid out"""

    study_uid = soa_test_data.study.uid

    def footnotes() -> tuple[list[str] | None, list[str] | None, list[str]]:
        response = api_client.get(
            f"/studies/{study_uid}/flowchart", params={"layout": "protocol"}
        )
        table = parse_json_response(response, assert_status=200)
        rows = table["rows"][table["num_header_rows"] :]
        pk = next((row for row in rows if row["cells"][0]["text"] == "PK"), None)
        return (
            pk["cells"][0].get("footnotes") if pk else None,
            row_named(rows, "Weight")["cells"][2].get("footnotes"),
            sorted(table["footnotes"]),
        )

    initial = get_body_rows(api_client, study_uid)
    assert footnotes() == (["a"], ["b"], ["a", "b"])

    pk_sampling_uid = first_ref(row_named(initial, "PK Sampling"))["uid"]
    general_uid = first_ref(row_named(initial, "General"))["uid"]
    put_order(api_client, study_uid, general_uid, pk_sampling_uid)
    assert footnotes() == (["b"], ["a"], ["a", "b"])

    # A footnote of hidden rows only is not listed
    pk = row_named(initial, "PK")
    set_shown(api_client, study_uid, pk, False)
    assert footnotes() == (None, ["a"], ["a"])

    set_shown(api_client, study_uid, pk, True)
    put_order(api_client, study_uid)
    assert footnotes() == (["a"], ["b"], ["a", "b"])


def test_protocol_soa_custom_rows(
    api_client: TestClient,
    soa_test_data: SoATestDataMinimal,
    temp_database_populated: TempDatabasePopulated,
):
    study_uid = soa_test_data.study.uid
    url = f"/studies/{study_uid}/protocol-soa-custom-rows"
    initial_rows = get_body_rows(api_client, study_uid)
    weight_uid = first_ref(row_named(initial_rows, "Weight"))["uid"]

    response = api_client.get("/studies/Study_000000/protocol-soa-custom-rows")
    assert_response_status_code(response, 404)
    response = api_client.get(url)
    assert parse_json_response(response, assert_status=200) == []

    # Invalid level
    response = api_client.post(
        url, json={"name": "Labs", "level": "activity", "type": "rollup"}
    )
    assert_response_status_code(response, 400)

    # A control character a DOCX or XLSX document cannot hold
    response = api_client.post(
        url, json={"name": "La\x00bs", "level": "activityGroup", "type": "rollup"}
    )
    assert_response_status_code(response, 400)

    # A rollup row on top, duplicated activity uids are dropped
    response = api_client.post(
        url,
        json={
            "name": "Body",
            "level": "activityGroup",
            "type": "rollup",
            "activity_uids": [weight_uid, weight_uid],
        },
    )
    custom_row = parse_json_response(response, assert_status=201)
    assert custom_row["uid"].startswith("CustomSoaRow_")
    assert custom_row["activity_uids"] == [weight_uid]

    # An activity belongs to one custom row only
    response = api_client.post(
        url,
        json={
            "name": "Other",
            "level": "activityGroup",
            "type": "rollup",
            "activity_uids": [weight_uid],
        },
    )
    assert_response_status_code(response, 400)
    row_url = f"{url}/{custom_row['uid']}"

    rows = get_body_rows(api_client, study_uid)
    assert first_ref(rows[0]) == {
        "type": PROTOCOL_SOA_CUSTOM_ROW_REF_TYPE,
        "uid": custom_row["uid"],
    }
    assert rows[0]["cells"][0]["style"] == "group"
    # Weight is rolled up, not listed, and the library headings left empty are dropped
    assert texts(rows) == ["Body", "PK Sampling", "PK"]
    assert crosses(rows[0]) == [SOA_CHECK_MARK, SOA_CHECK_MARK]

    pk_sampling_uid = first_ref(row_named(rows, "PK Sampling"))["uid"]

    # Only StudyActivities of the study can be linked
    response = api_client.post(
        url,
        json={
            "name": "Unknown",
            "level": "activityGroup",
            "type": "rollup",
            "activity_uids": ["StudyActivity_999999"],
        },
    )
    assert_response_status_code(response, 400)
    response = api_client.patch(row_url, json={"activity_uids": [pk_sampling_uid]})
    assert_response_status_code(response, 400)
    assert api_client.get(url).json()[0]["activity_uids"] == [weight_uid]

    # Moved below the first top-level group by the row order, then made a group
    put_order(api_client, study_uid, pk_sampling_uid, custom_row["uid"])
    assert texts(get_body_rows(api_client, study_uid)) == ["PK Sampling", "PK", "Body"]
    response = api_client.patch(row_url, json={"name": "Bo\x1ddy"})
    assert_response_status_code(response, 400)
    response = api_client.patch(row_url, json={"type": "custom_group"})
    assert_response_status_code(response, 200)
    assert texts(get_body_rows(api_client, study_uid)) == [
        "PK Sampling",
        "PK",
        "Body",
        "Weight",
    ]

    # The layout is in the snapshot of a locked version, and kept after unlocking
    locked_version = str(
        StudyService()
        .lock(
            uid=study_uid,
            change_description="custom rows",
            reason_for_lock_term_uid=temp_database_populated.reason_for_lock_term_uid,
        )
        .current_metadata.version_metadata.version_number
    )
    response = api_client.patch(row_url, json={"name": "Locked"})
    assert_response_status_code(response, 400)
    response = api_client.put(
        f"/studies/{study_uid}/protocol-soa-row-order", json={"uids": []}
    )
    assert_response_status_code(response, 400)

    rows = get_body_rows(api_client, study_uid, study_value_version=locked_version)
    assert texts(rows)[-2:] == ["Body", "Weight"]
    response = api_client.get(
        f"/studies/{study_uid}/flowchart.docx",
        params={"study_value_version": locked_version},
    )
    assert_response_status_code(response, 200)

    StudyService().unlock(
        uid=study_uid,
        reason_for_unlock_term_uid=temp_database_populated.reason_for_unlock_term_uid,
    )
    response = api_client.get(url)
    assert [row["name"] for row in response.json()] == ["Body"]
    response = api_client.get(url, params={"study_value_version": locked_version})
    assert parse_json_response(response, assert_status=200)[0]["name"] == "Body"

    # Changed after unlocking, the locked version keeps its layout
    for name in ("Renamed", "Renamed again"):
        response = api_client.patch(row_url, json={"name": name})
        assert_response_status_code(response, 200)
    assert [row["name"] for row in api_client.get(url).json()] == ["Renamed again"]
    response = api_client.get(url, params={"study_value_version": locked_version})
    assert parse_json_response(response, assert_status=200)[0]["name"] == "Body"
    assert layout_fields()[1] == 0

    # Delete, the row is dropped from the row order too
    put_order(api_client, study_uid, pk_sampling_uid, custom_row["uid"])
    response = api_client.patch(f"{url}/CustomSoaRow_unknown", json={"name": "X"})
    assert_response_status_code(response, 404)
    response = api_client.delete(row_url)
    assert_response_status_code(response, 204)
    response = api_client.delete(row_url)
    assert_response_status_code(response, 404)
    response = api_client.get(f"/studies/{study_uid}/protocol-soa-row-order")
    assert parse_json_response(response, assert_status=200) == {
        "uids": [pk_sampling_uid]
    }
    put_order(api_client, study_uid)
    assert get_body_rows(api_client, study_uid) == initial_rows


def test_protocol_soa_new_custom_group_is_on_top_until_reordered(
    api_client: TestClient, soa_test_data: SoATestDataMinimal
):
    """
    SCENARIO: a custom group is added to a Protocol SoA that already has a row order
    GIVEN: a row order that lists the activity the custom group is made of
    WHEN: the custom group is created, and then moved with the row order
    THEN: it is on top, with its activity, not where its activity was listed,
          and stays where it is moved to
    """
    study_uid = soa_test_data.study.uid
    url = f"/studies/{study_uid}/protocol-soa-custom-rows"
    initial_rows = get_body_rows(api_client, study_uid)
    weight_uid = first_ref(row_named(initial_rows, "Weight"))["uid"]
    pk_sampling_uid = first_ref(row_named(initial_rows, "PK Sampling"))["uid"]

    put_order(api_client, study_uid, pk_sampling_uid, weight_uid)

    response = api_client.post(
        url,
        json={
            "name": "Group",
            "level": "activityGroup",
            "type": "custom_group",
            "activity_uids": [weight_uid],
        },
    )
    custom_row = parse_json_response(response, assert_status=201)
    assert texts(get_body_rows(api_client, study_uid)) == [
        "Group",
        "Weight",
        "PK Sampling",
        "PK",
    ]

    # Once in the row order, it is placed like any other row
    put_order(api_client, study_uid, pk_sampling_uid, custom_row["uid"])
    assert texts(get_body_rows(api_client, study_uid)) == [
        "PK Sampling",
        "PK",
        "Group",
        "Weight",
    ]

    response = api_client.delete(f"{url}/{custom_row['uid']}")
    assert_response_status_code(response, 204)
    put_order(api_client, study_uid)
    assert get_body_rows(api_client, study_uid) == initial_rows


def test_protocol_soa_custom_row_of_hidden_activity(
    api_client: TestClient, soa_test_data: SoATestDataMinimal
):
    """
    The hidden Acetaminophen, whose cross otherwise rolls up onto PK, is linked to a custom
    row: its cross goes to the custom row, and PK and PK Sampling are left empty
    """
    study_uid = soa_test_data.study.uid
    url = f"/studies/{study_uid}/protocol-soa-custom-rows"
    initial_rows = get_body_rows(api_client, study_uid)
    acetaminophen = row_named(
        get_body_rows(api_client, study_uid, include_hidden=True), "Acetaminophen"
    )

    response = api_client.post(
        url,
        json={
            "name": "Analgesics",
            "level": "activityGroup",
            "type": "rollup",
            "activity_uids": [first_ref(acetaminophen)["uid"]],
        },
    )
    custom_row = parse_json_response(response, assert_status=201)
    row_url = f"{url}/{custom_row['uid']}"

    rows = get_body_rows(api_client, study_uid)
    assert texts(rows) == ["Analgesics", "General", "Body Measurements", "Weight"]
    assert crosses(rows[0]) == [SOA_CHECK_MARK, ""]

    # Listed hidden beneath a custom group, its cross propagated onto it
    response = api_client.patch(row_url, json={"type": "custom_group"})
    assert_response_status_code(response, 200)
    group_rows = get_body_rows(api_client, study_uid)
    assert texts(group_rows) == texts(rows)
    assert crosses(group_rows[0]) == [SOA_CHECK_MARK, ""]
    rows = get_body_rows(api_client, study_uid, include_hidden=True)
    shown = [
        row
        for row in rows
        if not row["hide"] or row["cells"][0]["text"] == "Acetaminophen"
    ]
    assert texts(shown)[:2] == ["Analgesics", "Acetaminophen"]
    assert shown[1]["hide"] is True
    assert crosses(shown[0]) == [SOA_CHECK_MARK, ""]

    response = api_client.delete(row_url)
    assert_response_status_code(response, 204)
    assert get_body_rows(api_client, study_uid) == initial_rows
