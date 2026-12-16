"""Framework example batch (no production corrections)."""

from db_change_framework.tasks.base import CorrectionBatch

from .example_task_1 import CORRECTION as EXAMPLE_CORRECTION_1
from .example_task_2 import CORRECTION as EXAMPLE_CORRECTION_2


class Batch(CorrectionBatch):
    corrections = (EXAMPLE_CORRECTION_1, EXAMPLE_CORRECTION_2)


def main(run_label="correction"):
    Batch(file=__file__, title=__doc__).run(run_label)


if __name__ == "__main__":
    main()
