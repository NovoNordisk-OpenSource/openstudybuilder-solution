"""ISO 8601 parsing for date and datetime path and query parameters.

Path and query parameters always arrive as strings, and pydantic reads a
numeric string as Unix time: ``0.5`` becomes 1970-01-01T00:00:00.5Z and
``20240101`` becomes 1970-08-23. Add the matching marker to the parameter's
``Annotated`` metadata, for example
``Annotated[datetime | None, ISO_8601_DATETIME, Query(...)]``.
"""

from datetime import date, datetime
from typing import Any

from pydantic import BeforeValidator


def parse_iso_datetime(value: Any) -> Any:
    if not isinstance(value, str):
        return value
    try:
        return datetime.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(
            f"'{value}' is not an ISO 8601 date-time, e.g. 2024-01-01T00:00:00Z."
        ) from exc


def parse_iso_date(value: Any) -> Any:
    if not isinstance(value, str):
        return value
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(
            f"'{value}' is not an ISO 8601 date, e.g. 2024-01-01."
        ) from exc


ISO_8601_DATETIME = BeforeValidator(parse_iso_datetime)
ISO_8601_DATE = BeforeValidator(parse_iso_date)
