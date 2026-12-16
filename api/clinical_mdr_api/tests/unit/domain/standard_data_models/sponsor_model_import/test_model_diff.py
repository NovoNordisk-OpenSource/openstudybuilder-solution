import pytest

from clinical_mdr_api.domains.standard_data_models.sponsor_model_import.model_diff import (
    DATASET_IGNORED_FIELDS,
    DATASET_KEY,
    VARIABLE_KEY,
    diff_items,
    flatten_stored_dataset,
    flatten_stored_variable,
    normalize_value,
)


@pytest.mark.parametrize(
    ("left", "right"),
    [
        (None, ""),
        ([], None),
        (["", None], ""),
        (["B", "A"], ["A", "B"]),
        (["A", "B", "A"], ["A", "B"]),
        (("A", "B"), {"B", "A"}),
        (3.0, 3),
        (True, True),
    ],
)
def test_equal_after_normalization(left, right):
    assert normalize_value(left) == normalize_value(right)


@pytest.mark.parametrize(
    ("left", "right"),
    [(False, None), (0, None), ("a", "A"), (["A"], ["A", "B"]), (True, False)],
)
def test_different_after_normalization(left, right):
    assert normalize_value(left) != normalize_value(right)


def _ds(uid, **fields):
    return {"dataset_uid": uid, "label": uid.title(), **fields}


def test_new_removed_changed_unchanged_and_reordered():
    new = [
        _ds("AE", comment="x", enrich_build_order=1, keys=["A", "B"]),
        _ds("DM", comment="y", enrich_build_order=3),
        _ds("LB", comment="z", enrich_build_order=2),
        _ds("NEW", comment="n", enrich_build_order=9),
    ]
    stored = [
        _ds("AE", comment="x", enrich_build_order=1, keys=["B", "A"]),
        _ds("DM", comment="CHANGED", enrich_build_order=2),
        _ds("LB", comment="z", enrich_build_order=5),
        _ds("GONE", comment="g", enrich_build_order=4),
    ]

    diff = diff_items(new, stored, DATASET_KEY)

    assert [i.key for i in diff.new] == [("NEW",)]
    assert [i.key for i in diff.removed] == [("GONE",)]
    assert [i.key for i in diff.changed] == [("DM",)]
    assert [(c.field, c.old, c.new) for c in diff.changed[0].changes] == [
        ("comment", "CHANGED", "y"),
        ("enrich_build_order", "2", "3"),
    ]
    assert [i.key for i in diff.reordered] == [("LB",)]
    assert diff.unchanged == 1


def test_fields_present_on_one_side_only_are_schema_level_not_row_changes():
    new = [_ds("AE", date="2018", comment="x")]
    stored = [_ds("AE", comment="x", legacy="old")]

    diff = diff_items(new, stored, DATASET_KEY)

    assert diff.added_fields == ["date"]
    assert diff.removed_fields == ["legacy"]
    assert diff.unchanged == 1
    assert not diff.changed


def test_identity_fields_are_never_compared():
    new = [_ds("AE", sponsor_model_name="n4", library_name="Sponsor")]
    stored = [_ds("AE", sponsor_model_name="n3", library_name="Other")]

    diff = diff_items(new, stored, DATASET_KEY)

    assert diff.unchanged == 1
    assert diff.added_fields == diff.removed_fields == []


def test_long_values_are_truncated_for_display():
    new = [_ds("AE", comment="x" * 500)]
    stored = [_ds("AE", comment="short")]

    change = diff_items(new, stored, DATASET_KEY).changed[0].changes[0]

    assert len(change.new) == 200
    assert change.new.endswith("…")


def test_stored_dataset_is_flattened_like_a_mapped_body():
    stored = {
        "uid": "AE",
        "sponsor_model": {"name": "m"},
        "label": "Adverse Events",
        "keys": ["STUDYID"],
        "comment": "c",
    }

    assert flatten_stored_dataset(stored) == {
        "dataset_uid": "AE",
        "label": "Adverse Events",
        "keys": ["STUDYID"],
        "comment": "c",
    }


def test_stored_variable_is_flattened_and_references_compare_as_sets():
    stored = {
        "uid": "AETERM",
        "dataset": {"uid": "AE", "ordinal": 7, "sponsor_model_name": "m"},
        "label": "Term",
        "referenced_codelists": [
            {"uid": "C2", "submission_value": "b"},
            {"uid": "C1", "submission_value": "a"},
        ],
        "referenced_terms": [],
        "role": "Topic",
    }
    flat = flatten_stored_variable(stored)
    body = {
        "dataset_uid": "AE",
        "dataset_variable_uid": "AETERM",
        "label": "Term",
        "order": 7,
        "references_codelists": ["C1", "C2"],
        "references_terms": [],
        "role": "Topic",
    }

    diff = diff_items([body], [flat], VARIABLE_KEY)

    assert flat["dataset_uid"] == "AE"
    assert flat["order"] == 7
    assert diff.unchanged == 1


def test_variable_with_different_reference_is_changed():
    stored = flatten_stored_variable(
        {
            "uid": "V",
            "dataset": {"uid": "AE", "ordinal": 1},
            "referenced_codelists": [{"uid": "C1", "submission_value": "a"}],
        }
    )
    body = {
        "dataset_uid": "AE",
        "dataset_variable_uid": "V",
        "order": 1,
        "references_codelists": ["C9"],
        "references_terms": [],
    }

    diff = diff_items([body], [stored], VARIABLE_KEY)

    assert [c.field for c in diff.changed[0].changes] == ["references_codelists"]


def test_lossy_fields_are_compared_only_when_the_stored_side_has_a_value():
    new = [
        _ds("AE", implemented_dataset_class="Events"),
        _ds("DM", implemented_dataset_class="Findings"),
        _ds("LB", implemented_dataset_class="Findings"),
    ]
    stored = [
        _ds("AE", implemented_dataset_class=None),
        _ds("DM", implemented_dataset_class="Events"),
        _ds("LB", implemented_dataset_class="Findings"),
    ]

    diff = diff_items(
        new, stored, DATASET_KEY, lossy_fields={"implemented_dataset_class"}
    )

    assert [i.key for i in diff.changed] == [("DM",)]
    assert diff.unchanged == 2


def test_dataset_sort_keys_are_not_compared():
    new = [_ds("DS", sort_keys=["A", "B", "C"], comment="x")]
    stored = [_ds("DS", sort_keys=["A", "C"], comment="x")]

    diff = diff_items(new, stored, DATASET_KEY, ignored_fields=DATASET_IGNORED_FIELDS)

    assert diff.unchanged == 1
    assert diff.added_fields == diff.removed_fields == []
