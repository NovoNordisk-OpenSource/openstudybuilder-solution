"""What a framework *user* writes: tests for their own correction batch.

This file is the copy-me counterpart to the task packages next door. A repo
adopting ``db_change_framework`` drops a file like this into its own ``tests/``
so CI proves each correction is safe to run against production before it is.

It shows the two patterns a task author actually uses:

1. **The idiomatic path** (``test_correction`` / ``test_verify``) — parametrize
   over ``Batch.corrections`` and delegate to the framework's generic runner.
   This is what you write for almost every task: no per-task boilerplate, and
   it covers seed -> assert-dirty -> apply -> verify -> idempotency for free.

2. **A hand-written lifecycle test** (``test_fix_widget_status_by_hand``) — the
   same lifecycle spelled out with plain Cypher and the public
   ``run_cypher_query`` helper. You reach for this when a task needs assertions
   the generic runner can't express (specific surviving values, cross-node
   invariants, custom seed). It also documents what the generic runner does
   under the hood.

Both use only the public ``db_change_framework.*`` API — no path hacks, no
imports from framework internals — so it mirrors a real consumer exactly.

    pytest examples/tests/
"""

import logging

import pytest

from db_change_framework.core.engine import get_db_driver, run_cypher_query
from db_change_framework.testing.db import clear_db
from db_change_framework.testing.suite import run_correction_test, run_verify_test
from examples.example_batch import Batch
from examples.example_task_2 import CORRECTION as FIX_WIDGET_STATUS

_IDS = lambda t: type(t).__name__  # noqa: E731


# --------------------------------------------------------------------------- #
# Pattern 1: the idiomatic path — parametrize the batch, delegate to the runner.
# This is what you write for essentially every task.
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("task", Batch.corrections, ids=_IDS)
def test_correction(task):
    """Full lifecycle per task: seed -> assert-dirty -> apply -> verify -> idempotency."""
    run_correction_test(task)


@pytest.mark.parametrize("task", Batch.corrections, ids=_IDS)
def test_verify(task):
    """Verify-only pass: assert each task's post-state against the live DB."""
    run_verify_test(task)


# --------------------------------------------------------------------------- #
# Pattern 2: the same lifecycle by hand, for a task that needs bespoke checks.
# Spelled out so you can see exactly what the generic runner automates above.
# --------------------------------------------------------------------------- #
def test_fix_widget_status_by_hand():
    task = FIX_WIDGET_STATUS
    driver = get_db_driver()

    # 1. Start from a clean DB and seed a scenario that violates the invariant.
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

    # 2. verify() must fail while the bad data is present.
    with pytest.raises(AssertionError):
        task.verify(driver)

    # 3. Run the correction through the framework (this is what captures the
    #    CDC change-log; call task.run, not task.apply directly).
    changed = task.run(driver, logging.getLogger("example"), "test")
    assert changed is True, "First run should report it changed something"

    # 4. verify() now passes: no widget still carries the bad value.
    task.verify(driver)

    # 5. Bespoke post-state checks the generic runner can't express: the bad
    #    widgets were rewritten (not deleted), the already-good one is
    #    untouched, and the unrelated Gadget kept its value.
    res, _ = run_cypher_query(
        driver,
        "MATCH (w:Widget {status: $good}) RETURN count(w) AS c",
        params={"good": task.GOOD_VALUE},
    )
    assert res[0]["c"] == 3, "all three widgets should now hold the good value"

    res, _ = run_cypher_query(
        driver,
        "MATCH (g:Gadget {status: $bad}) RETURN count(g) AS c",
        params={"bad": task.BAD_VALUE},
    )
    assert res[0]["c"] == 1, "the non-Widget Gadget must be left alone"

    # 6. Idempotency: a second run changes nothing.
    changed_again = task.run(driver, logging.getLogger("example"), "test")
    assert changed_again is False, "Second run must be a no-op"
