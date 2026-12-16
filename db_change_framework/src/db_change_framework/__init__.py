"""db_change_framework — author idempotent Neo4j database changes as testable
Python classes with automatic CDC change-log capture.

Public authoring API:

    from db_change_framework import CorrectionTask, CorrectionBatch, load_test_data
"""

from .tasks.base import CorrectionBatch, CorrectionTask, load_test_data

__all__ = ["CorrectionTask", "CorrectionBatch", "load_test_data"]
__version__ = "0.1.0"
