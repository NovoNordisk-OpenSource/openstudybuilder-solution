"""
Query parameters of the listings that can be searched, described by their table schema
(see clinical_mdr_api/models/table_schema.py).
"""

from typing import Annotated

from fastapi import Query

from clinical_mdr_api.models.table_schema import SearchMode

SEARCH_QUERY = Annotated[
    str | None,
    Query(
        description="The text to look for, among the fields given by `search_fields`, "
        "in the way given by `search_mode`. Applies in addition to `filters`. "
        "The fields that can be searched are described by the `table-schema` endpoint of the listing.",
        min_length=1,
    ),
]

SEARCH_FIELDS_QUERY = Annotated[
    str | None,
    Query(
        description="Comma-separated keys of the fields to search (e.g. `name.name,attributes.nci_preferred_name`). "
        "Defaults to the fields searched by default that the `search_mode` supports. "
        "Only used with `search`.",
    ),
]

SEARCH_MODE_QUERY = Annotated[
    SearchMode,
    Query(
        description="How to search. `contains`: case-insensitive substring. "
        "`word`: case-insensitive, whole words only. "
        "`fulltext`: full-text index, tolerant to typos; ranked. "
        "`semantic`: closest in meaning, using vector embeddings; ranked. "
        "The ranked modes add a `score` to the items and order them by decreasing score unless `sort_by` is provided; "
        "they only consider the best matches, whose number is configured by the "
        "'fulltext_search_max_results' and 'semantic_search_max_results' global application preferences, "
        "the scope and `filters` are applied to these matches, so fewer results can be returned "
        "(a search limited to a codelist ranks the terms of the codelist itself). "
        "Only used with `search`.",
    ),
]
