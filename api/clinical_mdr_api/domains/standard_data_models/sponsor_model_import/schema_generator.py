import copy
import json
import re
from collections.abc import Sequence
from typing import Any

import yaml

from clinical_mdr_api.domains.standard_data_models.sponsor_model_import.schema_check import (
    NewFieldDefinition,
)
from clinical_mdr_api.domains.standard_data_models.sponsor_model_import.schema_definition import (
    declared_ui_orders,
    parse_schema,
)

_ORDER_STEP = 10
_ENTITY_INDENT = 2
_KEY_INDENT = 4
_MODEL_NAME_PATTERN = re.compile(r"^[A-Za-z0-9._-]+$")
_CONTROL_CHARS = re.compile(r"[\x00-\x1f\x7f\x85\u2028\u2029]")


class SchemaGenerationError(Exception):
    """The next schema version could not be produced safely."""


def _indent_of(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def _is_blank(line: str) -> bool:
    return not line.strip()


def _quote(value: str) -> str:
    """YAML double-quoted scalar; JSON string syntax is a valid subset."""
    return (
        json.dumps(value, ensure_ascii=False)
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
        .replace("\x85", "\\x85")
    )


def _scalar(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    return _quote(str(value))


def _comment_safe(value: str) -> str:
    return _CONTROL_CHARS.sub(" ", value)


def _render_entry(new_field: NewFieldDefinition, order: int) -> list[str]:
    lead = " " * 6
    cont = " " * 8
    lines = [
        f"{lead}- api_field: {new_field.api_field}",
        f"{cont}source_field: {_quote(new_field.source_field)}",
        f"{cont}type: {new_field.type}",
    ]
    if new_field.default is not None:
        lines.append(f"{cont}default: {_scalar(new_field.default)}")
    ui_parts = []
    if new_field.column_title:
        ui_parts.append(f"column_title: {_quote(new_field.column_title)}")
    ui_parts.append(f"default_visible: {_scalar(new_field.default_visible)}")
    ui_parts.append(f"order: {order}")
    lines.append(f"{cont}ui: {{ {', '.join(ui_parts)} }}")
    return lines


def _expected_entry(new_field: NewFieldDefinition, order: int) -> dict[str, Any]:
    ui: dict[str, Any] = {}
    if new_field.column_title:
        ui["column_title"] = new_field.column_title
    ui["default_visible"] = new_field.default_visible
    ui["order"] = order
    entry: dict[str, Any] = {
        "api_field": new_field.api_field,
        "source_field": new_field.source_field,
        "type": new_field.type,
    }
    if new_field.default is not None:
        entry["default"] = new_field.default
    entry["ui"] = ui
    return entry


def _find_entity_block(lines: list[str], entity: str) -> tuple[int, int]:
    """Return ``(entity_line, end)``; ``end`` is exclusive."""
    try:
        entities_line = next(
            i for i, line in enumerate(lines) if re.match(r"^entities:\s*(#.*)?$", line)
        )
    except StopIteration:
        raise SchemaGenerationError("No top-level 'entities:' key found.") from None
    pattern = re.compile(rf"^ {{{_ENTITY_INDENT}}}{re.escape(entity)}:\s*(#.*)?$")
    for index in range(entities_line + 1, len(lines)):
        if pattern.match(lines[index]):
            end = len(lines)
            for j in range(index + 1, len(lines)):
                if not _is_blank(lines[j]) and _indent_of(lines[j]) <= _ENTITY_INDENT:
                    end = j
                    break
            return index, end
    raise SchemaGenerationError(f"Entity '{entity}' not found in the schema text.")


def _last_content_line(lines: list[str], start: int, end: int) -> int:
    for index in range(end - 1, start - 1, -1):
        if not _is_blank(lines[index]):
            return index
    return start - 1


def _append_to_list(
    lines: list[str], entity: str, key: str, entries: list[str]
) -> list[str]:
    """Append rendered list items to ``key:`` of the entity (created when missing)."""
    entity_line, block_end = _find_entity_block(lines, entity)
    key_line = next(
        (
            i
            for i in range(entity_line + 1, block_end)
            if _indent_of(lines[i]) == _KEY_INDENT
            and lines[i].lstrip().startswith(f"{key}:")
        ),
        None,
    )
    if key_line is None:
        insert_at = _last_content_line(lines, entity_line + 1, block_end) + 1
        return [
            *lines[:insert_at],
            " " * _KEY_INDENT + f"{key}:",
            *entries,
            *lines[insert_at:],
        ]

    rest = re.sub(r"\s+#.*$", "", lines[key_line].split(":", 1)[1]).strip()
    if rest == "[]":
        lines = [
            *lines[:key_line],
            " " * _KEY_INDENT + f"{key}:",
            *lines[key_line + 1 :],
        ]
    elif rest != "":
        raise SchemaGenerationError(
            f"The '{key}' list of '{entity}' uses a flow style that cannot be "
            "edited automatically."
        )

    stop = block_end
    for index in range(key_line + 1, block_end):
        if not _is_blank(lines[index]) and _indent_of(lines[index]) <= _KEY_INDENT:
            stop = index
            break
    insert_at = _last_content_line(lines, key_line + 1, stop) + 1
    if insert_at <= key_line:
        insert_at = key_line + 1
    return lines[:insert_at] + entries + lines[insert_at:]


def generate_next_schema(
    latest_text: str,
    new_fields: Sequence[NewFieldDefinition],
    *,
    model_name: str,
) -> str:
    """
    Build schema version N+1 from the raw text of version N by appending
    ``new_fields`` to the ``extensible`` list of their entity.

    Fields flagged ``ignore`` are appended to the entity's ``ignored`` list instead.

    The existing text, comments and layout are preserved: only the version number,
    a changelog comment and the appended entries differ. The result is checked by
    parsing both texts and must equal the old document plus exactly the new
    entries, and must pass the schema validation rules.
    """
    if not new_fields:
        raise SchemaGenerationError("There are no new fields to add.")
    if not _MODEL_NAME_PATTERN.match(model_name):
        raise SchemaGenerationError(f"Unexpected model name '{model_name}'.")

    old_schema = parse_schema(latest_text)
    old_version = old_schema.schema_version
    new_version = old_version + 1
    newline = "\r\n" if "\r\n" in latest_text else "\n"
    lines = latest_text.split(newline)

    # Version bump (the number on the document and in its header comment).
    version_line = next(
        (
            i
            for i, line in enumerate(lines)
            if re.match(r"^schema_version:\s*\d+", line)
        ),
        None,
    )
    if version_line is None:
        raise SchemaGenerationError("No top-level 'schema_version:' line found.")
    lines[version_line] = re.sub(
        r"^(schema_version:\s*)\d+", rf"\g<1>{new_version}", lines[version_line]
    )
    for index in range(version_line):
        if lines[index].startswith("#") and re.search(
            rf"\bversion {old_version}\b", lines[index]
        ):
            lines[index] = re.sub(
                rf"\bversion {old_version}\b",
                f"version {new_version}",
                lines[index],
                count=1,
            )
            break

    by_entity: dict[str, list[NewFieldDefinition]] = {}
    for new_field in new_fields:
        by_entity.setdefault(new_field.entity, []).append(new_field)

    expected_entries: dict[str, list[dict[str, Any]]] = {}
    changelog = [
        (
            f"# Changes from v{old_version} -> v{new_version} "
            f"(added via UI import of {model_name}):"
        )
    ]
    expected_ignored: dict[str, list[str]] = {}
    for entity, all_fields in by_entity.items():
        fields = [f for f in all_fields if not f.ignore]
        ignored_columns = [f.source_field for f in all_fields if f.ignore]
        changes: list[str] = []
        if fields:
            existing = old_schema.entity(entity)
            next_order = max(declared_ui_orders(existing.entries), default=0)
            rendered: list[str] = [
                " " * 6 + f"# Added in v{new_version} via UI import of {model_name}."
            ]
            expected_entries[entity] = []
            for new_field in fields:
                if new_field.order is not None:
                    order = new_field.order
                else:
                    next_order += _ORDER_STEP
                    order = next_order
                rendered += _render_entry(new_field, order)
                expected_entries[entity].append(_expected_entry(new_field, order))
            lines = _append_to_list(lines, entity, "extensible", rendered)
            changes += [
                f"+ {f.api_field} ({_comment_safe(f.source_field)})" for f in fields
            ]
        if ignored_columns:
            lines = _append_to_list(
                lines,
                entity,
                "ignored",
                [" " * 6 + f"- {_quote(column)}" for column in ignored_columns],
            )
            expected_ignored[entity] = ignored_columns
            changes += [f"ignore ({_comment_safe(c)})" for c in ignored_columns]
        label = f"{entity}:".ljust(len("dataset_variable:") + 1)
        changelog.append(f"#   {label}{', '.join(changes)}")

    library_line = next(
        (i for i, line in enumerate(lines) if re.match(r"^library_name:", line)), None
    )
    if library_line is None:
        raise SchemaGenerationError("No top-level 'library_name:' line found.")
    lines = [*lines[: library_line + 1], "", *changelog, *lines[library_line + 1 :]]
    new_text = newline.join(lines)

    expected = copy.deepcopy(yaml.safe_load(latest_text))
    expected["schema_version"] = new_version
    for entity, entries in expected_entries.items():
        entity_doc = expected["entities"][entity]
        entity_doc["extensible"] = (entity_doc.get("extensible") or []) + entries
    for entity, columns in expected_ignored.items():
        entity_doc = expected["entities"][entity]
        entity_doc["ignored"] = (entity_doc.get("ignored") or []) + columns
    try:
        produced = yaml.safe_load(new_text)
    except yaml.YAMLError as exc:
        raise SchemaGenerationError(
            f"The generated schema is not valid YAML: {exc}"
        ) from exc
    if produced != expected:
        raise SchemaGenerationError(
            "The generated schema does not match the expected content; "
            "it was not published."
        )
    parse_schema(new_text)
    return new_text
