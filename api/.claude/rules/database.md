# Neo4j Database

- **ORM**: Uses `neomodel` for object-graph mapping
- **Connection**: Configured via `NEO4J_DSN` environment variable (format: `bolt://user:password@host:port/database`)
- **Setup**: Tests require local Neo4j instance (use docker image from `neo4j-mdr-db` repository)
- **Configuration**: Database is configured in `clinical_mdr_api/main.py` on startup via `common.database.configure_app_database()`

## Special Considerations

- **Versioning**: Domain objects use versioning (see `clinical_mdr_api/domains/versioned_object_aggregate.py`)
- **Concurrency**: Repository layer takes **pessimistic** write locks when an aggregate is loaded for update (see "Concurrency" below)
- **Pagination**: Default page size is 10, max is 1000 (configurable via env vars)

## Concurrency

Concurrent updates are serialised with **pessimistic, transaction-scoped write locks**, not optimistic locking. There is no version stamp and no stale-data check on save.

- **How the lock is taken:** loading an aggregate with `for_update=True` performs a dummy write on its root node (`REMOVE n.__WRITE_LOCK__`, or `n.__WRITE_LOCK__ = None; n.save()`). Any write makes Neo4j take an exclusive lock on the node, held until the transaction commits or rolls back. See `LibraryItemRepositoryImplBase._lock_object` / `lock_objects` (`domain_repositories/library_item_repository.py`) and `acquire_write_lock_study_value` (`domain_repositories/_utils/helpers.py`), which locks the `StudyRoot`.
- **The lock comes before the read.** A second writer blocks on the lock, and once it gets it, reads the state the first writer committed. The domain rules then run against that fresh state. That is why the concurrency tests expect, for example, an edit to fail *after* a concurrent approval, rather than a conflict error.
- **It only works inside a transaction.** Outside one, the lock is released as soon as the dummy write auto-commits. `StudyDefinitionRepositoryImpl._ensure_transaction()` raises if no neomodel transaction is active. The library item repositories do not check this, so the calling service must provide the transaction.
- **Never serve a `for_update=True` load from a cache.** The repositories' class-level TTL caches are bypassed for `for_update=True` so that `_lock_object()` always runs. See `tests/integration/repositories/concurrency/test_for_update_cache_bypass.py` for the regression this prevents.
- **Some study services lock explicitly** by calling `acquire_write_lock_study_value(study_uid)` themselves (e.g. `services/studies/study_visit.py`, `study_epoch.py`, `study_activity_selection.py`). Do the same when a write path does not go through a `find_by_*(for_update=True)` call.
- **The tests' naming is misleading.** The helper `tests/integration/repositories/concurrency/tools/optimistic_locking_validator.py` (`OptimisticLockingValidator`) actually asserts *blocking*: transaction B must not finish while transaction A holds the lock, and must finish once A commits. Only the abstract `StudyDefinitionRepository` docstrings still describe optimistic concurrency as an option; no implementation uses it.

## Minimum Neo4j Version

The minimum supported Neo4j version is set by the most recent "Bump neo4j minimum version" ADR in `docs/adr/` (monorepo root; see its `README.md` index). It is a project decision, not something to raise as a side effect of a feature.

**Whenever you introduce something that needs a higher Neo4j version than that minimum, write a new ADR in the same change.** This covers, for example, new Cypher syntax or clauses (such as `CYPHER 25` features like `SEARCH`), new procedures or index types, and new index options or `db_schema.py` constructs. Check the Neo4j documentation for the version that introduced the feature rather than assuming.

- Start from `docs/adr/template.md`, take the next number, and add the record to the index in `docs/adr/README.md`.
- State the feature that forces the bump, the new minimum version, and the consequences for deployments (what breaks on the older versions).
- Do not edit an accepted ADR to change its version. Supersede it with a new one.
- Mention the bump in the PR description, as it affects everyone who deploys OSB.

## Versioning Graph Model

Each versioned entity has a `Root` node connected to one or more `Value` nodes via:

- **`HAS_VERSION`** relationships — carry `version`, `status`, `start_date`, `end_date` as rel properties. An open `HAS_VERSION` has `end_date IS NULL`.
- **Pointer relationships**: `LATEST`, `LATEST_DRAFT`, `LATEST_FINAL`, `LATEST_RETIRED`.

### Semantics of the `LATEST_{STATUS}` pointers

**`LATEST_DRAFT` / `LATEST_FINAL` / `LATEST_RETIRED` are historical pointers, not current-status flags.** Each one points to the latest value node that was ever in that status — regardless of the object's current status.

- **They may coexist on the same Root, and may point to the same value node.** Example: an object is approved (Final v1.0), put back to Draft (v1.1 on a new value node), then approved again with no changes (v2.0 reuses the Draft's value node). `LATEST_DRAFT` and `LATEST_FINAL` both legitimately point to that same value node.
- **Do NOT delete `LATEST_DRAFT` when creating `LATEST_FINAL`** (or vice versa). Both are correct and should exist.
- The object's *current* status is derived from the open `HAS_VERSION` (the one with `end_date IS NULL`), not from which `LATEST_{STATUS}` pointer exists.

Misreading these pointers as mutually exclusive "current status" markers has caused real regressions — any change that removes one `LATEST_{STATUS}` pointer when another is set is almost certainly wrong.

### Resolving through `LATEST_FINAL` makes unapproved look absent

Lookups that match through `LATEST_FINAL` cannot see a never-approved entity, and typically report it as missing rather than as draft. `CTCodelistGenericRepository.get_codelist_uid_by_submission_value` is the case to know: a codelist that exists but was never approved resolves to `None`, and the caller raises `"The codelist identified by submission value ... was not found"` — so the codelist sits plainly visible in the Library UI while the API insists it does not exist. That reads as an API bug and is not one. When writing a resolver, decide deliberately whether "draft" should surface as a distinct error rather than falling into the not-found path. See `import_sponsor_data/SYSTEM_CODELISTS.md` for the failure modes this produces downstream.
