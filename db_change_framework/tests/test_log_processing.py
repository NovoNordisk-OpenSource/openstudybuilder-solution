"""Unit tests for the pure log-processing layer of ``core.engine``.

These functions turn raw CDC events into the summary dict and Markdown that the
change-log is built from. They touch no database, so these tests run without a
live Neo4j — but importing ``core.engine`` still evaluates its import-time
``load_env`` calls (``DATABASE_URL`` / ``DATABASE_NAME``), so the vars must be
set. The test session sources ``.env`` before collection, so that holds here.

The synthetic CDC events below mirror the real on-disk shape (see a captured
``*.test.json``): each event is a 5-element list and ``event[4]`` is the
change-details dict with ``eventType`` (``n``/``r``), ``operation``
(``c``/``u``/``d``), and a ``state`` with ``before``/``after`` holding
``properties`` (and, for nodes, ``labels``).
"""

from db_change_framework.core.engine import (
    count_changes,
    format_dict_to_markdown,
    summarize_changes,
    trim_docstring,
)


def _node_event(operation, labels, before_props, after_props):
    """Build one node CDC event in the shape ``summarize_changes`` consumes."""
    before = (
        None if before_props is None else {"properties": before_props, "labels": labels}
    )
    after = (
        None if after_props is None else {"properties": after_props, "labels": labels}
    )
    return [
        "elementId",
        101,
        0,
        {"captureMode": "DIFF"},
        {
            "eventType": "n",
            "operation": operation,
            "labels": labels,
            "state": {"before": before, "after": after},
        },
    ]


def _rel_event(operation, rel_type):
    """Build one relationship CDC event."""
    return [
        "elementId",
        101,
        1,
        {"captureMode": "DIFF"},
        {
            "eventType": "r",
            "operation": operation,
            "type": rel_type,
            "state": {"before": {"properties": {}}, "after": None},
        },
    ]


# --------------------------------------------------------------------------- #
# summarize_changes: the top-level roll-up used to render the summary block.
# --------------------------------------------------------------------------- #
def test_summarize_changes_delete_and_update():
    changes = [
        # A deleted CorrectionDummyNode (mirrors ExampleTask1).
        _node_event("d", ["CorrectionDummyNode"], {"name": "alpha"}, None),
        # Its incident relationship, also deleted.
        _rel_event("d", "LINKS_TO"),
        # An updated Widget whose status was rewritten (mirrors ExampleTask2).
        _node_event("u", ["Widget"], {"status": "bad value"}, {"status": "good value"}),
    ]

    summary = summarize_changes(changes)

    # Node delete: counted by label, with the removed property recorded.
    assert summary["nodes"]["deleted"]["count"] == {"CorrectionDummyNode": 1}
    assert summary["nodes"]["deleted"]["properties_removed"] == {"name": 1}
    assert summary["nodes"]["deleted"]["labels_removed"] == {"CorrectionDummyNode": 1}

    # Node update: the status property is recorded as updated, not added/removed.
    assert summary["nodes"]["updated"]["count"] == {"Widget": 1}
    assert summary["nodes"]["updated"]["properties_updated"] == {"status": 1}
    assert "properties_added" not in summary["nodes"]["updated"]

    # Relationship delete: counted by type.
    assert summary["relationships"]["deleted"]["count"] == {"LINKS_TO": 1}


def test_summarize_changes_counts_repeated_labels():
    """Multiple nodes of the same label accumulate into a single count."""
    changes = [
        _node_event("u", ["Widget"], {"status": "bad value"}, {"status": "good value"}),
        _node_event("u", ["Widget"], {"status": "bad value"}, {"status": "good value"}),
    ]
    summary = summarize_changes(changes)
    assert summary["nodes"]["updated"]["count"] == {"Widget": 2}
    assert summary["nodes"]["updated"]["properties_updated"] == {"status": 2}


def test_summarize_changes_property_added():
    """A property present only in ``after`` is counted as added."""
    changes = [_node_event("u", ["Widget"], {}, {"note": "hello"})]
    summary = summarize_changes(changes)
    assert summary["nodes"]["updated"]["properties_added"] == {"note": 1}


# --------------------------------------------------------------------------- #
# count_changes: regression for the labels-loop bug (was `elif props_after[prop]
# != props_before[prop]`, referencing a stale loop var → NameError, and there is
# no such thing as an "updated" label anyway).
# --------------------------------------------------------------------------- #
def test_count_changes_label_added_without_any_properties():
    """A node that gains a label and has no properties at all.

    This is the exact shape that exposed the bug: with empty ``properties`` the
    property loops never bind ``prop``, so the old
    ``elif props_after[prop] != props_before[prop]`` raised ``NameError`` the
    moment a retained label ("Old", present before and after) reached the
    ``elif``. Post-fix the new label is recorded under ``labels_added`` and no
    ``labels_updated`` key exists.
    """
    summary = {}
    state = {
        "before": {"properties": {}, "labels": ["Old"]},
        "after": {"properties": {}, "labels": ["Old", "New"]},
    }

    count_changes(state, summary)

    assert summary.get("labels_added") == {"New": 1}
    assert "labels_updated" not in summary
    assert "properties_updated" not in summary
    assert "properties_added" not in summary


def test_count_changes_label_removed():
    summary = {}
    state = {
        "before": {"properties": {}, "labels": ["Old", "Stale"]},
        "after": {"properties": {}, "labels": ["Old"]},
    }
    count_changes(state, summary)
    assert summary.get("labels_removed") == {"Stale": 1}
    assert "labels_added" not in summary


# --------------------------------------------------------------------------- #
# format_dict_to_markdown: renders the summary dict into the indented list that
# appears under "Recorded changes:" in the Markdown.
# --------------------------------------------------------------------------- #
def test_format_dict_to_markdown_nested_indentation():
    data = {"nodes": {"updated": {"count": {"Widget": 2}}}}
    md = format_dict_to_markdown(data)
    assert md == ("- nodes:\n" "  - updated:\n" "    - count:\n" "      - Widget: 2\n")


def test_format_dict_to_markdown_skips_empty_branches():
    """An empty nested dict produces no header line (sub_text is falsy)."""
    data = {"kept": {"leaf": 1}, "empty": {}}
    md = format_dict_to_markdown(data)
    assert "- kept:" in md
    assert "- empty:" not in md


# --------------------------------------------------------------------------- #
# trim_docstring: dedents a task's docstring into the lines rendered as the
# `> ` blockquote description in the summary.
# --------------------------------------------------------------------------- #
def test_trim_docstring_dedents_and_strips_blanks():
    doc = "\n    First line.\n\n    Indented body.\n    "
    assert trim_docstring(doc) == ["First line.", "", "Indented body."]


def test_trim_docstring_empty_returns_empty_string():
    assert trim_docstring(None) == ""
    assert trim_docstring("") == ""
