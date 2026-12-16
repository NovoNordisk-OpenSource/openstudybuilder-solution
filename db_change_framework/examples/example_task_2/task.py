"""Reference example: correcting a string property value on nodes.

Where ``ExampleTask1`` deletes offending nodes, this one *updates* them: it
rewrites a ``status`` property from a known-bad value to the intended value,
leaving every other node untouched. It is the second-simplest correction
shape — a single parameterized ``SET`` with a count-based verify — and shows
how to keep the bad/good literals in one place so ``apply`` and ``verify``
can't drift apart.
"""

from db_change_framework.core.engine import print_counters_table, run_cypher_query
from db_change_framework.core.log import get_logger
from db_change_framework.tasks.base import CorrectionTask, load_test_data


class ExampleTask2(CorrectionTask):
    """
    ### Problem description
    Some `Widget` nodes carry `status: 'bad value'`, a placeholder that leaked
    in and should read `'good value'`. This pedagogical task demonstrates the
    property-rewrite shape: a single parameterized `SET` that touches only the
    offending nodes, with a verify that asserts none of the bad value survives.

    ### Change description
    - `MATCH (w:Widget {status: $bad}) SET w.status = $good` — rewrites the
      status on every widget still holding the bad value.

    ### Nodes and relationships affected
    - `Widget` nodes whose `status` equals `'bad value'`. No relationships are
      touched.

    ### Expected changes: every `Widget.status` of `'bad value'` becomes `'good value'`; idempotent once none remain.
    """

    # The bad/good literals live in one place so `apply` and `verify` share a
    # single source of truth. Copying this task means editing these two lines
    # and the label/property names above.
    BAD_VALUE = "bad value"
    GOOD_VALUE = "good value"

    # `TEST_DATA` lives in a sibling `data.py` to keep the Cypher seed out of
    # the task class file. The generic test runner under `testing/suite.py`
    # reads this attribute directly; it is None (and the runner skips the
    # task) where `data.py` is not shipped.
    TEST_DATA = load_test_data(__package__)

    def apply(self, db_driver, log, run_label):
        """Rewrite the bad status value. Return ``True`` when any node changed.

        The framework wraps this method with ``@capture_changes`` inside
        ``CorrectionTask.run`` — do not decorate it manually. Returning
        ``True`` only when something actually changed is what the test runner
        uses to verify idempotency: the second call must return ``False`` and
        must not append to the change-log JSON.
        """
        log.info(
            "Run: %s, rewriting Widget.status %r -> %r",
            run_label,
            self.BAD_VALUE,
            self.GOOD_VALUE,
        )
        _, summary = run_cypher_query(
            db_driver,
            "MATCH (w:Widget {status: $bad}) SET w.status = $good",
            params={"bad": self.BAD_VALUE, "good": self.GOOD_VALUE},
        )
        counters = summary.counters
        print_counters_table(counters)
        return counters.contains_updates

    def verify(self, db_driver):
        """Assert "no widget still carries the bad status" — and nothing more.

        Runs against any environment the correction might target, so it only
        checks that the bad pattern is absent: zero `Widget` nodes with the bad
        status, regardless of whatever else lives in the DB. Seed-dependent
        assertions belong in ``assert_extra_post_state``.
        """
        res, _ = run_cypher_query(
            db_driver,
            "MATCH (w:Widget {status: $bad}) RETURN count(w) AS count",
            params={"bad": self.BAD_VALUE},
        )
        count = res[0]["count"]
        assert (
            count == 0
        ), f"Found {count} Widget node(s) still set to {self.BAD_VALUE!r}; expected 0"

    def assert_extra_post_state(self, db_driver):
        """Test-only checks that depend on the seeded ``TEST_DATA``.

        Confirms the correction rewrote the bad widgets rather than deleting
        them, and left an already-good widget and an unrelated node untouched.
        """
        # The two seeded bad widgets are now good — none were lost.
        res, _ = run_cypher_query(
            db_driver,
            "MATCH (w:Widget {status: $good}) RETURN count(w) AS count",
            params={"good": self.GOOD_VALUE},
        )
        assert res[0]["count"] == 3, "Expected 3 widgets at the good value after fix"

        # An unrelated node with the same property value is not a Widget, so it
        # must keep its bad value — proving the label filter works.
        res, _ = run_cypher_query(
            db_driver,
            "MATCH (g:Gadget {status: $bad}) RETURN count(g) AS count",
            params={"bad": self.BAD_VALUE},
        )
        assert res[0]["count"] == 1, "Unrelated `Gadget` must keep its bad value"
