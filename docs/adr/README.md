# Architecture Decision Records

This directory records significant architectural and tooling decisions for
this repository, using the lightweight ADR format (Context / Decision /
Consequences).

Start a new record with the [ADR template](template.md), name it
`NNNN-short-title.md` with the next free number, and add it to the index
below. The `adr_index` job in the PR checks rejects duplicate numbers,
malformed file names, and records missing from (or stale in) the index.

## Index

- [0001 - Replace Pipenv with uv + poethepoet for Python dependency and task management](0001-replace-pipenv-with-uv-and-poe.md)
- [0002 - Replace Pylint with Ruff for static code analysis](0002-replace-pylint-with-ruff.md)
- [0003 - Allow literal square brackets in syntax template names](0003-allow-literal-square-brackets-in-syntax-templates.md)
- [0004 - Log user ID in Neo4j transaction metadata](0004-log-user-id-in-neo4j-transaction-metadata.md)
- [0005 - Merge staging and mdr databases](0005-merge-staging-and-mdr-dbs.md)
- [0006 - Bump neo4j minimum version requirement to 2026.09](0006-bump-neo4j-min-version-2026-09.md)
- [0007 - Accept disputed npm advisories with better-npm-audit exceptions](0007-npm-audit-exceptions.md)
