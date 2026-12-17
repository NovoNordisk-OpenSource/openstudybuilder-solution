from collections.abc import Callable, Collection, Sequence
from typing import Any

from clinical_mdr_api.domains.standard_data_models.sponsor_model_import.parsers import (
    parse_bool,
    parse_date,
    parse_int,
    reverse_bool,
)
from clinical_mdr_api.domains.standard_data_models.sponsor_model_import.property_definition import (
    PropertyDefinition,
    PropertyType,
)
from clinical_mdr_api.domains.standard_data_models.sponsor_model_import.transformers import (
    get_transformer,
)

_BASE_TRANSFORMERS: dict[PropertyType, Callable[[str], Any]] = {
    PropertyType.STRING: lambda value: value or None,
    PropertyType.BOOLEAN: parse_bool,
    PropertyType.REVERSE_BOOLEAN: lambda value: reverse_bool(parse_bool(value)),
    PropertyType.INTEGER: parse_int,
    PropertyType.DATE: parse_date,
    PropertyType.LIST_SPACE_SEPARATED: lambda value: (
        value.split(" ") if value else None
    ),
    PropertyType.LIST_COMMA_SEPARATED: lambda value: (
        [item.strip() for item in value.split(",")] if value else None
    ),
}


class MissingRequiredColumnError(ValueError):
    def __init__(self, column: str) -> None:
        super().__init__(f"Required field '{column}' not found in CSV headers")
        self.column = column


def sanitize_header(header: str) -> str:
    """Field name used for columns that are not declared in the schema."""
    return header.lower().replace(" ", "_").replace("-", "_")


class RowMapper:
    """
    Maps CSV rows to API bodies for one entity, driven by property definitions.

    Behaviour is a port of the import script's ``FieldMapper.map_row_to_body``:

    - a definition whose ``condition`` is not met is skipped entirely;
    - a missing column falls back to ``default`` and only raises when the field is
      ``required`` and has no default (an *empty cell* of a required column does not);
    - an empty cell takes ``default`` when there is one (``0`` counts as a default);
    - columns not consumed by any definition are copied under their sanitized name
      when listed in ``dynamic_columns`` (``None`` means every unconsumed column,
      which is what the script does), without overwriting declared fields;
    - columns in ``ignored_columns`` are never copied.

    The column layout is fixed per file, so conditions and column positions are
    resolved once here instead of once per row.
    """

    def __init__(
        self,
        headers: Sequence[str],
        definitions: Sequence[PropertyDefinition],
        dynamic_columns: Collection[str] | None = None,
        ignored_columns: Collection[str] = (),
    ) -> None:
        self._headers = list(headers)
        first_index: dict[str, int] = {}
        for position, header in enumerate(self._headers):
            first_index.setdefault(header, position)

        self._steps: list[tuple[PropertyDefinition, int | None]] = []
        consumed: set[str] = set()
        for definition in definitions:
            if not definition.is_active(self._headers):
                continue
            column_index = first_index.get(definition.csv_field)
            if column_index is None:
                if definition.default_value is None and definition.required:
                    raise MissingRequiredColumnError(definition.csv_field)
            else:
                consumed.add(definition.csv_field)
            self._steps.append((definition, column_index))

        self._dynamic: list[tuple[str, int]] = []
        for position, header in enumerate(self._headers):
            if header in consumed or header in ignored_columns:
                continue
            if dynamic_columns is not None and header not in dynamic_columns:
                continue
            self._dynamic.append((sanitize_header(header), position))

    def map_row(self, row: Sequence[str]) -> dict[str, Any]:
        body: dict[str, Any] = {}
        row_by_header = dict(zip(self._headers, row, strict=False))

        for definition, position in self._steps:
            if position is None:
                if definition.default_value is not None:
                    body[definition.api_field] = definition.default_value
                continue

            value = row[position]
            if not value and definition.default_value is not None:
                body[definition.api_field] = definition.default_value
                continue

            if definition.transformer_name:
                transformer = get_transformer(definition.transformer_name)
                body[definition.api_field] = transformer(value, row_by_header)
            elif definition.property_type == PropertyType.CUSTOM:
                raise ValueError(
                    f"Field '{definition.csv_field}' is type 'custom' but has no "
                    "transformer"
                )
            else:
                try:
                    body[definition.api_field] = _BASE_TRANSFORMERS[
                        definition.property_type
                    ](value)
                except ValueError as exc:
                    raise ValueError(f"Column '{definition.csv_field}': {exc}") from exc

        for field_name, position in self._dynamic:
            if field_name not in body:
                value = row[position]
                body[field_name] = value or None

        return body
