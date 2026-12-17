# OpenStudyBuilder — Public Mono-Repo

OpenStudyBuilder is a clinical trial metadata management solution. This
repository holds the open-source components: the API, the web frontend, the
Neo4j database setup, the data importers and exporter, the schema migrations,
and the test suites.

## Repository layout

| Directory | Purpose | Stack |
|---|---|---|
| `api/` | REST API. Hosts FastAPI apps off one codebase: `clinical_mdr_api` (port 8000), `extensions` (8009). External read access: see the `consumer_sample` extension ([README](api/extensions/consumer_sample/README.md)) | Python, FastAPI, Neo4j |
| `frontend/` | OpenStudyBuilder web application | Vue 3, Vite, npm |
| `db/` | Neo4j database setup, initialisation, backup and restore | Docker, Python |
| `db_schema_migration/` | Numbered schema migrations and data corrections | Python |
| `import_standards/` | CDISC controlled terminology and data model import | Python |
| `import_sponsor_data/` | Sponsor codelists, dictionaries and mock study data import | Python |
| `export/` | Study data export | Python |
| `osb_auth/` | Shared API client and login (httpx2, Authlib) for the migrations, data corrections, exports and verifications | Python |
| `documentation_portal/` | Documentation site | VitePress, npm |
| `system_tests/` | End-to-end tests: `ui-tests/` (web application) and `neodash-test/` (NeoDash reports) | Cypress, npm |
| `verifications/` | Database and API verification suite | Python, pytest-bdd |
| `load_tests/` | Load tests | Python, Locust |
| `_tools/` | Shared tooling. `build_sbom.py` backs every component's `build-sbom` script | Python |

Each directory has its own README covering what is specific to it. Setup that
several components share is documented here and linked from there.

### SBOM checks

[`_tools/build_sbom.py`](_tools/build_sbom.py) generates the component SBOMs.
The **PR required checks** workflow runs it centrally in **generated_files / sync**
on every pull request. Both warnings and errors fail generation and therefore
block the aggregated **required** check.

Missing licence files must be supplied in the component's `doc/licenses/`
directory. A fallback must match the installed package version; unversioned or
wrong-version fallbacks are still included in the SBOM but raise a blocking warning.
The exit code combines these bits: **1** for warnings, **2** for missing fallback
licences, and **4** for missing required Python packages.

In GitHub Actions, the script automatically emits warning/error annotations.
The workflow continues through all SBOM generators after licence findings, while
keeping failed steps and the job failed. Its final **Publish combined SBOM summary**
step shows one table of components, warning/error counts, and error codes, followed
by all findings grouped by component. Components without a completed generator
(for example, because installation failed) are marked **Not run**, not passed.
Full messages remain in the **Regenerate ... SBOM** step logs.

The workflow sets `SBOM_REPORT_PATH` to collect component results across steps,
then runs `python3 _tools/build_sbom.py --github-summary-from "$SBOM_REPORT_PATH"
--components ...` to publish the combined summary. Without `SBOM_REPORT_PATH`,
a GitHub Actions invocation writes a single-component table directly to its step
summary. Local runs retain ordinary Python logging; `--ado` retains Azure DevOps
formatting.

## Prerequisites

Install these once, before setting up any component.

| Tool | Version | Needed by |
|---|---|---|
| [Docker](https://docs.docker.com/engine/install/) | any recent | `db`, full-stack runs |
| Python | 3.14 | `api`, `db`, `db_schema_migration`, `import_standards`, `import_sponsor_data`, `export`, `osb_auth`, `verifications`, `load_tests` |
| [uv](https://docs.astral.sh/uv/) | latest | every Python component |
| Node.js | 20 | `frontend`, `documentation_portal`, `system_tests` |

Notes:

- On Windows, run the shell scripts under WSL/WSL2, or run a Neo4j Desktop
  database and point the environment variables at it.
- Verify your user is in the `docker` group before starting.
- Every Python component is a separate uv project with its own
  `pyproject.toml` + `uv.lock`, and runs its scripts via `uv run poe <script>`
  (poethepoet) — see [`load_tests/README.md`](load_tests/README.md) and
  [`api/README.md`](api/README.md) for the two components this pattern was
  first adopted in.
  Install its dependencies from inside that directory, not from the repo root.

## Local development setup

Each Python component follows the same three steps. Run them from inside the
component directory.

```sh
cd <component>
uv sync --group dev            # install dependencies
cp .env.example .env           # then edit the values
uv run poe <script>            # see the component README for its scripts
```

### Shortcuts from the repo root

A root `pyproject.toml` defines [poe](https://poethepoet.natn.io/) tasks that forward to
`api/` and `frontend/`. It needs only uv, which you already need; run `uv run poe` to list them.

```sh
uv run poe install                              # uv sync (api) + npm install (frontend)
uv run poe dev                                  # api + frontend dev servers together
uv run poe dev --api-port 8001 --fe-port 5174   # custom ports; frontend is pointed at the API port
uv run poe api dev --port 8001                  # any api poe task: uv run poe api <task> [args]
uv run poe api testunit
uv run poe api test path/to/test.py::test_name
uv run poe fe dev -- --port 5174                # any npm script: uv run poe fe <script> [-- args]
uv run poe fe lint
uv run poe fe test:smoke                        # scripts containing ':' work as-is
```

Extra arguments are passed through to the underlying task. For `fe`, put them after `--`.

To drop the `uv run` prefix, install poe once as a global uv tool:

```sh
uv tool install poethepoet
poe dev                  # same as: uv run poe dev
poe api testunit
poe fe lint
```

### Environment files

Each component reads its own environment file; there is no shared one at the repo root.
Copy the template to `.env` inside the component directory and edit the values:

```sh
cd <component>
cp .env.example .env           # api: cp .env.example .env
```

`.env` files are git-ignored, so local credentials are not committed. The templates document every variable with its default or a placeholder.

| Component | Environment file |
|---|---|
| `api` | `.env.example` |
| `frontend` | `.env.example` |
| `db_schema_migration` | `.env.example` |
| `verifications` | `.env.example` |
| `import_sponsor_data` | `.env.import` |
| `db` | `.env.example` |
| `import_standards` | `.env.example` |
| `export` | `.env.example` |
| `load_tests` | `.env.example` |

### Node components

Node components use npm, not yarn:

```sh
cd <component>
npm ci
```

`system_tests/` is the exception: it has no top-level `package.json`. Its two
suites, `ui-tests/` and `neodash-test/`, are separate npm projects — run
`npm ci` from inside a suite directory.

## Start the Neo4j database

Every backend component talks to the same Neo4j instance. Start it once.

```sh
cd db
# create .env — see db/README.md for the full variable list
./create_neo4j_local.sh
uv sync --group dev
uv run poe init_neo4j
```

The script has no port defaults of its own — it reads them from the `.env` you
create. The values `db/README.md` documents for a local Docker setup:

| Port | Purpose |
|---|---|
| 5074 | Neo4j Browser (HTTP) |
| 5078 | Bolt |

If you run Neo4j Desktop instead, the defaults are 7474 (HTTP) and 7687
(Bolt); set `NEO4J_MDR_HTTP_PORT` and `NEO4J_MDR_BOLT_PORT` accordingly.

Full detail, including how the init script handles clearing and backing up an
existing database: [`db/README.md`](db/README.md).

## Populate the database

The steps below are order-dependent. Each one assumes the previous has
completed.

1. **Initialise the schema** — [`db/`](db/README.md). Creates constraints and
   indexes on an empty database.
2. **Import CDISC standards** — [`import_standards/`](import_standards/README.md).
   Writes directly to Neo4j; the API does not need to be running.
3. **Start the API** — [`api/`](api/README.md). `uv run poe dev` serves on
   port 8000. `NEO4J_DSN` in `api/.env` must carry the Bolt port from step 1:
   the shipped `.env.example` has `7687`, the Docker setup above uses `5078`.
4. **Import sponsor data** — [`import_sponsor_data/`](import_sponsor_data/README.md).
   Imports through the API, so step 3 must be running.

Once the database is populated, start the frontend:

```sh
cd frontend
npm ci
npm run dev        # http://localhost:5173
```

## Running the full stack in Docker

Compose orchestration that brings every component up together is maintained
separately and is not part of this repository. The local setup above is the
supported path for development here.

Individual components ship their own `compose.yaml`, used by their build
pipelines — `api/`, `frontend/`, `documentation_portal/`, `db_schema_migration/`,
`export/`, `import_standards/` and `import_sponsor_data/`. Those build and run
one component at a time rather than the whole solution; see the component
README for what each expects.

## Component documentation

| Component | README |
|---|---|
| API | [`api/README.md`](api/README.md) |
| API extensions | [`api/extensions/README.md`](api/extensions/README.md) |
| Frontend | [`frontend/README.md`](frontend/README.md) |
| Database | [`db/README.md`](db/README.md) |
| Schema migrations | [`db_schema_migration/README.md`](db_schema_migration/README.md) |
| CDISC standards import | [`import_standards/README.md`](import_standards/README.md) |
| Sponsor data import | [`import_sponsor_data/README.md`](import_sponsor_data/README.md) |
| Export | [`export/README.md`](export/README.md) |
| Shared API client and login | [`osb_auth/README.md`](osb_auth/README.md) |
| Documentation portal | [`documentation_portal/README.md`](documentation_portal/README.md) |
| System tests | [`system_tests/README.md`](system_tests/README.md) |
| Verifications | [`verifications/README.md`](verifications/README.md) |
| Load tests | [`load_tests/README.md`](load_tests/README.md) |

## Tests and quality gates

Each component defines its own scripts. Check the component's `pyproject.toml`
`[tool.poe.tasks]` block or `package.json` `scripts` object rather than
guessing.

The most-used ones:

```sh
cd api
uv run poe testunit          # unit tests
uv run poe testint           # integration tests, needs Neo4j
uv run poe lint              # ruff
uv run poe mypy
uv run poe format            # isort then black
uv run poe openapi           # regenerate openapi.json after route changes

cd frontend
npm run lint
npm run test:smoke
```

### Pre-commit hooks

One repo-wide `.pre-commit-config.yaml` covers `api`, `frontend`,
`db_schema_migration`, `verifications` and `import_sponsor_data`. Install once
from the repository root:

```sh
pre-commit install
```

Each hook only runs for files under its component and executes inside it via
`_tools/hooks/run_in.py`, using the component's own tools (`uv sync --group dev`
or `npm install` first). `api` runs isort, black, ruff, mypy and the
`openapi.json` freshness check; `frontend` runs prettier and eslint; the other
Python components run isort, black and ruff. For AI agents,
`.claude/settings.json` runs `_tools/hooks/` during a session: it formats edited
files and blocks hand-edits to generated files (`openapi.json`, lockfiles).

Continuous integration is defined in [`.github/workflows/`](.github/workflows).
`pr-required-checks.yml` detects which paths a pull request touches and
dispatches the matching per-component workflow.

## Security

See [`SECURITY.md`](SECURITY.md).

Licence and contribution terms are per component: where a component directory
contains a `LICENSE.md` or `CONTRIBUTING.md`, that file governs the component.

## AI-agent skills

This repository includes AI-agent skills for common development and review
workflows. Every skill is prefixed `osb-`; invoke one in a supported AI-agent
chat by entering its name, for example `/osb-summarize-pr`.

| Skill | Use it for |
|---|---|
| `/osb-develop-main-api` | Implement or change endpoints in the main Clinical MDR API. |
| `/osb-develop-consumer-api` | Implement or change Consumer API endpoints, flagging changes that break external consumers. |
| `/osb-develop-extensions-api` | Implement or change Extensions API endpoints. |
| `/osb-develop-frontend` | Implement or change the OpenStudyBuilder Vue frontend. |
| `/osb-review-api` | Review API branch changes against `origin/main`. |
| `/osb-review-frontend` | Review frontend branch changes against `origin/main`. |
| `/osb-summarize-pr` | Create one PR description covering all changed components. |
| `/osb-create-pr` | Open a PR for the current branch, filling the repo's PR template. |
| `/osb-summarize-pr-api` | Create a detailed PR description for changes under `api/`. |
| `/osb-summarize-pr-frontend` | Create a detailed PR description for changes under `frontend/`. |
| `/osb-neodash-ai-documentation` | Create NeoDash report documentation with annotated screenshots. |
| `/osb-app-ai-documentation` | Draft User Guide content for the OSB web application with annotated, masked screenshots. |
| `/osb-ci-job-chart` | Chart per-job CI timings for one run, or a baseline beside a new run, to show the effect of a CI change. |

Skill and subagent definitions live in `.claude/skills/` and `.claude/agents/`
at the repository root, so every command is available whichever component you
are working in. Two directories under `.claude/skills/` are deliberately
**not** prefixed — `branch-change-detection` and `logging-standards-helper` are
internal helpers that other skills and agents reference by name, and they are
not invokable as commands. Component-specific coding conventions are in
`api/.claude/rules/` and `frontend/.claude/rules/`.