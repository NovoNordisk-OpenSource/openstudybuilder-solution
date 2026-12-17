import pytest
import yaml

from clinical_mdr_api.domains.standard_data_models.sponsor_model_import.schema_check import (
    NewFieldDefinition,
)
from clinical_mdr_api.domains.standard_data_models.sponsor_model_import.schema_definition import (
    ENTITY_DATASET,
    ENTITY_DATASET_VARIABLE,
    parse_schema,
)
from clinical_mdr_api.domains.standard_data_models.sponsor_model_import.schema_generator import (
    SchemaGenerationError,
    generate_next_schema,
)
from clinical_mdr_api.tests.unit.domain.standard_data_models.sponsor_model_import.helpers import (
    fixture_text,
)

MODEL = "sdtmig_mastermodel_3.3_NN04"


def _generate(fields, text=None):
    return generate_next_schema(
        text or fixture_text("sponsor.v2.yaml"), fields, model_name=MODEL
    )


def test_v2_plus_date_is_a_valid_v3_that_keeps_every_existing_line():
    old = fixture_text("sponsor.v2.yaml")

    new = _generate([NewFieldDefinition(ENTITY_DATASET, "Date", "date", "string")], old)

    parsed = parse_schema(new)
    assert parsed.schema_version == 3
    date = parsed.entity(ENTITY_DATASET).extensible[-1]
    assert date["api_field"] == "date"
    assert date["source_field"] == "Date"
    assert date["ui"]["order"] == 190
    assert "# Sponsor library field schema - version 3." in new
    assert f"# Changes from v2 -> v3 (added via UI import of {MODEL}):" in new
    assert "# Changes from v1 (SDTMIG 3.2) -> v2 (SDTMIG 3.3):" in new
    removed = [line for line in old.splitlines() if line not in new.splitlines()]
    assert removed == [
        "# Sponsor library field schema - version 2.",
        "schema_version: 2",
    ]
    assert new.endswith("\n") == old.endswith("\n")


def test_entries_land_in_their_own_entity_with_all_options():
    new = _generate(
        [
            NewFieldDefinition(ENTITY_DATASET, "Date", "date"),
            NewFieldDefinition(
                ENTITY_DATASET_VARIABLE,
                "Var Weight",
                "var_weight",
                "integer",
                default=5,
                column_title="Weight",
                default_visible=True,
                order=7,
            ),
        ]
    )

    parsed = parse_schema(new)
    variable = parsed.entity(ENTITY_DATASET_VARIABLE).extensible[-1]
    assert variable == {
        "api_field": "var_weight",
        "source_field": "Var Weight",
        "type": "integer",
        "default": 5,
        "ui": {"column_title": "Weight", "default_visible": True, "order": 7},
    }
    assert parsed.entity(ENTITY_DATASET).extensible[-1]["api_field"] == "date"
    assert "var_weight" not in {
        e["api_field"] for e in parsed.entity(ENTITY_DATASET).extensible
    }


def test_hostile_header_text_stays_inert():
    hostile = 'x"\nschema_version: 99\n#\u2028y: [z'

    new = _generate([NewFieldDefinition(ENTITY_DATASET, hostile, "hostile")])

    parsed = yaml.safe_load(new)
    assert parsed["schema_version"] == 3
    assert (
        parsed["entities"][ENTITY_DATASET]["extensible"][-1]["source_field"] == hostile
    )
    assert "\u2028" not in new
    assert "\nschema_version: 99" not in new


def test_empty_extensible_list_and_missing_key():
    base = fixture_text("sponsor.v2.yaml")
    start = base.index("\n  dataset_variable:")
    ext = base.index("    extensible:", start)
    emptied = base[:ext] + "    extensible: []\n"
    no_key = base[:ext].rstrip("\n") + "\n"

    for text in (emptied, no_key):
        new = _generate(
            [NewFieldDefinition(ENTITY_DATASET_VARIABLE, "Foo", "foo")], text
        )
        extensible = parse_schema(new).entity(ENTITY_DATASET_VARIABLE).extensible
        assert [e["api_field"] for e in extensible] == ["foo"]


def test_crlf_line_endings_are_preserved():
    crlf = fixture_text("sponsor.v2.yaml").replace("\n", "\r\n")

    new = _generate([NewFieldDefinition(ENTITY_DATASET, "Date", "date")], crlf)

    assert "\n" not in new.replace("\r\n", "")
    assert parse_schema(new).schema_version == 3


def test_nothing_to_add_and_bad_model_name_are_refused():
    with pytest.raises(SchemaGenerationError):
        _generate([])
    with pytest.raises(SchemaGenerationError):
        generate_next_schema(
            fixture_text("sponsor.v2.yaml"),
            [NewFieldDefinition(ENTITY_DATASET, "Date", "date")],
            model_name="bad\nname",
        )


def test_unsupported_flow_style_extensible_is_refused_not_corrupted():
    base = fixture_text("sponsor.v2.yaml")
    start = base.index("\n  dataset_variable:")
    ext = base.index("    extensible:", start)
    flow = (
        base[:ext]
        + "    extensible: [ { api_field: a, source_field: a, type: string } ]\n"
    )

    with pytest.raises(SchemaGenerationError, match="flow style"):
        _generate([NewFieldDefinition(ENTITY_DATASET_VARIABLE, "Foo", "foo")], flow)


def test_a_date_field_is_written_and_stays_a_valid_schema():
    new = _generate(
        [
            NewFieldDefinition(
                ENTITY_DATASET, "Date", "start", "date", default="2020-01-31"
            )
        ]
    )

    entry = parse_schema(new).entity(ENTITY_DATASET).extensible[-1]
    assert (entry["type"], entry["default"]) == ("date", "2020-01-31")


def test_an_ignored_column_is_added_to_the_ignored_list_only():
    new = _generate(
        [
            NewFieldDefinition(ENTITY_DATASET, "Date", "", ignore=True),
            NewFieldDefinition(ENTITY_DATASET, "Note", "note"),
            NewFieldDefinition(ENTITY_DATASET_VARIABLE, "Old Col", "", ignore=True),
        ]
    )

    parsed = parse_schema(new)
    assert parsed.entity(ENTITY_DATASET).ignored == ("Date",)
    assert parsed.entity(ENTITY_DATASET_VARIABLE).ignored == ("Old Col",)
    assert parsed.entity(ENTITY_DATASET).extensible[-1]["api_field"] == "note"
    assert "date" not in {e["api_field"] for e in parsed.entity(ENTITY_DATASET).entries}
    assert "ignore (Date)" in new
    assert "# Changes from v1 (SDTMIG 3.2) -> v2 (SDTMIG 3.3):" in new


def test_ignoring_extends_an_existing_ignored_list_and_an_empty_one():
    base = fixture_text("sponsor.v2.yaml")
    filled = base.replace(
        "  dataset:\n    structural:",
        '  dataset:\n    ignored:\n      - "First"\n    structural:',
        1,
    )
    emptied = base.replace(
        "  dataset:\n    structural:", "  dataset:\n    ignored: []\n    structural:", 1
    )

    for text, expected in ((filled, ("First", "Date")), (emptied, ("Date",))):
        new = _generate(
            [NewFieldDefinition(ENTITY_DATASET, "Date", "", ignore=True)], text
        )
        assert parse_schema(new).entity(ENTITY_DATASET).ignored == expected


def test_an_ignored_column_with_hostile_text_stays_inert():
    hostile = 'x"\nschema_version: 99'

    new = _generate([NewFieldDefinition(ENTITY_DATASET, hostile, "", ignore=True)])

    assert yaml.safe_load(new)["entities"][ENTITY_DATASET]["ignored"] == [hostile]
    assert yaml.safe_load(new)["schema_version"] == 3
