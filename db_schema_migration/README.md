# Introduction
The purpose of migration scripts contained in this repository is to convert existing data stored in SB database from one data model to another.

This is needed when due to SB API and/or underlying data model refactorings, 
the data currently stored in production database becomes incompatible with the latest SB API. In such cases, when releasing a new version of the SB API to production, we need to migrate the affected production data into the new data model, without losing any of the relevant information stored in the production database.


This repo aims to provide means to:
1. ## Insert data conforming to the `old` data model into a database
   - Initial test data for a specific migration should be placed in `tests/data` folder, e.g. `tests/data/db_before_migration_001.py`.
     See [extracting test data](#extracting-test-data) on how to extract the data.
2. ## Migrate this data into the `new` data model
   - Migration script defining the needed data modifications for a specific release to production is stored in the `migrations` folder, e.g. `migrations/migration_001.py`.
   - Human readable overview of the needed changes are also stored in the `migrations` folder, e.g. `migrations/migration_overview_001.md`.
3. ## Verify that the migrated data and the related API endpoints look and behave as expected
   - Test scripts for verifying each specific migration are located in the `tests` folder, e.g. `tests/test_migration_001.py`.
   - Note that migration-identifying suffix (e.g. `001`) on each of the files performing/testing/describing a migration should be the same.


# Getting Started

## Installation

Python 3.14 and uv are prerequisites — see the
[root README](../README.md#prerequisites).

`uv sync --group dev`

## Available Actions

> These scripts are pinned to a specific migration number in `pyproject.toml`
> (`migration_024` at the time of writing). Bump those entries when starting
> a new migration.

- `uv run poe migrate`
   - Performs data migration on the database defined by `DATABASE_URL` and `DATABASE_NAME` environment params.
   - Requires a running SB API, and a database with a complete dataset.
   - After finishing, the result can be verified with the `verify` action.

- `uv run poe verify`
   - Verifies that database nodes/relations and API endpoints look and behave as expected. No changes are made to the data.
   - Requires a running SB API and database.

- `uv run poe test`
   - Tests a specific migration script: inserts test data, runs the migration script, then verifies the migrated data.
   - Requires a running SB API and database.
   - The database will be cleared and then populated with all necessary data.
   - Note that the database is only cleared if it contains a small number of nodes. This is meant to prevent accidentally clearing a "real" database.

- `uv run poe format`
   - Formats code with black and isort.

- `uv run poe lint`
   - Lints code with ruff.


## Extracting overview from data-corrections / migrations description
- There exists an extract_overview.py script that gets the description from the correction or migration module and automatically generates a markdown overview.
- Run `python -m utils.extract_overview correction_NNN` for a data correction or `python -m utils.extract_overview migration_NNN` for a schema migration.

## Environment Variables
Migration and test/verify scripts are dependent on the following environment variables:
```
DATABASE_URL
DATABASE_NAME
API_BASE_URL
CREATE_DB
STAGING_DATABASE_NAME   # migration_ct_import only: CDISC staging database to merge into DATABASE_NAME
STAGING_DATABASE_URL    # migration_ct_import only, optional: defaults to DATABASE_URL
```

API auth is optional. Leave all of these unset for a local API without auth (as in CI); otherwise the first match wins:

- `STUDYBUILDER_API_TOKEN`: used verbatim as the bearer token
- `CLIENT_ID` + `CLIENT_SECRET` + `TOKEN_ENDPOINT` + `SCOPE`: client credentials
- `CLIENT_ID` + `AUTH_ENDPOINT` + `TOKEN_ENDPOINT` + `SCOPE`: browser login (SSO), redirecting to `http://localhost:5000/`. `offline_access` is added to `SCOPE` automatically, so the token is refreshed without a new login.

The auth is provided by [osb_auth](../osb_auth/README.md), shared with the exports.

Crete an `.env` file in project root locally, for example (see also `.env.example` file):
```
DATABASE_URL=bolt://neo4j:<your-password>@localhost:7687
DATABASE_NAME=schema.migration.test
API_BASE_URL=http://localhost:8000
CREATE_DB=true

MDR_MIGRATION_ACTIVE_SUBSTANCES=migration_data/datafiles/compounds/active_substances.json
MDR_MIGRATION_PHARMACEUTICAL_PRODUCTS=migration_data/datafiles/compounds/pharmaceutical_products.json
MDR_MIGRATION_MEDICINAL_PRODUCTS=migration_data/datafiles/compounds/medicinal_products.json
MDR_MIGRATION_COMPOUNDS=migration_data/datafiles/compounds/compounds.json
MDR_MIGRATION_ODM_ITEMS=migration_data/datafiles/libraries/concepts/crfs/odm_items.csv
```


## Dependencies
- For the purpose of verifying SB API endpoints after a migration is performed,
test script assumes that it can reach SB API that operates on the same database
as the test script. 

  This is achieved by setting the API environment variables `NEO4J_DSN` / `NEO4J_DATABASE` to the same values as corresponding `DATABASE_URL` / `DATABASE_NAME` environment variables for the migration script, e.g.
  ```
  NEO4J_DSN=bolt://neo4j:<your-password>@localhost:7687
  NEO4J_DATABASE=schema.migration.test
  ```

# Data corrections

Data corrections (which repair bad data without changing the schema) no longer
live in this project. They moved out during the corrections split:

- **New corrections** are authored on the standalone `db_change_framework`
  package. See `db_change_framework/` (including its `examples/`) and the
  `db_data_corrections` package.
- **Legacy corrections** `007` to `022`, together with the older change-capture
  engine they ran on, have been removed from this repository.

This repository now holds only the schema **migrations** documented above.

# Extracting test data
Start by looking at the [example queries](tests/extract_queries.md).
Test data can be extracted as Cypher statements using `apoc.export.cyper.query()`.

Example, extract a small set of terms with their names and attributes:
```
WITH "MATCH (tr:CTTermRoot)-[hnr:HAS_NAME_ROOT]->(tnr:CTTermNameRoot)-[hnv:HAS_VERSION]->(tnv:CTTermNameValue)
MATCH (tr)-[har:HAS_ATTRIBUTES_ROOT]->(tar:CTTermAttributesRoot)-[hav:HAS_VERSION]->(tav:CTTermAttributesValue)
RETURN * LIMIT 20" as query
CALL apoc.export.cypher.query(query, null, {stream: true, format: "plain",  cypherFormat: "updateAll"})
YIELD cypherStatements, file, batches, source, format, nodes, relationships, time, rows, batchSize
RETURN cypherStatements;
```

Create a file in `tests/data` called `db_before_migration_{number}.py`
with a number that matches the migration script you are working on.

Copy the Cypher statements output by the extract queries into strings.
Then join them together to one string called `TEST_DATA`:

```py
TEST_DATA_CT_TERMS = """
(copied Cypher statements, should end with a semicolon)
"""

TEST_DATA_CT_EXAMPLE1 = """
(another set of copied Cypher statements, also ending with a semicolon)
"""


# Complete test data set
TEST_DATA = "\n".join(
    [
        TEST_DATA_CT_TERMS,
        TEST_DATA_EXAMPLE1,
    ]
)
```