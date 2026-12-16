from clinical_mdr_api.tests.fixtures.app import *  # noqa: F403
from clinical_mdr_api.tests.fixtures.auth import *  # noqa: F403
from clinical_mdr_api.tests.fixtures.database import *  # noqa: F403
from clinical_mdr_api.tests.fixtures.embeddings import *  # noqa: F403
from clinical_mdr_api.tests.fixtures.logging import *  # noqa: F403
from clinical_mdr_api.tests.fixtures.routes import *  # noqa: F403
from clinical_mdr_api.tests.fixtures.study import *  # noqa: F403
from clinical_mdr_api.tests.fixtures.tracing import *  # noqa: F403


def pytest_configure(config):
    """Register custom pytest markers"""
    # Register the order marker so pytest can recognize it
    config.addinivalue_line("markers", "order: mark test to run in a specific order")


def pytest_sessionfinish(session, exitstatus):  # pylint: disable=unused-argument
    """Drop the databases left behind by inject_and_clear_db() unless --keep-db was given"""
    if not session.config.getoption("--keep-db"):
        from clinical_mdr_api.tests.integration.utils.api import drop_created_dbs

        drop_created_dbs()


def pytest_addoption(parser):
    """add custom command-line options to Pytest"""

    parser.addoption(
        "--keep-db",
        action="store_true",
        default=False,
        help="Do not destroy the test database after test run",
    )
    parser.addoption(
        "--enable-tracing",
        action="store_true",
        default=False,
        help="Enables logging of tracing messages of OpenCensus tracer",
    )
