"""Base classes for the change-task library: CorrectionTask + CorrectionBatch.

Each change is a subclass of :class:`CorrectionTask` exposing four hooks:
``apply``, ``verify``, optional ``assert_extra_post_state``, and ``TEST_DATA``.
A batch file subclasses :class:`CorrectionBatch` and lists the task instances
to run; ``CorrectionTask.run`` dynamically wraps each task's ``apply`` with
``capture_changes`` so the same change-log JSON and ``summary.<run_label>.md``
block is produced from production runs and from the generic test runner under
``db_change_framework.testing.suite``.
"""

import importlib
import os
import re
from typing import ClassVar, Optional, Sequence

from ..core.engine import (
    capture_changes,
    ensure_cdc_ready,
    get_db_driver,
    save_md_title,
)
from ..core.log import get_logger

_CAMEL_CASE_RE = re.compile(r"(?<!^)(?=[A-Z])")


def _snake_case(name: str) -> str:
    return _CAMEL_CASE_RE.sub("_", name).lower()


def load_test_data(
    package: str, module: str = "data", attr: str = "TEST_DATA"
) -> Optional[str]:
    """Return a task's Cypher seed from its sibling data module, or ``None``.

    Call it from the task module as ``TEST_DATA = load_test_data(__package__)``.

    The data module may be absent in distributions where the seed is shipped
    separately (e.g. seed data with confidential payloads). Then the task is
    still usable in production, this returns ``None``, and the generic test
    runner skips the task (see ``testing/suite.py``).

    Only a missing data module counts as absent. If the module exists but
    fails to import (a syntax error, or a missing import inside it), or does
    not define ``attr``, the error propagates rather than quietly turning
    into a skipped test.
    """
    module_name = f"{package}.{module}"
    try:
        data_module = importlib.import_module(module_name)
    except ModuleNotFoundError as exc:
        if exc.name != module_name:
            raise
        get_logger(package).warning(
            "No test data available for %s: %s. The test runner will skip this task.",
            package,
            exc,
        )
        return None
    try:
        return getattr(data_module, attr)
    except AttributeError as exc:
        raise AttributeError(
            f"{module_name} exists but does not define {attr}"
        ) from exc


class CorrectionTask:
    """Base class for a single correction task.

    Subclasses override ``apply`` and ``verify``, optionally
    ``assert_extra_post_state``, and set ``TEST_DATA`` (Cypher seed used by the
    generic test runner). The class docstring becomes the body of the
    correction's section in the auto-generated overview.
    """

    TEST_DATA: ClassVar[Optional[str]] = None

    @property
    def name(self) -> str:
        """Snake-case identifier; used for the change-log JSON filename."""
        return _snake_case(type(self).__name__)

    def run(self, db_driver, log, run_label) -> bool:
        """Wrap ``apply`` with ``capture_changes`` and invoke it.

        Both the production batch and the generic test runner go through this
        method, so a test invocation produces the same change-log JSON and
        ``summary.<run_label>.md`` block that a production run would.
        """
        apply_func = self._wrap_apply()
        verify_func = self._wrap_verify(db_driver)
        decorated = capture_changes(verify_func=verify_func)(apply_func)
        return decorated(db_driver, log, run_label)

    # ------------------------------------------------------------ subclass hooks
    def apply(self, db_driver, log, run_label) -> bool:
        """Run the correction. Return ``True`` if any updates were made."""
        raise NotImplementedError

    def verify(self, db_driver) -> None:
        """Assert post-correction state. Raise ``AssertionError`` on failure.

        Runs against any environment the correction can target (production,
        test, demo, …), so it must not assume any specific data exists in
        the DB — only confirm that no instance of the bad pattern remains.
        Seed-dependent checks belong in ``assert_extra_post_state``.
        """
        raise NotImplementedError

    def assert_extra_post_state(self, db_driver) -> None:
        """Optional task-specific post-state checks beyond ``verify``.

        Runs only in the generic test runner, immediately after ``verify``.
        Use it for assertions that depend on the seeded ``TEST_DATA`` —
        survivors, exact post-state values, scenario-specific invariants —
        and would not hold against an arbitrary database.
        """

    # ------------------------------------------------------------ wrappers
    def _wrap_apply(self):
        method = self.apply
        cls = type(self)

        def wrapper(db_driver, log, run_label):
            return method(db_driver, log, run_label)

        wrapper.__name__ = self.name
        wrapper.__qualname__ = f"{cls.__name__}.apply"
        wrapper.__doc__ = cls.__doc__ or method.__doc__ or ""
        wrapper.__code__ = wrapper.__code__.replace(
            co_filename=method.__code__.co_filename,
        )
        return wrapper

    def _wrap_verify(self, db_driver):
        method = self.verify

        def wrapper():
            return method(db_driver)

        wrapper.__name__ = method.__qualname__
        wrapper.__code__ = wrapper.__code__.replace(
            co_filename=method.__code__.co_filename,
        )
        return wrapper


class CorrectionBatch:
    """Base runner for a correction batch. Subclass and set ``corrections``."""

    corrections: ClassVar[Sequence[CorrectionTask]] = ()

    def __init__(self, file: str, title: Optional[str]):
        self._title = title
        self._logger = get_logger(os.path.basename(file))
        self._db_driver = get_db_driver()

    def run(self, run_label: str = "correction") -> None:
        desc = f"Running data corrections on DB '{os.environ['DATABASE_NAME']}'"
        self._logger.info(desc)
        # Preflight: fail fast with a clear message if CDC isn't ready,
        # before any correction has had a chance to mutate the DB.
        ensure_cdc_ready(self._db_driver, self._logger)
        save_md_title(run_label, self._title, desc)
        for task in self.corrections:
            task.run(self._db_driver, self._logger, run_label)
