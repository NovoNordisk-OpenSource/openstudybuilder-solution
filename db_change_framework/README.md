# db_change_framework

A reusable, pip-installable framework for authoring **idempotent Neo4j
database changes** — data corrections today, schema migrations in the future —
as small, testable Python classes with automatic change-data-capture (CDC)
change-log generation.

It is packaged under a single namespace (`db_change_framework`) so it can be
installed and consumed by other repos instead of copied around or wired onto
`sys.path`.

## Concepts

- **`CorrectionTask`** — subclass it and implement `apply` (make the change,
  return `True` if anything changed), `verify` (assert the bad pattern is
  gone), optionally `assert_extra_post_state` (seed-dependent test checks) and
  `TEST_DATA` (Cypher seed used by the test runner).
- **`load_test_data`**: set `TEST_DATA = load_test_data(__package__)` to read
  the seed from the task package's sibling `data.py`. Where `data.py` is not
  shipped it returns `None` and the test runner skips the task; any other
  error in `data.py` still fails loudly.
- **`CorrectionBatch`** — subclass it and list the task instances in
  `corrections`. Running a batch wraps each task's `apply` with
  `capture_changes`, which records the CDC deltas to
  `correction_change_logs/<task>.<label>.json` and appends a Markdown summary.

```python
from db_change_framework import CorrectionTask, CorrectionBatch, load_test_data
```

See the top-level [`examples/`](examples/) directory for complete worked
examples (`ExampleTask1`, `ExampleTask2` + `Batch`) — copy one as the starting
point for a real correction.

## Testing your batch

`db_change_framework.testing` ships the shared pytest bodies so a consumer's
test file stays a plain pytest module:

```python
import pytest
from db_change_framework.testing.suite import (
    run_correction_test, run_verify_test, setup_batch_logging,
)
from my_repo.my_batch import Batch

@pytest.fixture(scope="session", autouse=True)
def _batch_logging():
    setup_batch_logging(Batch)
    yield

@pytest.mark.parametrize("task", Batch.corrections, ids=lambda t: type(t).__name__)
def test_correction(task):
    run_correction_test(task)

@pytest.mark.parametrize("task", Batch.corrections, ids=lambda t: type(t).__name__)
def test_verify(task):
    run_verify_test(task)
```

For a runnable version of exactly this — plus a hand-written lifecycle test for
a task that needs bespoke assertions the generic runner can't express — see
[`examples/tests/test_corrections.py`](examples/tests/test_corrections.py). Copy
it alongside your batch as a starting point.

## Required environment

The package reads its DB config from the environment **at import time**. You
must export these before
importing anything from `db_change_framework.core` / `.tasks` / `.testing` —
including before `pytest` collection, which triggers the import chain:

| Var | Required | Default | Purpose |
|---|---|---|---|
| `DATABASE_URL` | yes | — | `bolt://user:pass@host:port` |
| `DATABASE_NAME` | yes | — | target database |
| `CHANGE_LOG_DIR` | no | `correction_change_logs` | where change-log JSON/MD is written |
| `SWITCH_LOG_ENRICHMENT` | no | `true` | whether the framework toggles `txLogEnrichment` (set `false` for AuraDB) |
| `CREATE_DB` | no | `False` | `true` to `CREATE DATABASE ... IF NOT EXISTS` on connect |

> The eager import-time read is a known wart; a lazy-accessor version is a
> planned follow-up. For now, set the vars first.

`save_md_title` shells out to `git` to stamp the change-log with the current
commit — run inside a git working tree (this folder lives inside the
`osb-public` repo, so that holds by default).

## Local development

Python 3.14 and uv are prerequisites, see the
[root README](../README.md#prerequisites). The tests need a Neo4j Enterprise
database with APOC (CDC is an Enterprise feature), for example the
`database` service of [db_schema_migration's compose stack](../db_schema_migration/compose.yaml).

```bash
uv sync --group dev
cp .env.example .env        # fill in DATABASE_URL / DATABASE_NAME
uv run poe test             # framework suite (tests/) + example suite (examples/tests/)
uv run poe lint             # ruff
uv run poe format           # black + isort
```

### Running a batch

A consumer package runs its batch with three poe tasks. This package defines
them for the example batch, so they can be tried out here and copied as a
starting point (change the batch module and the test file path):

```bash
uv run poe test_corrections    # seed -> apply -> verify -> idempotency; clears the database first
uv run poe apply_corrections   # apply the batch to the configured database
uv run poe verify_corrections  # verify-only against the configured database
```

`apply_corrections` and `verify_corrections` act on whatever database
`DATABASE_URL` / `DATABASE_NAME` point at, so check `.env` before running them.
