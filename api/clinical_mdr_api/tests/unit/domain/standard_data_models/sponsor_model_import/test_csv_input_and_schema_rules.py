import pytest
import yaml

from clinical_mdr_api.domains.standard_data_models.sponsor_model_import.csv_input import (
    parse_csv,
)
from clinical_mdr_api.domains.standard_data_models.sponsor_model_import.schema_definition import (
    SchemaDefinitionError,
    build_schema_definition,
    parse_schema,
)
from clinical_mdr_api.tests.unit.domain.standard_data_models.sponsor_model_import.helpers import (
    MAX_BYTES,
    fixture_text,
)


def _parse(content: bytes, max_bytes: int = MAX_BYTES):
    return parse_csv(
        content, entity="dataset", file_label="datasets file", max_bytes=max_bytes
    )


def test_bom_is_stripped_from_the_first_header():
    parsed, issues = _parse(b"\xef\xbb\xbfTable,Label\nAE,Adverse\n")

    assert issues == []
    assert parsed.headers == ["Table", "Label"]
    assert parsed.rows == [["AE", "Adverse"]]
    assert parsed.row_numbers == [2]


@pytest.mark.parametrize(
    ("content", "code"),
    [
        (b"", "file_empty"),
        (b"  \n\n", "file_empty"),
        (b"Table,Label\n", "file_no_data"),
        (b"Table,Label\n,\n\n", "file_no_data"),
        (b"\xff\xfe\x00bad", "file_encoding"),
    ],
)
def test_unusable_files(content, code):
    _, issues = _parse(content)

    assert code in {i.code for i in issues}
    assert all(i.severity == "error" for i in issues)


def test_oversized_file_is_refused():
    parsed, issues = _parse(b"a,b\n1,2\n", max_bytes=3)

    assert parsed is None
    assert [i.code for i in issues] == ["file_too_large"]


def test_ragged_rows_and_duplicate_headers_are_reported_with_line_numbers():
    parsed, issues = _parse(
        b"Table,Label,Table\nAE,Adverse,x\nDM,Demographics\nLB,Labs,y,z\n"
    )

    by_code = {i.code: i for i in issues}
    assert by_code["duplicate_header"].column == "Table"
    shape_rows = [i.row for i in issues if i.code == "row_shape"]
    assert shape_rows == [3, 4]
    assert parsed.rows == [["AE", "Adverse", "x"]]


def test_blank_rows_and_quoted_multiline_cells():
    parsed, issues = _parse(b'Table,Label\nAE,"two\nlines"\n,\n\nDM,Demo\n')

    assert issues == []
    assert parsed.rows == [["AE", "two\nlines"], ["DM", "Demo"]]
    assert parsed.row_numbers == [3, 6]


def test_empty_header_name_is_reported():
    _, issues = _parse(b"Table,,Label\nAE,x,y\n")

    assert "empty_header" in {i.code for i in issues}


def _raw():
    return yaml.safe_load(fixture_text("sponsor.v2.yaml"))


def test_real_schemas_pass_validation():
    assert parse_schema(fixture_text("sponsor.v1.yaml")).schema_version == 1
    assert parse_schema(fixture_text("sponsor.v2.yaml")).schema_version == 2


def _break(mutator):
    raw = _raw()
    mutator(raw)
    return raw


@pytest.mark.parametrize(
    ("mutator", "message"),
    [
        (lambda r: r.pop("schema_version"), "'schema_version' must be present"),
        (lambda r: r.update(schema_version=True), "'schema_version' must be present"),
        (lambda r: r.update(library_name=""), "'library_name' must be present"),
        (lambda r: r["entities"].pop("dataset"), "missing entity 'dataset'"),
        (lambda r: r.update(entities=[]), "'entities' must be a mapping"),
        (
            lambda r: r["entities"]["dataset"]["structural"].pop(4),
            "structural is missing required field(s)",
        ),
        (
            lambda r: r["entities"]["dataset"]["extensible"].append(
                {"source_field": "x"}
            ),
            "missing 'api_field'",
        ),
        (
            lambda r: r["entities"]["dataset"]["extensible"].append(
                {"api_field": "label", "source_field": "L", "type": "string"}
            ),
            "duplicate api_field 'label'",
        ),
        (
            lambda r: r["entities"]["dataset"]["extensible"].append(
                {"api_field": "n", "source": "injected", "source_field": "x"}
            ),
            "must not have a source_field",
        ),
        (
            lambda r: r["entities"]["dataset"]["extensible"].append({"api_field": "n"}),
            "neither 'source_field' nor source: injected",
        ),
        (
            lambda r: r["entities"]["dataset"]["extensible"].append(
                {"api_field": "n", "source_field": "N", "type": "weird"}
            ),
            "invalid type 'weird'",
        ),
        (
            lambda r: r["entities"]["dataset"]["extensible"].append(
                {"api_field": "n", "source_field": "N", "type": "custom"}
            ),
            "is type 'custom' but has no transformer",
        ),
        (
            lambda r: r["entities"]["dataset"]["extensible"].append(
                {
                    "api_field": "n",
                    "source_field": "N",
                    "type": "custom",
                    "transformer": "nope",
                }
            ),
            "unknown transformer 'nope'",
        ),
        (
            lambda r: r["entities"]["dataset"]["extensible"].append(
                {
                    "api_field": "n",
                    "source_field": "N",
                    "type": "string",
                    "transformer": "dataset_class",
                }
            ),
            "sets a transformer but is not type 'custom'",
        ),
        (
            lambda r: r["entities"]["dataset"]["extensible"].append(
                {
                    "api_field": "n",
                    "source_field": "N",
                    "type": "string",
                    "condition": {"x": "y"},
                }
            ),
            "invalid condition",
        ),
    ],
)
def test_schema_validation_rules(mutator, message):
    with pytest.raises(
        SchemaDefinitionError, match=message.replace("(", r"\(").replace(")", r"\)")
    ):
        build_schema_definition(_break(mutator))


def test_unparseable_yaml_is_reported():
    with pytest.raises(SchemaDefinitionError, match="Failed to parse"):
        parse_schema("a: [unclosed")


def _with_ignored(entity, ignored):
    raw = _raw()
    raw["entities"][entity]["ignored"] = ignored
    return raw


def test_ignored_columns_are_part_of_the_entity_schema():
    schema = build_schema_definition(_with_ignored("dataset", ["Date", "Old Col"]))

    assert schema.entity("dataset").ignored == ("Date", "Old Col")
    assert schema.entity("dataset_variable").ignored == ()


@pytest.mark.parametrize(
    ("entity", "ignored", "message"),
    [
        ("dataset", "Date", "ignored must be a list of column names"),
        ("dataset", ["Date", ""], "ignored must be a list of column names"),
        ("dataset", [3], "ignored must be a list of column names"),
        ("dataset", ["Date", "Date"], "ignored lists a column more than once"),
        ("dataset", ["Label"], "both mapped to a field and ignored"),
        ("sponsor_model", ["x"], "has no CSV file"),
    ],
)
def test_invalid_ignored_lists(entity, ignored, message):
    with pytest.raises(SchemaDefinitionError, match=message):
        build_schema_definition(_with_ignored(entity, ignored))
