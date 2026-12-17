from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

import yaml

from clinical_mdr_api.domains.standard_data_models.sponsor_model_import.property_definition import (
    CONDITION_KEYS,
    VALID_TYPES,
    PropertyDefinition,
    PropertyType,
)
from clinical_mdr_api.domains.standard_data_models.sponsor_model_import.transformers import (
    is_registered,
)

ENTITY_SPONSOR_MODEL = "sponsor_model"
ENTITY_DATASET = "dataset"
ENTITY_DATASET_VARIABLE = "dataset_variable"
KNOWN_ENTITIES = (ENTITY_SPONSOR_MODEL, ENTITY_DATASET, ENTITY_DATASET_VARIABLE)

# Fields every schema must keep in ``structural``; the import cannot work without them.
REQUIRED_STRUCTURAL_FIELDS: dict[str, frozenset[str]] = {
    ENTITY_SPONSOR_MODEL: frozenset(
        {"ig_uid", "ig_version_number", "version_number", "library_name"}
    ),
    ENTITY_DATASET: frozenset(
        {
            "dataset_uid",
            "sponsor_model_name",
            "sponsor_model_version_number",
            "library_name",
            "target_data_model_catalogue",
            "implemented_dataset_class",
            "is_basic_std",
            "is_cdisc_std",
        }
    ),
    ENTITY_DATASET_VARIABLE: frozenset(
        {
            "target_data_model_catalogue",
            "dataset_uid",
            "dataset_variable_uid",
            "sponsor_model_name",
            "sponsor_model_version_number",
            "is_basic_std",
        }
    ),
}


class SchemaDefinitionError(Exception):
    """The schema text cannot be used for importing."""


@dataclass(frozen=True)
class EntitySchema:
    name: str
    structural: tuple[Mapping[str, Any], ...]
    extensible: tuple[Mapping[str, Any], ...]
    definitions: tuple[PropertyDefinition, ...] = field(default=())
    # CSV columns that are read from the file but never imported.
    ignored: tuple[str, ...] = field(default=())

    @property
    def entries(self) -> tuple[Mapping[str, Any], ...]:
        return self.structural + self.extensible

    @property
    def api_fields(self) -> frozenset[str]:
        return frozenset(entry["api_field"] for entry in self.entries)

    @property
    def source_fields(self) -> frozenset[str]:
        """Every CSV column the schema reads, conditional entries included."""
        return frozenset(
            entry["source_field"] for entry in self.entries if "source_field" in entry
        )


@dataclass(frozen=True)
class SchemaDefinition:
    schema_version: int
    library_name: str
    entities: Mapping[str, EntitySchema]

    def entity(self, name: str) -> EntitySchema:
        return self.entities[name]

    def property_definitions(self, entity_name: str) -> list[PropertyDefinition]:
        return list(self.entities[entity_name].definitions)


def _error(message: str) -> SchemaDefinitionError:
    return SchemaDefinitionError(f"Invalid sponsor model schema: {message}")


def _validate_entry(entity_name: str, entry: Mapping[str, Any]) -> None:
    api_field = entry["api_field"]
    if entry.get("source") == "injected":
        if "source_field" in entry:
            raise _error(
                f"entity '{entity_name}': injected field '{api_field}' must not "
                "have a source_field"
            )
        return
    if "source_field" not in entry:
        raise _error(
            f"entity '{entity_name}': field '{api_field}' has neither "
            "'source_field' nor source: injected"
        )
    property_type = entry.get("type")
    if property_type not in VALID_TYPES:
        raise _error(
            f"entity '{entity_name}': field '{api_field}' has invalid type "
            f"'{property_type}'"
        )
    transformer = entry.get("transformer")
    if property_type == PropertyType.CUSTOM.value:
        if not transformer:
            raise _error(
                f"entity '{entity_name}': field '{api_field}' is type 'custom' "
                "but has no transformer"
            )
        if not is_registered(transformer):
            raise _error(
                f"entity '{entity_name}': field '{api_field}' references unknown "
                f"transformer '{transformer}'"
            )
    elif transformer:
        raise _error(
            f"entity '{entity_name}': field '{api_field}' sets a transformer but "
            "is not type 'custom'"
        )
    condition = entry.get("condition")
    if condition is not None and (
        not isinstance(condition, dict) or not set(condition) <= CONDITION_KEYS
    ):
        raise _error(
            f"entity '{entity_name}': field '{api_field}' has invalid condition "
            f"{condition!r}"
        )


def _validate_entity(entity_name: str, raw_entity: Any) -> EntitySchema:
    if not isinstance(raw_entity, dict):
        raise _error(f"entity '{entity_name}' must be a mapping")
    structural = raw_entity.get("structural") or []
    extensible = raw_entity.get("extensible") or []
    if not isinstance(structural, list) or not isinstance(extensible, list):
        raise _error(f"entity '{entity_name}': structural/extensible must be lists")

    missing = REQUIRED_STRUCTURAL_FIELDS[entity_name] - {
        entry.get("api_field") for entry in structural if isinstance(entry, dict)
    }
    if missing:
        raise _error(
            f"entity '{entity_name}': structural is missing required field(s): "
            f"{sorted(missing)}"
        )

    ignored = raw_entity.get("ignored") or []
    if not isinstance(ignored, list) or not all(
        isinstance(column, str) and column.strip() for column in ignored
    ):
        raise _error(f"entity '{entity_name}': ignored must be a list of column names")
    if len(set(ignored)) != len(ignored):
        raise _error(f"entity '{entity_name}': ignored lists a column more than once")
    if ignored and entity_name == ENTITY_SPONSOR_MODEL:
        raise _error(
            f"entity '{entity_name}' has no CSV file, so it cannot ignore columns"
        )

    entries = structural + extensible
    for entry in entries:
        if not isinstance(entry, dict):
            raise _error(f"entity '{entity_name}': every entry must be a mapping")
        if "api_field" not in entry:
            raise _error(f"entity '{entity_name}': an entry is missing 'api_field'")

    # A repeated api_field is only legal for mutually-exclusive derivations, which
    # the schema marks with a ``condition`` on every occurrence.
    by_api_field: dict[str, list[Mapping[str, Any]]] = {}
    for entry in entries:
        by_api_field.setdefault(entry["api_field"], []).append(entry)
    for api_field, occurrences in by_api_field.items():
        if len(occurrences) > 1 and not all("condition" in e for e in occurrences):
            raise _error(
                f"entity '{entity_name}': duplicate api_field '{api_field}' "
                "without mutually-exclusive conditions"
            )

    for entry in entries:
        _validate_entry(entity_name, entry)

    both = set(ignored) & {e["source_field"] for e in entries if "source_field" in e}
    if both:
        raise _error(
            f"entity '{entity_name}': column(s) {sorted(both)} are both mapped to a "
            "field and ignored"
        )

    definitions = tuple(
        PropertyDefinition(
            csv_field=entry["source_field"],
            api_field=entry["api_field"],
            property_type=PropertyType(entry["type"]),
            required=bool(entry.get("required", False)),
            transformer_name=entry.get("transformer"),
            default_value=entry.get("default"),
            condition=entry.get("condition") or None,
        )
        for entry in entries
        if "source_field" in entry
    )
    return EntitySchema(
        name=entity_name,
        structural=tuple(structural),
        extensible=tuple(extensible),
        definitions=definitions,
        ignored=tuple(ignored),
    )


def build_schema_definition(raw: Any) -> SchemaDefinition:
    if not isinstance(raw, dict):
        raise _error("top-level document must be a mapping")
    schema_version = raw.get("schema_version")
    if not isinstance(schema_version, int) or isinstance(schema_version, bool):
        raise _error("'schema_version' must be present and an integer")
    library_name = raw.get("library_name")
    if not isinstance(library_name, str) or not library_name.strip():
        raise _error("'library_name' must be present and a non-empty string")
    raw_entities = raw.get("entities")
    if not isinstance(raw_entities, dict):
        raise _error("'entities' must be a mapping")

    entities: dict[str, EntitySchema] = {}
    for entity_name in KNOWN_ENTITIES:
        if entity_name not in raw_entities:
            raise _error(f"missing entity '{entity_name}'")
        entities[entity_name] = _validate_entity(entity_name, raw_entities[entity_name])
    return SchemaDefinition(
        schema_version=schema_version, library_name=library_name, entities=entities
    )


def parse_schema(text: str) -> SchemaDefinition:
    try:
        raw = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise SchemaDefinitionError(
            f"Failed to parse sponsor model schema: {exc}"
        ) from exc
    return build_schema_definition(raw)


def declared_ui_orders(entries: Sequence[Mapping[str, Any]]) -> list[int]:
    return [
        entry["ui"]["order"]
        for entry in entries
        if isinstance(entry.get("ui"), dict)
        and isinstance(entry["ui"].get("order"), int)
    ]
