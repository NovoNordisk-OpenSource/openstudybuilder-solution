import json
from pathlib import Path
from typing import Any

from clinical_mdr_api.domains.standard_data_models.sponsor_model_import.csv_input import (
    ParsedCsv,
    parse_csv,
)
from clinical_mdr_api.domains.standard_data_models.sponsor_model_import.import_preparation import (
    CaselessMap,
    ImportContext,
)
from clinical_mdr_api.domains.standard_data_models.sponsor_model_import.schema_definition import (
    SchemaDefinition,
    parse_schema,
)

FIXTURES = Path(__file__).parent / "fixtures"
MAX_BYTES = 10 * 1024 * 1024


def fixture_text(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def fixture_json(name: str) -> Any:
    return json.loads(fixture_text(name))


def load_schema(version: int = 2) -> SchemaDefinition:
    return parse_schema(fixture_text(f"sponsor.v{version}.yaml"))


def load_csv(name: str) -> ParsedCsv:
    parsed, issues = parse_csv(
        (FIXTURES / name).read_bytes(),
        entity="test",
        file_label=name,
        max_bytes=MAX_BYTES,
    )
    assert parsed is not None, issues
    assert not [issue for issue in issues if issue.is_error], issues
    return parsed


def import_context() -> ImportContext:
    common = fixture_json("common_params.json")
    return ImportContext(
        ig_uid=common["target_data_model_catalogue"],
        ig_version_number="3.3",
        sponsor_model_version_number=common["sponsor_model_version_number"],
        library_name=common["library_name"],
        sponsor_model_name=common["sponsor_model_name"],
    )


def ct_lookups() -> tuple[CaselessMap, dict[str, CaselessMap], str]:
    data = fixture_json("ct_lookups.json")
    codelists = CaselessMap(data["codelists"].items())
    terms = {uid: CaselessMap(values.items()) for uid, values in data["terms"].items()}
    return codelists, terms, data["unresolvable_codelist"]
