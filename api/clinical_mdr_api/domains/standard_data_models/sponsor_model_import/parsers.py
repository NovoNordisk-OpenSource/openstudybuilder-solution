import re
from datetime import date

_ISO_DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TRUE_TOKENS = ("Y", "X", "true", "True", "Yes", "1")


def parse_bool(cell: str | None) -> bool | None:
    if cell is None:
        return None
    return cell in TRUE_TOKENS


def reverse_bool(value: bool | None) -> bool | None:
    if value is None:
        return None
    return not value


def parse_int(cell: str | None) -> int | None:
    if cell is None:
        return None
    try:
        return int(cell)
    except ValueError, TypeError:
        return None


def is_iso_date(value: str) -> bool:
    """Strictly YYYY-MM-DD and a real calendar day."""
    if not _ISO_DATE_PATTERN.match(value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def parse_date(cell: str | None) -> str | None:
    """A calendar date as YYYY-MM-DD text (as it is stored); empty cells are None."""
    if not cell:
        return None
    if not is_iso_date(cell):
        raise ValueError(f"'{cell}' is not a date; use the format YYYY-MM-DD")
    return cell


def parse_variable_class_name(name: str) -> str:
    return name.replace("__", "--")


_DOMAIN_CODE_LENGTH = 2
_SUFFIXED_DATASET_CLASSES = (
    "Relationship",
    "Special-Purpose",
    "Study__Reference",
    "Trial__Design",
)


def parse_dataset_class_name(class_name: str, dataset_name: str | None = None) -> str:
    class_name = class_name.replace("AP ", "")
    if dataset_name is None and len(class_name) == _DOMAIN_CODE_LENGTH:
        dataset_name = class_name
        class_name = "Special-Purpose"
    class_name = class_name.title()
    if class_name in ("Identifiers", "Timing"):
        class_name = "General Observations"
    if "Special Purpose" in class_name:
        class_name = "Special-Purpose"
    class_name = class_name.replace(" ", "__")
    if class_name in _SUFFIXED_DATASET_CLASSES:
        if dataset_name is None:
            raise ValueError(
                f"Class '{class_name}' needs a dataset name to build the class "
                "identifier, but none is available."
            )
        if dataset_name.startswith("AP"):
            dataset_name = dataset_name.replace("AP", "")
        class_name = f"{class_name}-{dataset_name}"
    return class_name
