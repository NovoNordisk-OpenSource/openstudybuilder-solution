"""
Describes how a client may search and filter a listing, derived from its response model.

Each field of a response model declares its capabilities once, next to the field, through
`table_field()`. `build_table_schema()` walks the model and reports them, so that clients
do not have to hardcode which fields a search box or a column filter applies to.

A field that does not declare anything is neither searchable nor filterable.
"""

from collections.abc import Iterable
from datetime import date, datetime
from enum import StrEnum
from typing import Annotated, Any, get_origin

from pydantic import Field
from pydantic.fields import FieldInfo

from clinical_mdr_api.models.utils import BaseModel
from common.exceptions import ValidationException
from common.utils import get_field_type, get_sub_fields

TABLE_SCHEMA_KEY = "table_schema"


class SearchRole(StrEnum):
    DEFAULT = "default"
    OPT_IN = "opt_in"
    NONE = "none"


class FilterKind(StrEnum):
    FACET = "facet"
    RANGE = "range"
    NONE = "none"


class SearchMode(StrEnum):
    CONTAINS = "contains"
    WORD = "word"
    FULLTEXT = "fulltext"
    SEMANTIC = "semantic"


# Modes that rank their results: the items carry a score and come ordered by it
RANKED_SEARCH_MODES = frozenset({SearchMode.FULLTEXT, SearchMode.SEMANTIC})
SEARCH_SCORE_FIELD = "score"


class FieldType(StrEnum):
    STRING = "string"
    BOOLEAN = "boolean"
    INTEGER = "integer"
    NUMBER = "number"
    DATETIME = "datetime"
    LIST = "list"


def table_field(
    search: SearchRole = SearchRole.NONE,
    filter: FilterKind = FilterKind.NONE,  # noqa: A002
    fulltext: bool = False,
    semantic: bool = False,
    **extra: Any,
) -> dict[str, Any]:
    """
    Builds the `json_schema_extra` of a model field, declaring how it can be searched and filtered.

    :param search: `DEFAULT` fields are searched when a user types in the search box,
        `OPT_IN` fields are only searched when the user explicitly selects them.
    :param filter: How the field is offered as a filter. `FACET` is for fields with few distinct
        values, picked from a list; `RANGE` is a from-to interval.
        Searching a field is not a filter: a field searched by free text is `search`, not `filter`.
    :param fulltext: True if the field is in the full-text index, so `fulltext` search can target it.
    :param semantic: True if the field has an embedding, so `semantic` search can target it.
    :param extra: Other `json_schema_extra` entries of the field, e.g. `nullable=True`.
    """
    if (fulltext or semantic) and SearchRole(search) == SearchRole.NONE:
        raise ValueError("A full-text or semantic field must be searchable")
    return {
        **extra,
        TABLE_SCHEMA_KEY: {
            "search": SearchRole(search),
            "filter": FilterKind(filter),
            "fulltext": fulltext,
            "semantic": semantic,
        },
    }


class TableSchemaField(BaseModel):
    key: Annotated[
        str,
        Field(
            description="Dotted path of the field, as used in `filters` and `sort_by` (e.g. `name.name`)."
        ),
    ]
    type: Annotated[FieldType, Field(description="Type of the field's values.")]
    search: Annotated[
        SearchRole,
        Field(
            description="`default`: searched by default. `opt_in`: searched only when selected. `none`: not searchable."
        ),
    ]
    filter: Annotated[
        FilterKind,
        Field(
            description="`facet`: pick among few values. `range`: from-to. `none`: not filterable."
        ),
    ]
    fulltext: Annotated[
        bool, Field(description="True if full-text search can target this field.")
    ]
    semantic: Annotated[
        bool, Field(description="True if semantic search can target this field.")
    ]


class SearchModeSchema(BaseModel):
    mode: Annotated[
        SearchMode,
        Field(
            description="`contains`: case-insensitive substring. `word`: whole words only. "
            "`fulltext`: full-text index, tolerant to typos. `semantic`: closest in meaning."
        ),
    ]
    enabled: Annotated[
        bool,
        Field(
            description="False if the mode is switched off on this instance, whatever the fields."
        ),
    ]
    ranked: Annotated[
        bool,
        Field(
            description="True if the items carry a score and are ordered by decreasing score, "
            "unless the request sorts them."
        ),
    ]
    fields: Annotated[
        list[str],
        Field(description="Keys of the fields this mode can search."),
    ]


class SearchSchema(BaseModel):
    default_fields: Annotated[
        list[str],
        Field(
            description="Keys of the fields searched when `search_fields` is not provided, "
            "in the search modes that support them."
        ),
    ]
    opt_in_fields: Annotated[
        list[str],
        Field(
            description="Keys of the fields a user can choose to search in addition."
        ),
    ]
    modes: Annotated[
        list[SearchModeSchema],
        Field(
            description="The ways the listing can be searched, with the fields each one supports."
        ),
    ]
    score_field: Annotated[
        str,
        Field(
            description="Name of the field added to the items of a ranked search mode."
        ),
    ]


class TableSchema(BaseModel):
    fields: Annotated[
        list[TableSchemaField],
        Field(description="Every leaf field of the listing items."),
    ]
    search: Annotated[SearchSchema, Field()]


def _field_type(field_info: FieldInfo) -> FieldType:
    if get_sub_fields(field_info) is not None:
        return FieldType.LIST
    resolved = get_field_type(field_info.annotation)
    if get_origin(resolved) is list or resolved is list:
        return FieldType.LIST
    if resolved is bool:
        return FieldType.BOOLEAN
    if resolved is int:
        return FieldType.INTEGER
    if resolved is float:
        return FieldType.NUMBER
    if isinstance(resolved, type) and issubclass(resolved, (datetime, date)):
        return FieldType.DATETIME
    return FieldType.STRING


def _nested_model(field_info: FieldInfo) -> type[BaseModel] | None:
    # A list of models is a leaf, not a nested model
    if get_sub_fields(field_info) is not None:
        return None
    resolved = get_field_type(field_info.annotation)
    if isinstance(resolved, type) and issubclass(resolved, BaseModel):
        return resolved
    return None


def _collect_fields(model: type[BaseModel], prefix: str = "") -> list[TableSchemaField]:
    fields = []
    for name, field_info in model.model_fields.items():
        key = f"{prefix}{name}"
        nested_model = _nested_model(field_info)
        if nested_model is not None:
            fields.extend(_collect_fields(nested_model, prefix=f"{key}."))
            continue
        extra = field_info.json_schema_extra
        declared: dict[str, Any] = (
            extra.get(TABLE_SCHEMA_KEY, {}) if isinstance(extra, dict) else {}  # type: ignore[assignment]
        )
        fields.append(
            TableSchemaField(
                key=key,
                type=_field_type(field_info),
                search=declared.get("search", SearchRole.NONE),
                filter=declared.get("filter", FilterKind.NONE),
                fulltext=declared.get("fulltext", False),
                semantic=declared.get("semantic", False),
            )
        )
    return fields


def _mode_fields(mode: SearchMode, fields: list[TableSchemaField]) -> list[str]:
    searchable = [field for field in fields if field.search != SearchRole.NONE]
    if mode == SearchMode.FULLTEXT:
        return [field.key for field in searchable if field.fulltext]
    if mode == SearchMode.SEMANTIC:
        return [field.key for field in searchable if field.semantic]
    # A list field is only searchable if it was declared so, which only holds for lists of strings
    return [
        field.key
        for field in searchable
        if field.type in (FieldType.STRING, FieldType.LIST)
    ]


def build_table_schema(
    model: type[BaseModel],
    search_modes: Iterable[SearchMode] = tuple(SearchMode),
    disabled_search_modes: Iterable[SearchMode] = (),
) -> TableSchema:
    """
    Reports how the items of a listing can be searched and filtered.

    :param model: Response model of the items. Nested models are flattened to dotted keys.
    :param search_modes: The search modes the listing implements. A mode that no field supports is left out.
    :param disabled_search_modes: Implemented modes that are switched off on this instance.
    """
    fields = _collect_fields(model)
    disabled = set(disabled_search_modes)

    modes = []
    for mode in SearchMode:
        mode_fields = _mode_fields(mode, fields)
        if mode in set(search_modes) and mode_fields:
            modes.append(
                SearchModeSchema(
                    mode=mode,
                    enabled=mode not in disabled,
                    ranked=mode in RANKED_SEARCH_MODES,
                    fields=mode_fields,
                )
            )

    return TableSchema(
        fields=fields,
        search=SearchSchema(
            default_fields=[f.key for f in fields if f.search == SearchRole.DEFAULT],
            opt_in_fields=[f.key for f in fields if f.search == SearchRole.OPT_IN],
            modes=modes,
            score_field=SEARCH_SCORE_FIELD,
        ),
    )


def searchable_string_keys(model: type[BaseModel]) -> list[str]:
    """Keys of the string fields a user can search, by default or when selecting them."""
    return _mode_fields(SearchMode.CONTAINS, _collect_fields(model))


def resolve_search_fields(
    schema: TableSchema, mode: SearchMode, requested: str | None
) -> list[str]:
    """
    Returns the keys of the fields to search, after checking them against the schema.

    :param schema: Schema of the listing being searched.
    :param mode: Requested search mode.
    :param requested: Comma-separated keys of the fields to search. When omitted, the fields searched
        by default that the mode supports.
    :raises ValidationException: If the mode is not supported or switched off,
        or if a field cannot be searched with the mode.
    """
    mode_schema = next((m for m in schema.search.modes if m.mode == mode), None)
    ValidationException.raise_if(
        mode_schema is None,
        msg=f"The search mode '{mode.value}' is not supported by this listing.",
    )
    ValidationException.raise_if_not(
        mode_schema.enabled,
        msg=f"The search mode '{mode.value}' is disabled on this instance.",
    )

    if requested is None:
        fields = [
            key for key in schema.search.default_fields if key in mode_schema.fields
        ]
        ValidationException.raise_if_not(
            fields,
            msg=f"No field is searched by default with the search mode '{mode.value}', "
            f"specify `search_fields` among: {', '.join(mode_schema.fields)}.",
        )
        return fields

    fields = list(dict.fromkeys(key.strip() for key in requested.split(",")))
    unsupported = [key for key in fields if key not in mode_schema.fields]
    ValidationException.raise_if(
        unsupported,
        msg=f"Cannot search {', '.join(repr(key) for key in unsupported)} "
        f"with the search mode '{mode.value}', fields that can be searched: "
        f"{', '.join(mode_schema.fields)}.",
    )
    return fields
