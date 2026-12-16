"""
The ported mapping must produce exactly what the import script produces.

``fixtures/golden_*.json`` were generated once by running the script's own
``FieldMapper.map_row_to_body`` and ``parse_referenced_ct`` (schema v2, include
dynamic fields) over the trimmed NN03 CSVs next to them, with the fake CT lookups in
``ct_lookups.json``. They are static on purpose: tests never import across
components.
"""

from dataclasses import replace

import pytest

from clinical_mdr_api.domains.standard_data_models.sponsor_model_import.import_preparation import (
    CaselessMap,
    parse_referenced_ct,
    prepare_datasets,
    prepare_variables,
)
from clinical_mdr_api.domains.standard_data_models.sponsor_model_import.schema_check import (
    RESERVED_CSV_COLUMNS,
    NewFieldDefinition,
)
from clinical_mdr_api.domains.standard_data_models.sponsor_model_import.schema_definition import (
    ENTITY_DATASET,
    ENTITY_DATASET_VARIABLE,
)
from clinical_mdr_api.tests.unit.domain.standard_data_models.sponsor_model_import.helpers import (
    ct_lookups,
    fixture_json,
    import_context,
    load_csv,
    load_schema,
)


def _prepare_datasets():
    schema = load_schema(2)
    parsed = load_csv("datasets_nn03_sample.csv")
    return prepare_datasets(
        parsed, schema.property_definitions(ENTITY_DATASET), import_context()
    )


def _prepare_variables(dataset_uids):
    schema = load_schema(2)
    parsed = load_csv("variables_nn03_sample.csv")
    codelists, terms, _ = ct_lookups()
    return prepare_variables(
        parsed,
        schema.property_definitions(ENTITY_DATASET_VARIABLE),
        import_context(),
        dataset_uids,
        codelists,
        lambda uid: terms.get(uid, CaselessMap()),
    )


def test_dataset_bodies_equal_script_output():
    prepared, issues = _prepare_datasets()

    assert not issues
    assert [row.body for row in prepared.rows] == fixture_json("golden_datasets.json")


def test_variable_bodies_equal_script_output():
    datasets, _ = _prepare_datasets()
    rows, issues = _prepare_variables(
        {row.body["dataset_uid"] for row in datasets.rows}
    )

    assert [issue for issue in issues if issue.is_error] == []
    assert [row.body for row in rows] == fixture_json("golden_variables.json")


def test_unresolvable_codelist_is_dropped_like_the_script_but_reported():
    datasets, _ = _prepare_datasets()
    rows, issues = _prepare_variables(
        {row.body["dataset_uid"] for row in datasets.rows}
    )
    _, _, unresolvable = ct_lookups()

    warnings = [i for i in issues if i.code == "unresolved_ct_reference"]

    assert warnings
    assert all(w.severity == "warning" and w.row for w in warnings)
    assert any(unresolvable in w.message for w in warnings)
    resolved_uids = {uid for row in rows for uid in row.body["references_codelists"]}
    assert f"CL_{unresolvable}" not in resolved_uids


def test_non_basic_datasets_get_domain_terms_with_dataset_order():
    prepared, _ = _prepare_datasets()
    golden = fixture_json("golden_datasets.json")
    expected = [
        (body["dataset_uid"], body["enrich_build_order"])
        for body in golden
        if body["is_basic_std"] is False
    ]

    assert expected
    assert [
        (term.submission_value, term.order) for term in prepared.domain_terms
    ] == expected


def _without_columns(parsed, removed):
    keep = [h for h in parsed.headers if h not in removed]
    positions = [parsed.headers.index(h) for h in keep]
    return type(parsed)(
        headers=keep,
        rows=[[row[p] for p in positions] for row in parsed.rows],
        row_numbers=parsed.row_numbers,
    )


def test_dataset_order_is_numbered_from_one_when_the_column_is_absent():
    schema = load_schema(2)
    reduced = _without_columns(
        load_csv("datasets_nn03_sample.csv"), {"enrich_build_order"}
    )

    prepared, issues = prepare_datasets(
        reduced, schema.property_definitions(ENTITY_DATASET), import_context()
    )

    assert not issues
    assert [row.body["enrich_build_order"] for row in prepared.rows] == list(
        range(1, len(prepared.rows) + 1)
    )


def test_variable_order_is_numbered_per_dataset_when_the_schema_allows_it():
    schema = load_schema(2)
    reduced = _without_columns(
        load_csv("variables_nn03_sample.csv"), {"order", "enrich_build_order"}
    )
    # In schema v2 ``order`` is required, so the script's mapper refuses a file
    # without it; numbering is only reachable when the schema relaxes that.
    definitions = [
        replace(d, required=False) if d.api_field == "order" else d
        for d in schema.property_definitions(ENTITY_DATASET_VARIABLE)
    ]
    datasets, _ = _prepare_datasets()

    rows, issues = prepare_variables(
        reduced,
        definitions,
        import_context(),
        {row.body["dataset_uid"] for row in datasets.rows},
        CaselessMap(),
        lambda uid: CaselessMap(),
    )

    assert not [i for i in issues if i.is_error]
    for dataset_uid in ("AE", "APDM"):
        orders = [r.body["order"] for r in rows if r.body["dataset_uid"] == dataset_uid]
        assert orders == list(range(1, len(orders) + 1))


def test_missing_required_column_is_a_blocking_error():
    schema = load_schema(2)
    reduced = _without_columns(load_csv("variables_nn03_sample.csv"), {"order"})

    rows, issues = prepare_variables(
        reduced,
        schema.property_definitions(ENTITY_DATASET_VARIABLE),
        import_context(),
        {"AE"},
        CaselessMap(),
        lambda uid: CaselessMap(),
    )

    assert rows == []
    assert [(i.code, i.column, i.severity) for i in issues] == [
        ("missing_required_column", "order", "error")
    ]


def test_variables_of_unknown_datasets_and_repeated_keys_are_blocking():
    schema = load_schema(2)
    parsed = load_csv("variables_nn03_sample.csv")
    doubled = type(parsed)(
        headers=parsed.headers,
        rows=[*parsed.rows, parsed.rows[0]],
        row_numbers=[*parsed.row_numbers, 999],
    )

    rows, issues = prepare_variables(
        doubled,
        schema.property_definitions(ENTITY_DATASET_VARIABLE),
        import_context(),
        {"AE"},
        CaselessMap(),
        lambda uid: CaselessMap(),
    )

    codes = {i.code for i in issues if i.is_error}
    assert codes == {"unknown_dataset", "duplicate_key"}
    assert next(i for i in issues if i.code == "duplicate_key").row == 999
    assert {r.body["dataset_uid"] for r in rows} == {"AE"}


def test_multi_codelist_and_unknown_term_rules():
    codelists = CaselessMap({"NY": "C1", "RSTESTCD": "C2", "ONCRTSCD": "C3"}.items())
    terms = {"C1": CaselessMap({"Y": "T1", "UNKNOWN": "T2"}.items())}

    multi = parse_referenced_ct(
        {"xmlcodelist_multi": "Y", "term": "(ONCRTSCD)|(rstestcd)|(MISSING)"},
        codelists,
        lambda uid: terms[uid],
    )
    star = parse_referenced_ct(
        {
            "xmlcodelist_multi": "Y",
            "term": "*",
            "xmlcodelist": "NY",
            "xmlcodelistvalues": "Y|U|ZZ",
        },
        codelists,
        lambda uid: terms[uid],
    )

    assert multi[0] == ["C3", "C2"]
    assert multi[2] == ["codelist 'MISSING' was not found"]
    assert star[0] == ["C1"]
    assert star[1] == ["T1", "T2"]
    assert star[2] == ["term 'ZZ' was not found in codelist 'NY'"]


def test_blank_xmlcodelist_is_not_a_problem():
    result = parse_referenced_ct(
        {"xmlcodelist": "", "xmlcodelist_multi": ""}, CaselessMap(), lambda uid: None
    )

    assert result == ([], [], [])


def _map_date_column(cell):
    parsed = type(load_csv("datasets_nn03_sample.csv"))(
        headers=["basic_std", "Table", "Label", "comment", "Day"],
        rows=[["Y", "AE", "Adverse", "c", cell]],
        row_numbers=[2],
    )
    definitions = [
        *load_schema(2).property_definitions(ENTITY_DATASET),
        NewFieldDefinition(
            ENTITY_DATASET, "Day", "day", "date"
        ).to_property_definition(),
    ]
    return prepare_datasets(
        parsed, definitions, import_context(), dynamic_columns=frozenset()
    )


def test_date_column_is_kept_as_iso_text_and_empty_is_none():
    kept, issues = _map_date_column("2021-03-04")
    empty, empty_issues = _map_date_column("")

    assert not issues and not empty_issues
    assert kept.rows[0].body["day"] == "2021-03-04"
    assert empty.rows[0].body["day"] is None


@pytest.mark.parametrize("cell", ["04/03/2021", "2021-02-30", "2021-W09-4", "20210304"])
def test_invalid_date_is_a_blocking_row_error_naming_the_column(cell):
    prepared, issues = _map_date_column(cell)

    assert prepared.rows == []
    assert [(i.code, i.row) for i in issues] == [("row_mapping_failed", 2)]
    assert "Column 'Day'" in issues[0].message
    assert cell in issues[0].message


def test_ignored_columns_are_not_copied_but_still_read_for_ct_references():
    datasets, _ = _prepare_datasets()
    schema = load_schema(2)
    parsed = load_csv("variables_nn03_sample.csv")
    codelists, terms, _ = ct_lookups()

    rows, _ = prepare_variables(
        parsed,
        schema.property_definitions(ENTITY_DATASET_VARIABLE),
        import_context(),
        {row.body["dataset_uid"] for row in datasets.rows},
        codelists,
        lambda uid: terms.get(uid, CaselessMap()),
        dynamic_columns=RESERVED_CSV_COLUMNS,
        ignored_columns={"xmlcodelist", "xmlcodelistvalues"},
    )

    golden = fixture_json("golden_variables.json")
    expected = [
        {k: v for k, v in body.items() if k not in ("xmlcodelist", "xmlcodelistvalues")}
        for body in golden
    ]
    assert [row.body for row in rows] == expected
    assert any(row.body["references_codelists"] for row in rows)
