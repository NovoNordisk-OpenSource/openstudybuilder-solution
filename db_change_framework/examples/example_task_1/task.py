"""Reference example: a minimal :class:`CorrectionTask` subclass.

This example is wired into ``examples.example_batch.Batch`` so the shipped
package has a runnable, testable end-to-end example.

The hypothetical correction this example implements is "delete every node
carrying the ``CorrectionDummyNode`` label" — the simplest possible useful
correction: no parameters, a single Cypher statement, and a verify that just
counts. Use it as a starting point when authoring real tasks.
"""

from db_change_framework.core.engine import print_counters_table, run_cypher_query
from db_change_framework.core.log import get_logger
from db_change_framework.tasks.base import CorrectionTask, load_test_data


class ExampleTask1(CorrectionTask):
    """
    ### Problem description
    Nodes labelled `CorrectionDummyNode` are seeded for end-to-end correction
    tests and should never persist in a real environment. This pedagogical
    task demonstrates the simplest shape a `CorrectionTask` can take: a
    single-statement DELETE with a count-based verify.

    The class docstring is what the overview generator puts into the
    auto-generated overview Markdown. Keep it written like a mini design doc
    with the four sections below — `Problem description`, `Change description`,
    `Nodes and relationships affected`, `Expected changes`.

    ### Change description
    - `MATCH (n:CorrectionDummyNode) DETACH DELETE n` — removes every node
      with the label and any incident relationships.

    ### Nodes and relationships affected
    - `CorrectionDummyNode` (any number of nodes) and any relationships
      attached to them.

    ### Expected changes: all `CorrectionDummyNode` nodes removed; idempotent when none remain.
    """

    # `TEST_DATA` lives in a sibling `data.py` to keep large Cypher seed
    # strings out of the task class file. The generic test runner under
    # `testing/suite.py` reads this attribute directly; it is None (and the
    # runner skips the task) where `data.py` is not shipped.
    TEST_DATA = load_test_data(__package__)

    def apply(self, db_driver, log, run_label):
        """Run the correction. Return ``True`` when any updates were made.

        The framework wraps this method with ``@capture_changes`` inside
        ``CorrectionTask.run`` — do not decorate it manually. The wrapper
        flips Neo4j ``txLogEnrichment`` to ``DIFF``, records a CDC ID
        before the call, runs ``apply``, pulls the deltas back via
        ``db.cdc.query()``, and writes them to
        ``correction_change_logs/<task_name>.<run_label>.json``.

        Returning ``True`` only when something actually changed is what
        the test runner uses to verify idempotency: the second call must
        return ``False`` and must not append to the change-log JSON.
        """
        log.info("Run: %s, deleting all CorrectionDummyNode nodes", run_label)
        _, summary = run_cypher_query(
            db_driver, "MATCH (n:CorrectionDummyNode) DETACH DELETE n"
        )
        counters = summary.counters
        print_counters_table(counters)
        return counters.contains_updates

    def verify(self, db_driver):
        """Assert "no bad data remains" — and nothing more.

        ``verify`` runs against any environment the correction might
        target (production, a clone, a test or demo environment with very
        incomplete data, …). It must therefore not assume any specific
        node exists, only check that the bad pattern is absent. Here:
        zero `CorrectionDummyNode` nodes, regardless of whatever else
        does or does not live in the DB.

        Seed-dependent assertions ("the `Keep` survivor node is still
        there", "exactly four nodes were deleted") belong in
        ``assert_extra_post_state`` instead.
        """
        res, _ = run_cypher_query(
            db_driver, "MATCH (n:CorrectionDummyNode) RETURN count(n) AS count"
        )
        count = res[0]["count"]
        assert count == 0, f"Found {count} CorrectionDummyNode node(s); expected 0"

    def assert_extra_post_state(self, db_driver):
        """Test-only checks that depend on the seeded ``TEST_DATA``.

        Runs from the generic test runner immediately after ``verify``
        and is skipped in production. This is where you confirm that
        non-targeted nodes survived ("the `Keep` survivor is still
        present"), that specific values were renumbered to specific
        targets, or any other invariant that only makes sense once you
        know exactly what was seeded.
        """
        res, _ = run_cypher_query(
            db_driver, "MATCH (k:Keep {name: 'survivor'}) RETURN k"
        )
        assert len(res) == 1, "Unrelated `Keep` node must remain"
