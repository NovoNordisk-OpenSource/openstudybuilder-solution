"""End-to-end assertions on the artifacts the framework generates.

Runs a real correction through ``task.run`` (the ``capture_changes`` path)
against the live Neo4j and then asserts the *content* of both artifacts the
framework exists to produce:

* the CDC change-log JSON — proving the real before/after deltas were captured;
* the Markdown ``summary.<label>.md`` — proving the roll-up and verify status
  render.

Output is redirected to a pytest ``tmp_path`` by monkeypatching
``engine.CHANGE_LOG_DIR`` (the writers read that module global at call time), so
these tests neither depend on nor pollute the repo's ``correction_change_logs/``.
"""

import json
from pathlib import Path

import pytest

from db_change_framework.core import engine
from db_change_framework.core.engine import (
    get_db_driver,
    run_cypher_query,
    save_md_title,
)
from db_change_framework.core.log import get_logger
from db_change_framework.testing.db import clear_db
from examples.example_batch import Batch
from examples.example_task_2 import CORRECTION as FIX_WIDGET_STATUS

LABEL = "logtest"


@pytest.fixture
def logs_dir(tmp_path, monkeypatch):
    """Redirect change-log output (JSON + summary md) to a temp dir."""
    monkeypatch.setattr(engine, "CHANGE_LOG_DIR", str(tmp_path))
    return tmp_path


def _seed_widgets(driver, task):
    clear_db()
    run_cypher_query(
        driver,
        """
        CREATE (:Widget {name: 'w1', status: $bad})
        CREATE (:Widget {name: 'w2', status: $bad})
        CREATE (:Widget {name: 'w3', status: $good})
        CREATE (:Gadget {name: 'g1', status: $bad})
        """,
        params={"bad": task.BAD_VALUE, "good": task.GOOD_VALUE},
    )


def test_change_log_json_captures_before_after(logs_dir):
    """The JSON records the actual property deltas, not just 'a file exists'."""
    task = FIX_WIDGET_STATUS
    driver = get_db_driver()
    log = get_logger("test_change_logs")

    _seed_widgets(driver, task)
    changed = task.run(driver, log, LABEL)
    assert changed is True

    json_path = Path(logs_dir) / f"{task.name}.{LABEL}.json"
    assert json_path.exists(), f"change-log JSON not written to {json_path}"
    changes = json.loads(json_path.read_text(encoding="UTF-8"))

    # Keep only node-update events; each element is [id, tx, seq, meta, details].
    updates = [
        e[4] for e in changes if e[4]["eventType"] == "n" and e[4]["operation"] == "u"
    ]
    assert len(updates) == 2, "exactly the two bad widgets should be updated"
    for details in updates:
        assert details["state"]["before"]["properties"]["status"] == task.BAD_VALUE
        assert details["state"]["after"]["properties"]["status"] == task.GOOD_VALUE


def test_summary_markdown_renders_changes_and_verify(logs_dir):
    """The Markdown summary shows the rolled-up counts and the verify result."""
    task = FIX_WIDGET_STATUS
    driver = get_db_driver()
    log = get_logger("test_change_logs")

    # Title block first (also exercises the git-shelling save_md_title path).
    save_md_title(LABEL, Batch.__doc__, "e2e log assertion run")

    _seed_widgets(driver, task)
    task.run(driver, log, LABEL)

    summary = (Path(logs_dir) / f"summary.{LABEL}.md").read_text(encoding="UTF-8")

    # Title block rendered.
    assert "Database changes authored with the `db_change_framework`." in summary
    # Change roll-up: two widgets, status property updated.
    assert "Widget: 2" in summary
    assert "properties_updated" in summary
    assert "status: 2" in summary
    # Verify wrapper recorded a passing result.
    assert "Result: PASSED" in summary


def test_summary_markdown_reports_noop_on_idempotent_rerun(logs_dir):
    """A second run changes nothing and the summary says so."""
    task = FIX_WIDGET_STATUS
    driver = get_db_driver()
    log = get_logger("test_change_logs")

    save_md_title(LABEL, Batch.__doc__, "e2e idempotency run")
    _seed_widgets(driver, task)

    assert task.run(driver, log, LABEL) is True
    assert task.run(driver, log, LABEL) is False

    summary = (Path(logs_dir) / f"summary.{LABEL}.md").read_text(encoding="UTF-8")
    assert "No changes were required" in summary
