"""
Showing or hiding a SoA group does not move the rows of the Protocol SoA.

Hidden SoA groups are merged on top of the Protocol SoA, their activity groups of the same name
shown once, as they always were. The SoA groups merged are stored on the first change of the
visibility of a SoA group of the study, so that the Protocol SoA looks the same; from then on
hiding a SoA group hides its row only, and showing a merged one lists it with its own activity
groups where it was among the merged rows.

The crosses of the activities beneath a hidden SoA group never go to another SoA group
(SOA-G01), hiding SoA groups that are shown merges nothing (SOA-G02), and a row merging study
selections is shown or hidden whatever each of them was set to (SOA-G03).
"""

from typing import Any, ClassVar

import pytest
from neomodel import db
from starlette.testclient import TestClient

from clinical_mdr_api.domains.study_selections.study_selection_base import SoAItemType
from clinical_mdr_api.tests.fixtures.database import TempDatabasePopulated
from clinical_mdr_api.tests.integration.utils.factory_soa import SoATestDataMinimal
from clinical_mdr_api.tests.utils.checks import (
    assert_response_status_code,
    parse_json_response,
)
from common.config import settings


class SoATestDataMergedSoaGroups(SoATestDataMinimal):
    """
    Subject Related Information is listed first. The Vital Signs of Efficacy and of Safety
    merge when both are hidden.
    """

    ACTIVITIES: ClassVar[dict[str, dict[str, Any]]] = {
        "Weight": {
            "soa_group": "Subject Related Information",
            "group": "General",
            "subgroup": "Body Measurements",
            "visits": ["V1", "V2"],
            "show_activity": True,
            "instances": [],
        },
        "Pulse": {
            "soa_group": "Efficacy",
            "group": "Vital Signs",
            "subgroup": "Heart",
            "visits": ["V1"],
            "show_activity": True,
            "instances": [],
        },
        "Blood Pressure": {
            "soa_group": "Safety",
            "group": "Vital Signs",
            "subgroup": "Heart",
            "visits": ["V2"],
            "show_activity": True,
            "instances": [],
        },
    }
    FOOTNOTES: ClassVar[dict[str, list[dict[str, Any]]]] = {}


GROUP = "Laboratory Tests"
SUBGROUP = "Chemistry Panel"


class SoATestDataHiddenSoaGroups(SoATestDataMinimal):
    """
    Safety, Efficacy and Biomarkers, listed in this order, each with Laboratory Tests and
    its Chemistry Panel, which merge when the SoA groups are hidden
    """

    ACTIVITIES: ClassVar[dict[str, dict[str, Any]]] = {
        "Kidney Marker": {
            "soa_group": "Safety",
            "group": GROUP,
            "subgroup": SUBGROUP,
            "visits": ["V1"],
            "show_activity": True,
            "instances": [],
        },
        "Liver Enzyme": {
            "soa_group": "Efficacy",
            "group": GROUP,
            "subgroup": SUBGROUP,
            "visits": ["V1", "V2"],
            "show_activity": False,
            "instances": [],
        },
        "Fibrosis Score": {
            "soa_group": "Biomarkers",
            "group": GROUP,
            "subgroup": SUBGROUP,
            "visits": ["V2"],
            "show_activity": True,
            "instances": [],
        },
    }
    FOOTNOTES: ClassVar[dict[str, list[dict[str, Any]]]] = {}


@pytest.fixture(scope="module")
def soa_test_data(temp_database_populated: TempDatabasePopulated) -> SoATestDataMinimal:
    return SoATestDataMergedSoaGroups(project=temp_database_populated.project)


@pytest.fixture
def hidden_soa_groups_data(
    temp_database_populated: TempDatabasePopulated,
) -> SoATestDataMinimal:
    """A study of its own for each test, its SoA groups hidden as they are when created"""
    return SoATestDataHiddenSoaGroups(project=temp_database_populated.project)


def body_rows(
    api_client: TestClient, study_uid: str, **params: Any
) -> list[dict[str, Any]]:
    response = api_client.get(
        f"/studies/{study_uid}/flowchart", params={"layout": "protocol", **params}
    )
    table = parse_json_response(response, assert_status=200)
    return table["rows"][table["num_header_rows"] :]


def texts(rows: list[dict[str, Any]]) -> list[str]:
    return [row["cells"][0]["text"] for row in rows]


def soa_groups(api_client: TestClient, study_uid: str) -> dict[str, dict[str, Any]]:
    """StudySoAGroups by lowercase term name"""
    response = api_client.get(
        f"/studies/{study_uid}/study-soa-groups", params={"page_size": 0}
    )
    return {
        soa_group["soa_group_term_name"].lower(): soa_group
        for soa_group in parse_json_response(response, assert_status=200)["items"]
    }


def set_shown(
    api_client: TestClient, study_uid: str, soa_group: dict[str, Any], shown: bool
):
    response = api_client.patch(
        f"/studies/{study_uid}/study-soa-groups/{soa_group['study_soa_group_uid']}",
        json={"show_soa_group_in_protocol_flowchart": shown},
    )
    assert_response_status_code(response, 200)


def own_uids(row: dict[str, Any]) -> list[str]:
    """The uids of the study selections of a row, as the frontend saves them in the row order"""
    return [
        ref["uid"]
        for ref in row["cells"][0].get("refs") or []
        if ref["type"].startswith("Study")
    ]


def merged_soa_groups_stored(study_uid: str) -> bool:
    rows, _ = db.cypher_query(
        """
        MATCH (:StudyRoot {uid: $uid})-[:LATEST]->(:StudyValue)
            -[:HAS_TEXT_FIELD]->(field:StudyTextField {field_name: $field_name})
        RETURN count(field)
        """,
        {
            "uid": study_uid,
            "field_name": settings.study_protocol_soa_merged_soa_groups_field,
        },
    )
    return rows[0][0] > 0


def test_showing_or_hiding_soa_groups_does_not_move_rows(
    api_client: TestClient, soa_test_data: SoATestDataMinimal
):
    study_uid = soa_test_data.study.uid
    groups = soa_groups(api_client, study_uid)
    subject, efficacy, safety = (
        groups["subject related information"],
        groups["efficacy"],
        groups["safety"],
    )
    names = {
        key: group["soa_group_term_name"]
        for key, group in (
            ("subject", subject),
            ("efficacy", efficacy),
            ("safety", safety),
        )
    }

    # As in the studies before the merged SoA groups are stored: a SoA group shown, set as
    # it was, without changing its visibility
    db.cypher_query(
        "MATCH (soa_group:StudySoAGroup {uid: $uid}) "
        "SET soa_group.show_soa_group_in_protocol_flowchart = true",
        {"uid": subject["study_soa_group_uid"]},
    )
    assert not merged_soa_groups_stored(study_uid)

    # The hidden Efficacy and Safety merged on top, their Vital Signs shown once
    initial = texts(body_rows(api_client, study_uid))
    assert initial == [
        "Vital Signs",
        "Heart",
        "Pulse",
        "Blood Pressure",
        names["subject"],
        "General",
        "Body Measurements",
        "Weight",
    ]

    # Their rows are hidden above the merged rows, so they can be shown
    hidden_rows = body_rows(api_client, study_uid, include_hidden=True)
    assert [
        (row["cells"][0]["text"], row.get("hide"), row.get("merged"))
        for row in hidden_rows[:2]
    ] == [(names["efficacy"], True, True), (names["safety"], True, True)]
    assert texts(row for row in hidden_rows if not row.get("hide")) == initial

    # A row order saved as the reorder mode saves it, with the hidden rows: the SoA groups
    # taken out below are placed by their rows, not where their hidden rows were
    response = api_client.put(
        f"/studies/{study_uid}/protocol-soa-row-order",
        json={"uids": [uid for row in hidden_rows for uid in own_uids(row)]},
    )
    assert_response_status_code(response, 200)
    assert texts(body_rows(api_client, study_uid)) == initial

    # Hiding Subject Related Information hides its row only, it is not merged
    set_shown(api_client, study_uid, subject, False)
    assert merged_soa_groups_stored(study_uid)
    assert texts(body_rows(api_client, study_uid)) == [
        text for text in initial if text != names["subject"]
    ]
    set_shown(api_client, study_uid, subject, True)
    assert texts(body_rows(api_client, study_uid)) == initial

    # Showing Efficacy lists it with its own Vital Signs where it was, the merged rows
    # left following it
    set_shown(api_client, study_uid, efficacy, True)
    response = api_client.get(f"/studies/{study_uid}/protocol-soa-row-order")
    assert efficacy["study_soa_group_uid"] not in response.json()["uids"]
    pulled = [
        names["efficacy"],
        "Vital Signs",
        "Heart",
        "Pulse",
        "Vital Signs",
        "Heart",
        "Blood Pressure",
        names["subject"],
        "General",
        "Body Measurements",
        "Weight",
    ]
    assert texts(body_rows(api_client, study_uid)) == pulled

    # Hidden again, it is not merged again
    set_shown(api_client, study_uid, efficacy, False)
    hidden_again = [text for text in pulled if text != names["efficacy"]]
    assert texts(body_rows(api_client, study_uid)) == hidden_again

    # Showing the last merged one, Safety, ends the merging: only its row is added
    set_shown(api_client, study_uid, safety, True)
    assert texts(body_rows(api_client, study_uid)) == [
        *hidden_again[:3],
        names["safety"],
        *hidden_again[3:],
    ]


# The study-selection endpoints and visibility flag of each type of row, as set by the eye
# icons of the Protocol SoA
VISIBILITY_FLAGS = {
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
}


def set_selection_shown(
    api_client: TestClient, study_uid: str, ref_type: str, uid: str, shown: bool
) -> dict[str, Any]:
    path, field = VISIBILITY_FLAGS[ref_type]
    response = api_client.patch(
        f"/studies/{study_uid}/{path}/{uid}", json={field: shown}
    )
    selection = parse_json_response(response, assert_status=200)
    assert selection[field] is shown
    return selection


def first_ref(row: dict[str, Any]) -> dict[str, Any]:
    return row["cells"][0]["refs"][0]


def crosses(row: dict[str, Any]) -> list[str]:
    return [cell.get("text") or "" for cell in row["cells"][1:]]


def rows_by_soa_group(
    rows: list[dict[str, Any]],
) -> dict[tuple[str, str], dict[str, Any]]:
    """Rows by the uid of their SoA group and their own type"""
    by_soa_group: dict[tuple[str, str], dict[str, Any]] = {}
    soa_group_uid = ""
    for row in rows:
        ref = first_ref(row)
        if ref["type"] == SoAItemType.STUDY_SOA_GROUP.value:
            soa_group_uid = ref["uid"]
        by_soa_group[soa_group_uid, ref["type"]] = row
    return by_soa_group


def test_hiding_soa_groups_that_are_shown_hides_their_rows_only(
    api_client: TestClient, hidden_soa_groups_data: SoATestDataMinimal
):
    study_uid = hidden_soa_groups_data.study.uid
    soa_group, group, subgroup = (
        SoAItemType.STUDY_SOA_GROUP.value,
        SoAItemType.STUDY_ACTIVITY_GROUP.value,
        SoAItemType.STUDY_ACTIVITY_SUBGROUP.value,
    )

    # All SoA groups shown, as in a study whose SoA groups were shown before the merged
    # SoA groups were stored
    db.cypher_query(
        """
        MATCH (:StudyRoot {uid: $uid})-[:LATEST]->(:StudyValue)
            -[:HAS_STUDY_SOA_GROUP]->(soa_group:StudySoAGroup)
        SET soa_group.show_soa_group_in_protocol_flowchart = true
        """,
        {"uid": study_uid},
    )
    assert not merged_soa_groups_stored(study_uid)

    all_rows = body_rows(api_client, study_uid, include_hidden=True)
    safety, efficacy, biomarkers = (
        first_ref(row)["uid"] for row in all_rows if first_ref(row)["type"] == soa_group
    )
    rows = rows_by_soa_group(all_rows)
    efficacy_group_uid = first_ref(rows[efficacy, group])["uid"]
    efficacy_subgroup_uid = first_ref(rows[efficacy, subgroup])["uid"]

    # The Chemistry Panel of Efficacy hidden, as is its Liver Enzyme: their crosses go to
    # its Laboratory Tests
    set_selection_shown(api_client, study_uid, subgroup, efficacy_subgroup_uid, False)
    initial = body_rows(api_client, study_uid, include_hidden=True)
    rows = rows_by_soa_group(initial)
    assert crosses(rows[efficacy, group]) == ["X", "X"]

    # Laboratory Tests of Efficacy hidden too: the crosses go to Efficacy
    set_selection_shown(api_client, study_uid, group, efficacy_group_uid, False)
    rows = rows_by_soa_group(body_rows(api_client, study_uid, include_hidden=True))
    assert crosses(rows[efficacy, soa_group]) == ["X", "X"]
    assert crosses(rows[safety, soa_group]) == ["", ""]

    # Efficacy hidden too: the crosses are not shown, not moved onto Safety (SOA-G01)
    set_selection_shown(api_client, study_uid, soa_group, efficacy, False)
    rows = rows_by_soa_group(body_rows(api_client, study_uid, include_hidden=True))
    assert crosses(rows[safety, soa_group]) == ["", ""]
    assert crosses(rows[biomarkers, soa_group]) == ["", ""]

    # Biomarkers hidden too: the Laboratory Tests and Chemistry Panel of the three SoA
    # groups stay apart, and the one hidden stays hidden (SOA-G02)
    set_selection_shown(api_client, study_uid, soa_group, biomarkers, False)
    hidden_rows = body_rows(api_client, study_uid, include_hidden=True)
    assert not any(row.get("merged") for row in hidden_rows)
    assert [
        (first_ref(row)["type"], row.get("hide") or False)
        for row in hidden_rows
        if first_ref(row)["type"] != SoAItemType.STUDY_ACTIVITY.value
    ] == [
        (soa_group, False),
        (group, False),
        (subgroup, False),
        (soa_group, True),
        (group, True),
        (subgroup, True),
        (soa_group, True),
        (group, False),
        (subgroup, False),
    ]
    # Only the rows hidden are gone from the Protocol SoA
    assert [first_ref(row)["uid"] for row in body_rows(api_client, study_uid)] == [
        first_ref(row)["uid"] for row in hidden_rows if not row.get("hide")
    ]

    # Shown again, everything is as it was
    set_selection_shown(api_client, study_uid, soa_group, biomarkers, True)
    set_selection_shown(api_client, study_uid, soa_group, efficacy, True)
    set_selection_shown(api_client, study_uid, group, efficacy_group_uid, True)
    assert body_rows(api_client, study_uid, include_hidden=True) == initial


def selection_versions(label: str, uid: str) -> int:
    """The number of saved versions of a study selection"""
    rows, _ = db.cypher_query(
        f"MATCH (selection:{label} {{uid: $uid}}) RETURN count(selection)", {"uid": uid}
    )
    return rows[0][0]


def test_row_merging_selections_is_hidden_whatever_each_was_set_to(
    api_client: TestClient, hidden_soa_groups_data: SoATestDataMinimal
):
    """SOA-G03"""
    study_uid = hidden_soa_groups_data.study.uid
    subgroup = SoAItemType.STUDY_ACTIVITY_SUBGROUP.value

    def merged_subgroup_row() -> dict[str, Any]:
        (row,) = (
            row
            for row in body_rows(api_client, study_uid, include_hidden=True)
            if first_ref(row)["type"] == subgroup
        )
        return row

    # The hidden SoA groups merged on top, their Chemistry Panels one row
    uids = [
        ref["uid"]
        for ref in merged_subgroup_row()["cells"][0]["refs"]
        if ref["type"] == subgroup
    ]
    assert len(uids) == 3

    # One of them hidden: the row is still shown, as the others are
    shown, hidden = uids[0], uids[1]
    set_selection_shown(api_client, study_uid, subgroup, hidden, False)
    assert not merged_subgroup_row().get("hide")
    versions = {uid: selection_versions("StudyActivitySubGroup", uid) for uid in uids}

    # Hidden as by its eye icon, setting each of them: the one already hidden is left as
    # it is, nothing saved
    for uid in uids:
        set_selection_shown(api_client, study_uid, subgroup, uid, False)
    assert merged_subgroup_row()["hide"] is True
    assert selection_versions("StudyActivitySubGroup", hidden) == versions[hidden]
    assert selection_versions("StudyActivitySubGroup", shown) > versions[shown]

    # And shown again
    for uid in uids:
        set_selection_shown(api_client, study_uid, subgroup, uid, True)
    assert not merged_subgroup_row().get("hide")
