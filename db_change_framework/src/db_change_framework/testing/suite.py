"""Shared pytest bodies for exercising a correction batch.

A consumer's ``tests/test_*.py`` imports its own ``Batch``, parametrizes over
``Batch.corrections``, and delegates each case to the helpers here. This keeps
the seed -> apply -> verify -> idempotency logic in one place while the test
files themselves look like ordinary pytest modules.

Typical use::

    import pytest
    from db_change_framework.testing.suite import (
        run_correction_test,
        run_verify_test,
        setup_batch_logging,
    )
    from my_repo.my_batch import Batch

    @pytest.fixture(scope="session", autouse=True)
    def _batch_logging():
        setup_batch_logging(Batch)
        yield

    @pytest.mark.parametrize(
        "task", Batch.corrections, ids=lambda t: type(t).__name__
    )
    def test_correction(task):
        run_correction_test(task)

    @pytest.mark.parametrize(
        "task", Batch.corrections, ids=lambda t: type(t).__name__
    )
    def test_verify(task):
        run_verify_test(task)
"""

import json
import os
import sys
from pathlib import Path

import pytest

from ..core.db import execute_statements
from ..core.engine import CHANGE_LOG_DIR, get_db_driver, save_md_title
from ..core.log import get_logger
from .db import clear_db

LOGGER = get_logger("correction_test_suite")
DB_DRIVER = get_db_driver()
RUN_LABEL = "test"


def setup_batch_logging(batch_cls) -> None:
    """Write the run's Markdown title block. Call once per session.

    ``batch_cls`` is the ``CorrectionBatch`` subclass under test; its module
    docstring becomes the title, mirroring the old generic runner's
    session-scoped ``setup_logging`` fixture.
    """
    module = sys.modules[batch_cls.__module__]
    desc = f"Running tests for data corrections on DB '{os.environ['DATABASE_NAME']}'"
    save_md_title(RUN_LABEL, module.__doc__, desc)


def run_correction_test(task) -> None:
    """seed -> assert-dirty -> apply -> verify -> idempotency for one task."""
    if task.TEST_DATA is None:
        pytest.skip(f"{type(task).__name__}: no test data, test cannot run, skipped")
    clear_db()
    execute_statements(task.TEST_DATA)

    # Seed violates the invariant, so verify must fail before the correction runs.
    with pytest.raises(AssertionError):
        task.verify(DB_DRIVER)

    task.run(DB_DRIVER, LOGGER, RUN_LABEL)
    task.verify(DB_DRIVER)
    task.assert_extra_post_state(DB_DRIVER)

    json_path = Path(CHANGE_LOG_DIR) / f"{task.name}.{RUN_LABEL}.json"
    assert json_path.exists(), f"Change-log JSON missing: {json_path}"
    with json_path.open(encoding="UTF-8") as fh:
        changes = json.load(fh)
    assert changes, f"Change-log JSON is empty: {json_path}"

    # Second run must be a no-op: returns False and appends nothing.
    pre_size = json_path.stat().st_size
    assert not task.run(
        DB_DRIVER, LOGGER, RUN_LABEL
    ), f"Task {type(task).__name__} must be idempotent"
    assert (
        json_path.stat().st_size == pre_size
    ), f"Idempotent rerun of {type(task).__name__} must not append changes"


def run_verify_test(task) -> None:
    """Verify-only: assert the task's post-state against the live DB."""
    task.verify(DB_DRIVER)
