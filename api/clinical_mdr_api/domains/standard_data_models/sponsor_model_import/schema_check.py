import re
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from clinical_mdr_api.domains.standard_data_models.sponsor_model_import.csv_input import (
    ImportIssue,
    ParsedCsv,
    error_issue,
)
from clinical_mdr_api.domains.standard_data_models.sponsor_model_import.parsers import (
    is_iso_date,
)
from clinical_mdr_api.domains.standard_data_models.sponsor_model_import.property_definition import (
    USER_DEFINABLE_TYPES,
    PropertyDefinition,
    PropertyType,
)
from clinical_mdr_api.domains.standard_data_models.sponsor_model_import.schema_definition import (
    ENTITY_DATASET,
    ENTITY_DATASET_VARIABLE,
    SchemaDefinition,
)

IMPORTABLE_ENTITIES = (ENTITY_DATASET, ENTITY_DATASET_VARIABLE)

# Variable CSV columns consumed outside the schema by the CT-reference resolution
# (``term`` is declared in the schema). They are never reported as undeclared and
# are still stored as extras under their sanitized names, like the import script does.
RESERVED_CSV_COLUMNS = frozenset(
    {"xmlcodelist", "xmlcodelist_multi", "xmlcodelistvalues"}
)

API_FIELD_PATTERN = re.compile(r"^[a-z][a-z0-9_]*$")
MAX_COLUMN_TITLE_LENGTH = 200
MAX_SAMPLES = 5

# Names that exist on the input/output models of each entity and so can never be
# used for a user-defined field, whatever the current schema declares.
RESERVED_API_FIELDS: dict[str, frozenset[str]] = {
    ENTITY_DATASET: frozenset(
        {
            "uid",
            "sponsor_model",
            "sponsor_model_name",
            "sponsor_model_version_number",
            "target_data_model_catalogue",
            "library_name",
            "dataset_uid",
            "label",
            "keys",
            "sort_keys",
            "enrich_build_order",
            "implemented_dataset_class",
        }
    ),
    ENTITY_DATASET_VARIABLE: frozenset(
        {
            "uid",
            "dataset",
            "referenced_codelists",
            "referenced_terms",
            "references_codelists",
            "references_terms",
            "sponsor_model_name",
            "sponsor_model_version_number",
            "target_data_model_catalogue",
            "library_name",
            "dataset_uid",
            "dataset_variable_uid",
            "label",
            "order",
            "implemented_parent_dataset_class",
            "implemented_variable_class",
        }
    ),
}

_BOOLEAN_TOKENS = frozenset(
    {"Y", "N", "X", "true", "false", "True", "False", "Yes", "No", "1", "0"}
)
_INTEGER_PATTERN = re.compile(r"^-?\d+$")


def default_api_field(header: str) -> str:
    """Snake_case field name proposed for an undeclared CSV column."""
    return re.sub(r"[^a-z0-9_]+", "_", header.lower()).strip("_")


def suggest_type(values: Sequence[str]) -> str:
    non_empty = [value for value in values if value != ""]
    if not non_empty:
        return PropertyType.STRING.value
    if all(is_iso_date(value) for value in non_empty):
        return PropertyType.DATE.value
    if all(value in _BOOLEAN_TOKENS for value in non_empty) and any(
        not _INTEGER_PATTERN.match(value) for value in non_empty
    ):
        return PropertyType.BOOLEAN.value
    if all(_INTEGER_PATTERN.match(value) for value in non_empty):
        return PropertyType.INTEGER.value
    return PropertyType.STRING.value


@dataclass(frozen=True)
class UndeclaredColumn:
    entity: str
    header: str
    default_api_field: str
    suggested_type: str
    samples: tuple[str, ...]


@dataclass(frozen=True)
class NewFieldDefinition:
    """A schema field the user defines for a previously undeclared CSV column."""

    entity: str
    source_field: str
    api_field: str
    type: str = PropertyType.STRING.value
    default: Any = None
    column_title: str | None = None
    default_visible: bool = False
    order: int | None = None
    # The column is not imported at all; every other option is then irrelevant.
    ignore: bool = False

    def to_property_definition(self) -> PropertyDefinition:
        return PropertyDefinition(
            csv_field=self.source_field,
            api_field=self.api_field,
            property_type=PropertyType(self.type),
            default_value=self.default,
        )


def find_undeclared_columns(
    schema: SchemaDefinition, entity: str, parsed: ParsedCsv
) -> list[UndeclaredColumn]:
    known = set(schema.entity(entity).source_fields) | set(
        schema.entity(entity).ignored
    )
    if entity == ENTITY_DATASET_VARIABLE:
        known |= RESERVED_CSV_COLUMNS
    undeclared: list[UndeclaredColumn] = []
    seen: set[str] = set()
    for position, header in enumerate(parsed.headers):
        if header in known or header in seen or not header.strip():
            continue
        seen.add(header)
        values = [row[position] for row in parsed.rows]
        samples = tuple(dict.fromkeys(value for value in values if value))[:MAX_SAMPLES]
        undeclared.append(
            UndeclaredColumn(
                entity=entity,
                header=header,
                default_api_field=default_api_field(header),
                suggested_type=suggest_type(values),
                samples=samples,
            )
        )
    return undeclared


def _coerce_default(field_type: str, default: Any) -> tuple[bool, str | None]:
    if default is None:
        return True, None
    if field_type == PropertyType.STRING.value:
        return (True, None) if isinstance(default, str) else (False, "a string")
    if field_type in (
        PropertyType.BOOLEAN.value,
        PropertyType.REVERSE_BOOLEAN.value,
    ):
        return (True, None) if isinstance(default, bool) else (False, "true or false")
    if field_type == PropertyType.INTEGER.value:
        ok = isinstance(default, int) and not isinstance(default, bool)
        return (True, None) if ok else (False, "an integer")
    if field_type == PropertyType.DATE.value:
        ok = isinstance(default, str) and is_iso_date(default)
        return (True, None) if ok else (False, "a date in the format YYYY-MM-DD")
    return False, "empty (list types cannot have a default)"


def validate_new_fields(
    schema: SchemaDefinition,
    new_fields: Sequence[NewFieldDefinition],
    undeclared: Mapping[str, Collection[str]],
) -> list[ImportIssue]:
    """
    Check user-supplied field definitions against the schema they will extend.

    ``undeclared`` maps each entity to the undeclared headers present in the CSV.
    """
    issues: list[ImportIssue] = []
    taken: dict[str, set[str]] = {
        entity: set(schema.entity(entity).api_fields) | RESERVED_API_FIELDS[entity]
        for entity in IMPORTABLE_ENTITIES
    }
    covered: dict[str, set[str]] = {entity: set() for entity in IMPORTABLE_ENTITIES}

    for definition in new_fields:
        entity = definition.entity
        column = definition.source_field

        def fail(code: str, message: str) -> None:
            issues.append(error_issue(code, message, entity, column=column))

        if entity not in IMPORTABLE_ENTITIES:
            fail("new_field_entity", f"Unknown entity '{entity}'.")
            continue
        if column not in undeclared.get(entity, ()):
            fail(
                "new_field_not_undeclared",
                f"Column '{column}' is not an undeclared column of the {entity} file.",
            )
            continue
        if column in covered[entity]:
            fail("new_field_duplicate", f"Column '{column}' is defined more than once.")
            continue
        covered[entity].add(column)

        if definition.ignore:
            continue

        if not API_FIELD_PATTERN.match(definition.api_field):
            fail(
                "new_field_name",
                f"Field name '{definition.api_field}' must be snake_case "
                "(lowercase letters, digits and underscores, starting with a letter).",
            )
        elif definition.api_field in taken[entity]:
            fail(
                "new_field_name_taken",
                f"Field name '{definition.api_field}' is already used in {entity}.",
            )
        else:
            taken[entity].add(definition.api_field)

        if definition.type not in USER_DEFINABLE_TYPES:
            fail(
                "new_field_type",
                f"Type '{definition.type}' is not allowed; use one of "
                f"{', '.join(USER_DEFINABLE_TYPES)}.",
            )
        else:
            valid, expected = _coerce_default(definition.type, definition.default)
            if not valid:
                fail(
                    "new_field_default",
                    f"Default of '{definition.api_field}' must be {expected}.",
                )
        title = definition.column_title
        if title is not None and (
            len(title) > MAX_COLUMN_TITLE_LENGTH or "\n" in title or "\r" in title
        ):
            fail(
                "new_field_title",
                f"Column title of '{definition.api_field}' must be a single line "
                f"of at most {MAX_COLUMN_TITLE_LENGTH} characters.",
            )
        if definition.order is not None and definition.order < 0:
            fail("new_field_order", "Display order must not be negative.")
    return issues


def uncovered_columns(
    undeclared: Sequence[UndeclaredColumn], new_fields: Sequence[NewFieldDefinition]
) -> list[UndeclaredColumn]:
    defined = {(field.entity, field.source_field) for field in new_fields}
    return [col for col in undeclared if (col.entity, col.header) not in defined]
