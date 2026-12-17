"""Session fixtures for the framework's own test suite.

Writes the change-log Markdown title once per session, using the example
batch's docstring — mirroring how a consumer repo would wire up
``setup_batch_logging`` for its batch.
"""

import pytest

from db_change_framework.testing.suite import setup_batch_logging
from examples.example_batch import Batch


@pytest.fixture(scope="session", autouse=True)
def _batch_logging():
    setup_batch_logging(Batch)
    yield
