from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from enum import Enum
from typing import Any


class PropertyType(Enum):
    STRING = "string"
    BOOLEAN = "boolean"
    REVERSE_BOOLEAN = "reverse_boolean"
    INTEGER = "integer"
    LIST_SPACE_SEPARATED = "list_space_separated"
    LIST_COMMA_SEPARATED = "list_comma_separated"
    DATE = "date"
    CUSTOM = "custom"


VALID_TYPES = frozenset(member.value for member in PropertyType)

# Types a user may pick for a new field. ``custom`` needs a registered transformer
# (code), so it is never user-definable.
USER_DEFINABLE_TYPES = tuple(
    member.value for member in PropertyType if member is not PropertyType.CUSTOM
)

CONDITION_KEYS = frozenset({"header_present", "header_absent"})


@dataclass(frozen=True)
class PropertyDefinition:
    """How one CSV column maps to one API body field."""

    csv_field: str
    api_field: str
    property_type: PropertyType = PropertyType.STRING
    required: bool = False
    transformer_name: str | None = None
    default_value: Any = None
    condition: Mapping[str, str] | None = None

    def is_active(self, headers: Sequence[str]) -> bool:
        if not self.condition:
            return True
        present = self.condition.get("header_present")
        if present is not None and present not in headers:
            return False
        absent = self.condition.get("header_absent")
        return absent is None or absent not in headers
