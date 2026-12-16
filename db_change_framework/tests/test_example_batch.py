"""End-to-end test of the shipped example batch.

Proves the packaged framework works: it imports only the public
``db_change_framework.*`` API (no path hacks), parametrizes over the example
batch's tasks, and runs the full seed -> apply -> verify -> idempotency cycle
plus a verify-only pass — exactly as a consumer repo's test file would.

    pytest tests/
"""

import pytest

from db_change_framework.testing.suite import run_correction_test, run_verify_test
from examples.example_batch import Batch

_IDS = lambda t: type(t).__name__  # noqa: E731


@pytest.mark.parametrize("task", Batch.corrections, ids=_IDS)
def test_correction(task):
    run_correction_test(task)


@pytest.mark.parametrize("task", Batch.corrections, ids=_IDS)
def test_verify(task):
    run_verify_test(task)
