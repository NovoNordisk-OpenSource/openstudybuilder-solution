from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

MAX_DISPLAY_LENGTH = 200

# Fields that always differ between two versions by construction (they carry the
# model's own identity) and so are never compared.
IDENTITY_FIELDS = frozenset(
    {
        "target_data_model_catalogue",
        "sponsor_model_name",
        "sponsor_model_version_number",
        "library_name",
    }
)

# Dataset sort keys are only linked when the variable already exists as the dataset is
# created, so what is stored can be shorter than what the CSV lists. They cannot be
# compared reliably and are left out of the diff.
DATASET_IGNORED_FIELDS = IDENTITY_FIELDS | {"sort_keys"}

# A row whose only differences are these is reported as "reordered", because
# inserting one variable shifts the order of every later one in its dataset.
ORDER_FIELDS = frozenset({"order", "enrich_build_order"})

# Fields the stored projection cannot always give back (e.g. a class name is only
# stored as a link when that class exists). They are compared only when the stored
# side has a value, so a real change is still found but a missing link is not
# reported as a change.
DATASET_LOSSY_FIELDS = frozenset({"implemented_dataset_class"})
VARIABLE_LOSSY_FIELDS = frozenset(
    {"implemented_parent_dataset_class", "implemented_variable_class"}
)

DATASET_KEY = ("dataset_uid",)
VARIABLE_KEY = ("dataset_uid", "dataset_variable_uid")


@dataclass(frozen=True)
class FieldChange:
    field: str
    old: str | None
    new: str | None


@dataclass(frozen=True)
class ItemRef:
    key: tuple[str, ...]
    label: str | None = None


@dataclass(frozen=True)
class ChangedItem:
    key: tuple[str, ...]
    label: str | None
    changes: tuple[FieldChange, ...]


@dataclass
class EntityDiff:
    new: list[ItemRef] = field(default_factory=list)
    removed: list[ItemRef] = field(default_factory=list)
    changed: list[ChangedItem] = field(default_factory=list)
    reordered: list[ChangedItem] = field(default_factory=list)
    unchanged: int = 0
    added_fields: list[str] = field(default_factory=list)
    removed_fields: list[str] = field(default_factory=list)


def normalize_value(value: Any) -> Any:
    """Canonical form used only for comparison: absent, empty and None are equal,
    list order and repeated list items are irrelevant."""
    if value is None or (isinstance(value, str) and value == ""):
        return None
    if isinstance(value, list | tuple | set | frozenset):
        items = [normalize_value(item) for item in value]
        items = [item for item in items if item is not None]
        if not items:
            return None
        return tuple(
            sorted(set(items), key=lambda item: (type(item).__name__, str(item)))
        )
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


def display_value(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, list | tuple | set | frozenset):
        text = ", ".join(str(item) for item in value)
    else:
        text = str(value)
    if len(text) > MAX_DISPLAY_LENGTH:
        return text[: MAX_DISPLAY_LENGTH - 1] + "…"
    return text


def flatten_stored_dataset(item: Mapping[str, Any]) -> dict[str, Any]:
    """Shape a stored dataset (API projection) like a mapped CSV body."""
    flat = {k: v for k, v in item.items() if k not in ("uid", "sponsor_model")}
    flat["dataset_uid"] = item.get("uid")
    return flat


def flatten_stored_variable(item: Mapping[str, Any]) -> dict[str, Any]:
    """Shape a stored variable (API projection) like a mapped CSV body."""
    dataset = item.get("dataset") or {}
    flat = {
        k: v
        for k, v in item.items()
        if k not in ("uid", "dataset", "referenced_codelists", "referenced_terms")
    }
    flat["dataset_variable_uid"] = item.get("uid")
    flat["dataset_uid"] = dataset.get("uid")
    flat["order"] = dataset.get("ordinal")
    flat["references_codelists"] = [
        ref["uid"] for ref in item.get("referenced_codelists") or []
    ]
    flat["references_terms"] = [
        ref["uid"] for ref in item.get("referenced_terms") or []
    ]
    return flat


def _key_of(item: Mapping[str, Any], key_fields: Sequence[str]) -> tuple[str, ...]:
    return tuple(str(item.get(name)) for name in key_fields)


def diff_items(
    new_items: Sequence[Mapping[str, Any]],
    stored_items: Sequence[Mapping[str, Any]],
    key_fields: Sequence[str],
    *,
    ignored_fields: Collection[str] = IDENTITY_FIELDS,
    order_fields: Collection[str] = ORDER_FIELDS,
    lossy_fields: Collection[str] = (),
) -> EntityDiff:
    """
    Compare mapped import bodies with the flattened stored rows of the previous
    version, matched on ``key_fields``.

    A field is compared only when both sides carry it. Fields present on one side
    only come from a schema difference, so they are reported once in
    ``added_fields`` / ``removed_fields`` instead of marking every row changed.
    """
    skipped = set(ignored_fields) | set(key_fields)
    new_by_key = {_key_of(item, key_fields): item for item in new_items}
    stored_by_key = {_key_of(item, key_fields): item for item in stored_items}

    new_fields = {name for item in new_items for name in item} - skipped
    stored_fields = {name for item in stored_items for name in item} - skipped
    common_fields = sorted(new_fields & stored_fields)

    result = EntityDiff(
        added_fields=sorted(new_fields - stored_fields),
        removed_fields=sorted(stored_fields - new_fields),
    )

    for key, new_item in new_by_key.items():
        stored_item = stored_by_key.get(key)
        if stored_item is None:
            result.new.append(ItemRef(key, new_item.get("label")))
            continue
        changes = tuple(
            FieldChange(
                name,
                display_value(stored_item.get(name)),
                display_value(new_item.get(name)),
            )
            for name in common_fields
            if normalize_value(new_item.get(name))
            != normalize_value(stored_item.get(name))
            and not (
                name in lossy_fields and normalize_value(stored_item.get(name)) is None
            )
        )
        if not changes:
            result.unchanged += 1
            continue
        changed = ChangedItem(key, new_item.get("label"), changes)
        if all(change.field in order_fields for change in changes):
            result.reordered.append(changed)
        else:
            result.changed.append(changed)

    for key, stored_item in stored_by_key.items():
        if key not in new_by_key:
            result.removed.append(ItemRef(key, stored_item.get("label")))
    return result
