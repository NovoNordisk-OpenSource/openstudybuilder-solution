from ..functions.caselessdict import CaselessDict
from ..run_import_activities import Activities

BODY = {
    "activity_instance_class_uid": "ActivityInstanceClass_000001",
    "library_name": "Sponsor",
    "name": "Weight",
    "name_sentence_case": "weight",
    "topic_code": "WEIGHT",
    "activity_items": [],
    "activity_groupings": [],
}


def test_existing_activity_items_are_neither_compared_nor_patched():
    activities = Activities(api=object())
    existing = {
        **BODY,
        "activity_instance_class": {"uid": "ActivityInstanceClass_000001"},
        "activity_items": [{"activity_item_class": {"uid": "ActivityItemClass_1"}}],
    }

    assert activities.are_instance_attributes_equal(BODY, existing)
    attributes_payload, _ = activities._split_activity_instance_payload(BODY)
    assert "activity_items" not in attributes_payload


def test_derived_from_names_resolve_case_insensitively_and_skip_unknown():
    activities = Activities(api=object())
    uids_by_name = CaselessDict(
        {"C-Peptide": "ActivityInstance_2", "Insulin": "ActivityInstance_1"}
    )

    assert activities._resolve_derived_from(
        "Ratio", "C-peptide; Insulin;Unknown;", uids_by_name
    ) == ["ActivityInstance_1", "ActivityInstance_2"]
    assert activities._resolve_derived_from("Ratio", "Unknown", uids_by_name) is None
    assert activities._resolve_derived_from("Ratio", "", uids_by_name) is None


def test_derived_from_sources_are_compared_regardless_of_order():
    activities = Activities(api=object())
    new = {**BODY, "derived_from_activity_instance_uids": ["A", "B"]}
    existing = {**BODY, "derived_from_activity_instance_uids": ["B", "A"]}

    assert activities.are_instance_attributes_equal(new, existing)
    existing["derived_from_activity_instance_uids"] = ["A"]
    assert not activities.are_instance_attributes_equal(new, existing)
