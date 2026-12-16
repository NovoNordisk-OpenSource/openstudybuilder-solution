# Architecture

## Three-Layer DDD Architecture

The codebase is designed around DDD with a three-layer responsibility segregation. The dependency rules below are the **intent**, and the code already breaks them in the places listed. Two import-linter contracts in `pyproject.toml` enforce them as a **ratchet**: contract 5 (layers: `routers > services > domain_repositories > domains`) and contract 6 (`domains` must not import `models`). `uv run poe lint-imports` checks them, and so does CI (`api-build.yml`).

- Each existing violation is listed in the contract's `ignore_imports`. Never add a line there to make a new import pass; fix the dependency instead.
- When you remove a violating import, delete its `ignore_imports` line in the same change. import-linter fails on an ignore that no longer matches anything.
- The layers contract also checks indirect paths. A domain or repository module that imports something which in turn imports a service breaks it too.

### 1. Domain Layer (`clinical_mdr_api/domains/`)
- Contains all business logic
- Aggregate roots are the central concept
- **Intended** to be independent of the other layers. Imports from `common` (`common.exceptions`, `common.config`, `common.utils`) and from `clinical_mdr_api.utils` are accepted.
- **Known violations (do not add more):**
  - `clinical_mdr_api.services.user_info.UserInfoService`, used by 15 modules (`versioned_object_aggregate.py`, `study_definition_aggregates/root.py` and 13 modules in `study_selections/`) to resolve user names inside aggregates. They import it from `clinical_mdr_api.domains.user_info`, which re-exports it, so the upward dependency is a single import with a single `ignore_imports` entry. Below the service layer (domains, repositories, API models), import `UserInfoService` from `domains.user_info`, never from `services.user_info`.
  - Pydantic API models from `clinical_mdr_api.models`, in 21 modules: mostly CT term models (`models.controlled_terminologies`), plus `models.odms`, `models.generic_models` and `models.utils`. Used by `odms/`, `syntax_templates/`, `syntax_pre_instances/` and `study_selections/`, and once each by `biomedical_concepts/`, `concepts/` and `libraries/`. The CT term models (`SimpleTermModel`, `SimpleCTTermNameAndAttributes`, `SimpleCTTermNameWithConflictFlag`) are imported from `clinical_mdr_api.domains.ct_term_models`, which re-exports them, so that dependency is a single `ignore_imports` entry. Import them from there in the domain layer.
  - `clinical_mdr_api.domain_repositories.models` (neomodel classes), in 1 module: `study_selections/study_selection_arm.py` uses `StudyArm` in type annotations.
- Each aggregate typically has its own subdirectory

### 2. Repository Layer (`clinical_mdr_api/domain_repositories/`)
- Responsible for persistence and restoration of aggregates to/from Neo4j
- Handles concurrency control: loading with `for_update=True` takes a **pessimistic** write lock (see "Concurrency" in `database.md`)
- **Intended** to depend only on the domain layer (specifically the aggregate it persists). Mostly true for aggregates: only 8 repository modules import another context's domain package, mainly study selection repositories importing `study_definition_aggregates`. Beyond the domain layer it also depends on:
  - `common` (`utils`, `exceptions`, `config`, `neomodel`, `telemetry`, `auth`), which is expected;
  - `clinical_mdr_api.repositories` (28 modules), for `CypherQueryBuilder` and the filter helpers;
  - Pydantic API models from `clinical_mdr_api.models` (83 modules), because many repositories build Pydantic models directly: CT term summaries such as `SimpleTermModel` and `SimpleCTTermNameAndAttributes`, ODM models such as `OdmAliasModel`, and `GenericFilteringReturn` for paged results;
  - `clinical_mdr_api.services`, which is a violation: `UserInfoService` (14 modules, imported through `domains.user_info` as above). Do not add more. Transaction and version-diff helpers that repositories need live in `domain_repositories/_utils/` (`transactions.ensure_transaction`, `version_diffs.calculate_diffs`); `services/_utils.py` re-exports them for services. Put new helpers that repositories use there, not in `services/_utils.py`.
- Round-trips aggregates through `repository_closure_data` (see below)

#### How aggregates round-trip through a repository

Every aggregate-backed write follows the same protocol: `find_by_uid(..., for_update=True)` (or `find_by_study(...)`), call business methods on the aggregate, then `save(aggregate)`. On load, the repository stores whatever it needs for the save in the aggregate's `repository_closure_data` field: database handles plus the state as loaded. `save()` diffs the current state against that "before" state and writes only what changed. Only the repository may read or write `repository_closure_data`; domain and service code must never touch it.

The DDD guide calls this the Memento pattern, but only one repository implements it literally. There are three variants; follow the one the neighbouring code uses:

| Variant | "Before" state in the closure | Change detection | Saves per load |
|---|---|---|---|
| **Study definition** (`domain_repositories/study_definitions/`) | `StudyDefinitionSnapshot` (a real memento) plus `_AdditionalClosure` with the neomodel root, value and version relationships | `previous_snapshot == current_snapshot` in `_save` | One. The instance becomes read-only after `save` |
| **Library items** (`library_item_repository.py` and repositories built on it, e.g. `concepts/concept_generic_repository.py`, `odms/generic_repository.py`) | Tuple `(root, value, library, copy.deepcopy(ar))` | Field and `item_metadata` comparison against the deep copy in `_update` | Many. The closure is refreshed after each `save` |
| **Study selection collections** (e.g. `study_selections/study_objective_repository.py`) | The list of selection VOs as loaded | Per-position **object identity** (`selection is not closure_data[i]`) | One |

Rules that follow from this:

- **Study definition:** the aggregate exposes `get_snapshot()` and `from_snapshot()` for the repository and nothing else. New persisted state must be added to `StudyDefinitionSnapshot` and to both methods, or `_save` will not see it change. The base repository also keeps an identity map, so loading the same study for update twice in one request returns the same object.
- **Library items:** `find_by_uid_2` / `find_by_uid_optimized` set `RETRIEVED_READ_ONLY_MARK` unless `for_update=True`, and `save()` refuses such instances.
- **Selection collections:** identity comparison only works because the selection VOs are `@dataclass(frozen=True)`. Never mutate a selection VO in place; replace it with a new instance, or `save()` will silently skip the change.
- The per-item selection repositories built on `study_selections/base.py` (`StudySelectionRepository`) keep no closure at all. They re-read the existing node on save and pass before and after to `_manage_versioning_with_relations` for the audit trail.

### 3. Service Layer (`clinical_mdr_api/`)
- **Routers** (`routers/`) - Define FastAPI routes
- **Services** (`services/`) - Convert API requests to repository/domain calls and results to responses
- **Models** (`models/`) - Pydantic models for request/response validation
- Only services depend on repositories; routers depend on services

**Exceptions are NOT part of this layer and do not live under `clinical_mdr_api/`.** They are shared across all three apps and are defined in `common/exceptions.py` — import them with `from common.exceptions import NotFoundException, ...`. There is no `clinical_mdr_api/exceptions/` module; never create one. See `api-conventions.md` for the full exception-to-status-code table.

**Key Principle**: Layers communicate through public interfaces. Names without leading underscores are public API. This enables loose coupling and independent evolution of each layer.

## Packages outside the three layers

`clinical_mdr_api/` contains several packages the three-layer model does not describe. Do not assume a package belongs to a layer because its name resembles one.

### `repositories/` — NOT the repository layer

**This is a second, non-DDD persistence package, distinct from `domain_repositories/`.** Confusing the two is the most likely architectural mistake in this codebase.

- `repositories/libraries.py`, `ct_catalogues.py`, `ct_packages.py`, `system.py` hold plain functions issuing raw Cypher via `neomodel.db.cypher_query`. They return dicts and lists, not aggregates, and there is no closure-data round-trip and no `for_update` locking. Services call them **directly**, bypassing the domain layer entirely — see `services/controlled_terminologies/ct_catalogue.py` and `services/system.py`.
- `repositories/_utils.py` is shared query infrastructure: `CypherQueryBuilder`, `FilterOperator`, `FilterDict`, `ComparisonOperator`, wildcard/sort/version filter helpers. **Routers import `FilterOperator` from here directly** (see `routers/syntax_instances/*.py` and `routers/studies/*.py`). That is established convention, not a layering violation — do not "fix" it.

So there are two persistence paths. Aggregate-backed reads and all writes go through `domain_repositories/`; some read-only and reporting queries go through `repositories/`. When adding a query, follow whichever path the neighbouring code uses rather than converting one to the other.

### The remaining packages

- **`listings/`** (`query_service.py`) - Direct-Cypher listing and reporting queries, built on `repositories/_utils`. Also outside the DDD path.
- **`utils/`** - Top-level helpers (`db_result_to_list`, `snake_to_camel`, `camel_to_snake`, …) plus `api_version.py`, `db_integrity_checks.py`, `neomodel_schema.py`. Imported as `from clinical_mdr_api import utils`. Distinct from `tests/utils/`.
- **`descriptions/`** (`general.py`) - Shared OpenAPI description constants such as `CHANGES_FIELD_DESC`, imported by ~46 modules. Reuse these rather than retyping description strings in a router.
- **`hooks/`** (`schemathesis_hooks.py`) - Hooks for the Schemathesis contract tests.
- **`developer_tools/`** (`networksimulator.py`) - Local developer utility; not part of the served application.

## Development Workflow for New Features

Follow this order when implementing features:

1. **Domain layer first** - Design and test business logic (can be done independently)
2. **Repository layer** - Implement persistence (should depend only on the domain layer and `common`; see the known exceptions above)
3. **Service layer** - Wire up API endpoints (depends on repositories)

This inside-out approach allows incremental development with testing at each layer.
