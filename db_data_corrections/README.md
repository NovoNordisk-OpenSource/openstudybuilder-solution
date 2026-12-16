# db_data_corrections

Public, reusable data corrections for the OSB Neo4j database, built on
[`db_change_framework`](../db_change_framework). These are corrections general
enough to be useful to anyone running an OSB database. Corrections that are
specific to one installation's data belong in that installation's own package,
modelled on the examples in
[`db_change_framework/examples`](../db_change_framework/examples).

## Corrections

- **`correction_wipe_study`** — delete one complete study by study number +
  study UID (the pair guards against wiping the wrong study). An operator
  tool, run on demand:

  ```bash
  uv run poe wipe_single_study --study-number <n> --study-uid <uid>
  ```

## Setup

Python 3.14 and uv are prerequisites, see the
[root README](../README.md#prerequisites).

```bash
uv sync --group dev         # installs db_change_framework editable from ../db_change_framework
cp .env.example .env        # fill in DATABASE_URL / DATABASE_NAME
```

`db_change_framework` reads `DATABASE_URL` / `DATABASE_NAME` at import time —
see its README for the full env-var list.
