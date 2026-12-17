"""Session fixtures a consumer repo writes for its correction tests.

This is the copy-me counterpart to the task packages next door: a real repo's
``tests/conftest.py`` looks like this. It wires the batch into the framework's
Markdown change-log title once per session via ``setup_batch_logging`` — the
same call the production batch runner makes — so a test run produces the same
``summary.<run_label>.md`` header a production run would.
"""

import pytest

from db_change_framework.testing.suite import setup_batch_logging
from examples.example_batch import Batch


@pytest.fixture(scope="session", autouse=True)
def _batch_logging():
    setup_batch_logging(Batch)
    yield
