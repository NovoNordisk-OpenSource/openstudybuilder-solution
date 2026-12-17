import pytest
import yaml

from clinical_mdr_api.domains.standard_data_models.sponsor_model_import.schema_check import (
    NewFieldDefinition,
    find_undeclared_columns,
    suggest_type,
    uncovered_columns,
    validate_new_fields,
)
from clinical_mdr_api.domains.standard_data_models.sponsor_model_import.schema_definition import (
    ENTITY_DATASET,
    ENTITY_DATASET_VARIABLE,
    build_schema_definition,
)
from clinical_mdr_api.tests.unit.domain.standard_data_models.sponsor_model_import.helpers import (
    fixture_text,
    load_csv,
    load_schema,
)


def test_nn03_against_schema_v2_reports_only_date_on_datasets():
    schema = load_schema(2)

    datasets = find_undeclared_columns(
        schema, ENTITY_DATASET, load_csv("datasets_nn03_sample.csv")
    )
    variables = find_undeclared_columns(
        schema, ENTITY_DATASET_VARIABLE, load_csv("variables_nn03_sample.csv")
    )

    assert [c.header for c in datasets] == ["Date"]
    assert datasets[0].default_api_field == "date"
    assert datasets[0].suggested_type == "date"
    assert datasets[0].samples[0] == "2018-11-20"
    assert 1 < len(datasets[0].samples) <= 5
    assert variables == []


def test_schema_v1_does_not_know_the_v2_columns():
    schema = load_schema(1)

    datasets = find_undeclared_columns(
        schema, ENTITY_DATASET, load_csv("datasets_nn03_sample.csv")
    )

    assert {"Subclass", "cdiscstd", "isnotcdiscstd", "Date"} <= {
        c.header for c in datasets
    }


def test_reserved_ct_columns_are_only_known_on_variables():
    schema = load_schema(2)
    dataset_csv = load_csv("datasets_nn03_sample.csv")
    with_reserved = type(dataset_csv)(
        headers=[*dataset_csv.headers, "xmlcodelist"],
        rows=[[*row, ""] for row in dataset_csv.rows],
        row_numbers=dataset_csv.row_numbers,
    )

    undeclared = find_undeclared_columns(schema, ENTITY_DATASET, with_reserved)

    assert "xmlcodelist" in [c.header for c in undeclared]


@pytest.mark.parametrize(
    ("values", "expected"),
    [
        (["Y", "", "N"], "boolean"),
        (["true", "false"], "boolean"),
        (["1", "0"], "integer"),
        (["12", "-3", ""], "integer"),
        (["12", "x"], "string"),
        (["2018-11-20", "", "2021-02-28"], "date"),
        (["2018-11-20", "2018-13-01"], "string"),
        (["2018-11-20", "20/11/2018"], "string"),
        (["2018-W01-1"], "string"),
        (["", ""], "string"),
    ],
)
def test_type_suggestion(values, expected):
    assert suggest_type(values) == expected


def _undeclared(**columns):
    return {
        ENTITY_DATASET: set(columns.get("dataset", [])),
        ENTITY_DATASET_VARIABLE: set(),
    }


def test_valid_new_field_passes_and_uncovered_columns_are_reported():
    schema = load_schema(2)
    undeclared = find_undeclared_columns(
        schema, ENTITY_DATASET, load_csv("datasets_nn03_sample.csv")
    )
    field = NewFieldDefinition(ENTITY_DATASET, "Date", "date", "string")

    assert validate_new_fields(schema, [field], _undeclared(dataset=["Date"])) == []
    assert uncovered_columns(undeclared, [field]) == []
    assert uncovered_columns(undeclared, []) == undeclared


@pytest.mark.parametrize(
    ("definition", "code"),
    [
        (NewFieldDefinition(ENTITY_DATASET, "Date", "Date"), "new_field_name"),
        (NewFieldDefinition(ENTITY_DATASET, "Date", "1date"), "new_field_name"),
        (NewFieldDefinition(ENTITY_DATASET, "Date", "label"), "new_field_name_taken"),
        (
            NewFieldDefinition(ENTITY_DATASET, "Date", "structure"),
            "new_field_name_taken",
        ),
        (NewFieldDefinition(ENTITY_DATASET, "Date", "uid"), "new_field_name_taken"),
        (NewFieldDefinition(ENTITY_DATASET, "Date", "d", "custom"), "new_field_type"),
        (
            NewFieldDefinition(ENTITY_DATASET, "Date", "d", "integer", "x"),
            "new_field_default",
        ),
        (
            NewFieldDefinition(
                ENTITY_DATASET, "Date", "d", "list_space_separated", "a"
            ),
            "new_field_default",
        ),
        (
            NewFieldDefinition(ENTITY_DATASET, "Date", "d", "date", "20/11/2018"),
            "new_field_default",
        ),
        (NewFieldDefinition(ENTITY_DATASET, "Other", "d"), "new_field_not_undeclared"),
        (NewFieldDefinition("nope", "Date", "d"), "new_field_entity"),
        (
            NewFieldDefinition(ENTITY_DATASET, "Date", "d", column_title="a\nb"),
            "new_field_title",
        ),
        (NewFieldDefinition(ENTITY_DATASET, "Date", "d", order=-1), "new_field_order"),
    ],
)
def test_invalid_new_field_definitions(definition, code):
    schema = load_schema(2)

    issues = validate_new_fields(schema, [definition], _undeclared(dataset=["Date"]))

    assert [i.code for i in issues] == [code]
    assert issues[0].severity == "error"


def test_two_new_fields_cannot_share_a_name_or_a_column():
    schema = load_schema(2)
    undeclared = _undeclared(dataset=["A", "B"])

    same_name = validate_new_fields(
        schema,
        [
            NewFieldDefinition(ENTITY_DATASET, "A", "extra"),
            NewFieldDefinition(ENTITY_DATASET, "B", "extra"),
        ],
        undeclared,
    )
    same_column = validate_new_fields(
        schema,
        [
            NewFieldDefinition(ENTITY_DATASET, "A", "one"),
            NewFieldDefinition(ENTITY_DATASET, "A", "two"),
        ],
        undeclared,
    )

    assert [i.code for i in same_name] == ["new_field_name_taken"]
    assert [i.code for i in same_column] == ["new_field_duplicate"]


def test_date_field_with_a_valid_default_is_accepted():
    schema = load_schema(2)
    field = NewFieldDefinition(ENTITY_DATASET, "Date", "start", "date", "2020-01-31")

    assert validate_new_fields(schema, [field], _undeclared(dataset=["Date"])) == []


def _schema_ignoring(entity, columns):
    raw = yaml.safe_load(fixture_text("sponsor.v2.yaml"))
    raw["entities"][entity]["ignored"] = columns
    return build_schema_definition(raw)


def test_columns_the_schema_ignores_are_not_undeclared():
    schema = _schema_ignoring(ENTITY_DATASET, ["Date"])

    datasets = find_undeclared_columns(
        schema, ENTITY_DATASET, load_csv("datasets_nn03_sample.csv")
    )

    assert datasets == []


def test_ignoring_an_undeclared_column_needs_no_field_definition():
    schema = load_schema(2)
    ignore = NewFieldDefinition(ENTITY_DATASET, "Date", "", ignore=True)
    undeclared = find_undeclared_columns(
        schema, ENTITY_DATASET, load_csv("datasets_nn03_sample.csv")
    )

    assert validate_new_fields(schema, [ignore], _undeclared(dataset=["Date"])) == []
    assert uncovered_columns(undeclared, [ignore]) == []


def test_ignoring_a_column_that_is_not_undeclared_is_refused():
    schema = load_schema(2)
    ignore = NewFieldDefinition(ENTITY_DATASET, "Label", "", ignore=True)

    issues = validate_new_fields(schema, [ignore], _undeclared(dataset=["Date"]))

    assert [i.code for i in issues] == ["new_field_not_undeclared"]
