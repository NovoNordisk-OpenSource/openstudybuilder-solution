## V 2.13

## Highlights

- **Neo4j 2026.09 or later is now required.** Search now uses Cypher 25 vector and full-text search syntax, so a Neo4j database you run yourself must be at version 2026.09 or later. The database image in this repository already uses the latest Neo4j Enterprise release. See **Running the application**.
- **Breaking changes in the API.** Study data suppliers are added with `POST` and edited with `PATCH` instead of `PUT`. `GET /ct/codelists/full-text-search` and `GET /ct/codelists/full-text-search-by-term` were removed in favour of advanced search. The therapeutic area, indication and diagnosis group in the consumer API study metadata are now dictionary terms with a different shape. A unit definition marked as a master unit must now also be convertible. Clients using any of these need updating.
- **Sponsor-defined codelists have their own catalogue.** A new OSB CT catalogue holds sponsor-defined codelists such as unit dimensions and subsets, epoch and visit types and syntax categories, which the API and the sponsor data import now look up there instead of in SDTM CT. Catalogues can be created with `POST /ct/catalogues`.
- **Advanced search is available.** Table search fields can be limited to chosen fields, keep search terms separate from filters, and show the search mode on the search options button. Default search settings are in User Preferences. Semantic search is included behind a feature flag.
- **The Protocol SoA can be laid out on its own.** Study authors can add custom rows, set a row order and show or hide rows on the Protocol SoA independently of the Detailed SoA, under _Define Study › Study Activities_. The layout is used on screen, in downloads and in locked-version snapshots, and is available through new `protocol-soa-*` endpoints.
- **Studies can define subgroups and stratification.** Subgroup and stratification factors and levels can be set up under _Define Study › Study Structure_, linked to study design populations and to a new study branching cohort type.
- **Activity instances can be derived.** An activity instance can be marked as derived from other instances, with its derivation specification and ADaM parameters, using the new Derived mode of the activity instance form in _Concepts › Activities_.
- **Studies record their MedDRA versions.** A study can select the MedDRA dictionary versions it uses on _Manage Study › Data Standard Versions_, and the sponsor data seeds the MedDRA versions.
- **New sponsor model versions can be imported.** An import dialog in _Data Exchange Standards › Sponsor SDTM_ detects unknown CSV fields, helps create a new schema definition, and shows the data differences between sub-versions of the same IG version.
- **Standards Import tracks review progress per catalogue.** The release page in _Code Lists › Import_ shows review progress and open findings per catalogue and filters by catalogue. The `standards_import` feature flag is now off by default and the menu entry requires the Library.Import role.
- **Users are signed out after inactivity.** The application signs users out after a configurable period of inactivity, warns them beforehand and tracks activity across browser tabs. It is controlled with `IDLE_TIMEOUT_ENABLED` and `IDLE_TIMEOUT_MINUTES`.
- **The consumer API returns more data.** It adds controlled terminology listings (codelists, terms, catalogues and packages), activity, activity instance and activity item class listings and a trial summary endpoint, and the study metadata now includes study compounds and compound dosings and study design populations with their cohorts.
- **Table columns can be reordered.** Columns can be dragged into a new order, which is saved per user and table. Pinned columns stay in place.
- **Locking a study no longer fails intermittently.** Two causes of occasional errors and worker crashes when locking a study were fixed.
- **The interface language can be configured.** Users can choose an interface language in User Preferences from the languages listed in the `SUPPORTED_LANGUAGES` setting. English is the only language included.
- **Data corrections have their own framework.** A reusable data-correction framework now lives in `db_change_framework/` and public corrections in `db_data_corrections/`. `db_schema_migration/` holds schema migrations only. See **Renamed and moved**.
- **Scripts share one login.** The new `osb_auth/` package handles login for the migration, data-correction, export and verification scripts, supports an API token, client credentials or browser login, and refreshes the token automatically.
- **Docker Compose deployments have new and renamed settings.** The Standards Import CDISC URL setting is renamed, the frontend gains the inactivity sign-out settings, the API gains `SUPPORTED_LANGUAGES` and the `PRELOAD_EMBEDDING_MODEL` build option, and the database password comes from `NEO4J_MDR_AUTH_PASSWORD`. See **Running the application**.
- **User guides were refreshed.** The Study Visits guide was updated and clarified, and the Study Activities guide was restructured into quick guides, procedures and troubleshooting, with its data specification content moved to the Study Data Specifications guide.

## New features

- **api:** Added study dictionary selections, so a study can record which MedDRA versions it uses: `/studies/{study_uid}/study-dictionary-selections`.
- **api:** Added the `SUPPORTED_LANGUAGES` setting, which lists the interface languages users can choose in their preferences, the first being the default.
- **api:** Added study subgroup and stratification factors and levels, linked to study design populations and to a new study branching cohort type, under `/studies/{study_uid}/study-subgroup-factors` and `/studies/{study_uid}/study-stratification-factors`, with matching `-levels` endpoints.
- **api:** Added derived activity instances: an instance can be marked as derived from other instances, with its derivation specification and ADaM parameters, and each activity item class link states whether it applies to collected instances, derived instances or both.
- **api:** Added sponsor model version import: `POST /standards/sponsor-models/imports/analysis` checks uploaded CSV files and reports unknown fields, `POST /standards/sponsor-models/imports` imports them, and `GET /standards/sponsor-models/schema/{schema_version}/yaml` returns a schema definition.
- **api:** Added Protocol SoA layout endpoints: `GET`/`PUT /studies/{study_uid}/protocol-soa-row-order` and `GET`/`POST /studies/{study_uid}/protocol-soa-custom-rows`. The layout applies wherever the Protocol SoA is produced - on screen, in downloads and in locked-version snapshots.
- **api:** Added `POST /ct/catalogues` for creating controlled terminology catalogues, and a new OSB CT catalogue for sponsor-defined codelists.
- **api:** Added advanced search: a search can be limited to chosen fields, full-text search is available on more listings, and each listing publishes its searchable fields (for example `GET /ct/codelists/table-schema`). Semantic search is included behind a feature flag.
- **frontend:** Added MedDRA version selection to Data Standard Versions (Manage Study › Data Standard Versions).
- **frontend:** Added a language preference (User Preferences) and the groundwork for translating the user interface. English is the only language included.
- **frontend:** Added subgroup and stratification factors and levels to Study Structure (Define Study › Study Structure).
- **frontend:** Added a Derived mode to the activity instance form (Concepts › Activities).
- **frontend:** Added an import dialog for new sponsor model versions (Data Exchange Standards › Sponsor SDTM). It detects unknown CSV fields, helps create a new schema definition, and shows the data differences between sub-versions of the same IG version.
- **frontend:** Added custom rows, a separate row order and per-row show/hide to the Protocol SoA (Define Study › Study Activities). The show/hide icons moved from the Detailed SoA to the Protocol SoA.
- **frontend:** Added advanced search options to table search fields, with search terms kept separate from filters and default search settings in User Preferences.
- **frontend:** Added automatic sign-out after a period of inactivity, with a warning dialog beforehand and activity tracked across browser tabs. It is configured with `IDLE_TIMEOUT_ENABLED` and `IDLE_TIMEOUT_MINUTES`.
- **import_sponsor_data:** Added a script that loads the OSB CT catalogue and its codelists.

## Improvements

- **api:** Sped up loading activity instance classes and activity item classes, which could time out on large batches.
- **api:** Added study design populations, with their linked cohorts, to the study metadata returned by the consumer API.
- **api:** Added controlled terminology listings (codelists, terms, catalogues and packages) and activity, activity instance and activity item class listings to the consumer API.
- **api:** Extended Standards Import: the release summary counts open and informational findings per catalogue, codelists with nothing to review can no longer be marked as reviewed, and `GET /standards-import/resolution-rules/overview` lists the resolution rules. The `standards_import` feature flag is now off by default.
- **api:** Added a trial summary endpoint to the consumer API.
- **api:** Allowed study arms to be inserted at a given position: `POST /studies/{study_uid}/study-arms` and its batch endpoint accept an `order`, existing arms shift to make room, and batch responses report the final order.
- **api:** Moved the lookup of sponsor-defined codelists, such as unit dimensions and subsets, epoch and visit types and syntax categories, to the OSB CT catalogue. A unit definition marked as a master unit must now also be convertible, otherwise it is rejected.
- **api:** Added an empty Protocol Section column to the Protocol SoA output.
- **api:** Placed new custom Protocol SoA rows at the top of their group until they are reordered.
- **api:** Changed the therapeutic area, indication and diagnosis group in the consumer API study metadata to dictionary terms: they now carry the dictionary code, drop the controlled terminology fields, and `sponsor_preferred_name` becomes `name`. **Breaking.**
- **api:** Allowed an activity instance's activity items, in particular the domain, to depend on the SDTMIG version.
- **api:** Allowed "Whole words only" as the default search mode in preferences.
- **api:** Removed `GET /ct/codelists/full-text-search` and `GET /ct/codelists/full-text-search-by-term`, which advanced search replaces, and added the `PRELOAD_EMBEDDING_MODEL` build option that downloads the semantic-search model into the image at build time. **Breaking.**
- **api:** Changed how study data suppliers are saved: `POST /studies/{study_uid}/study-data-suppliers` adds suppliers, and `PATCH /studies/{study_uid}/study-data-suppliers/{study_data_supplier_uid}` replaces the former `PUT`. **Breaking.**
- **api:** Added study compounds and compound dosings to the study metadata returned by the consumer API.
- **db:** Added an optional way to run the local Neo4j database directly on the host (macOS, Linux or WSL) instead of in Docker, with `db/create_neo4j_native.sh`.
- **db:** Stopped loading dummy data into the database image at build time.
- **db_change_framework:** Added a reusable framework for database data corrections, with change-log capture, its own tests and an example batch to copy. It was extracted from `db_schema_migration`.
- **db_data_corrections:** Added a package for data corrections built on the new framework. It currently holds the operator tool that wipes a study.
- **db_schema_migration:** Removed the legacy data corrections and their engine from this folder, which now holds schema migrations only.
- **documentation_portal:** Restructured the Study Activities user guide into quick guides, procedures for experienced users and troubleshooting, with new screenshots. The Study Activity Instances, Operational SoA and Auxiliary Devices content moved to the Study Data Specifications guide.
- **documentation_portal:** Clarified the Study Visits user guide on visit naming, technical placeholder visits, epoch selection, early discontinuation visits and the "Baseline shown as time 0" setting.
- **documentation_portal:** Refreshed the Study Visits user guide with clearer Timeline View and Table View workflows, a new section layout and updated screenshots.
- **frontend:** Allowed a system announcement to be hidden for 24 hours.
- **frontend:** Preserved line breaks in system announcements.
- **frontend:** Rewrote the online help for Study Activities and the Schedule of Activities (Define Study › Study Activities).
- **frontend:** Added per-catalogue review progress to the Standards Import release page (Code Lists › Import), with listings filtered by catalogue and a single Open issues / To review / All filter in the review dialog. The menu entry now requires the Library.Import role.
- **frontend:** Simplified the activity exchange dialogs in studies and the library to show the activity hierarchy on one line.
- **frontend:** Showed the current page name in the browser tab title.
- **frontend:** Updated the arm, branch and cohort forms on Study Structure (Define Study › Study Structure).
- **frontend:** Improved drag-and-drop row reordering in the Protocol SoA (Define Study › Study Activities), with a clearer insertion line and a predictable drop position.
- **frontend:** Added tooltips to the alert icons on the Study Activity Instances page.
- **frontend:** Showed which SDTMIG version an activity item applies to in the activity instance form (Concepts › Activities).
- **frontend:** Added a search-mode indicator to the search options button: it shows the chosen mode with a tooltip, and holding it down offers a quick choice of modes.
- **frontend:** Switched the codelist search in the activity instance wizard (Concepts › Activities) to advanced search, and updated how relevance scores are shown in search results.
- **frontend:** Added tooltips to the status filters and row badges in Study Activities (Define Study › Study Activities).
- **frontend:** Updated Study Data Suppliers (Manage Study › Study Data Suppliers) to save through the new endpoints.
- **frontend:** Added drag-and-drop column reordering to tables. Pinned columns stay in place, and the order is saved per user and table.
- **frontend:** Updated the About page to show each component's own SBOM, so the listings always match the component that was built.
- **import_sponsor_data:** Updated the pharmacologic class (PCLASS) data in the sponsor data.
- **import_sponsor_data:** Added the FDA Technical Specification Name and Version trial summary parameter to the sponsor data. The number of cohorts in the Trial Summary now uses the value given under Other Study Attributes when there is one.
- **osb_auth:** Added a shared login package for the migration, data-correction, export and verification scripts. It supports an API token, client credentials or browser login, logs in on the first request and refreshes the token before it expires, which also gives the export scripts the API-token mode.
- **repository root:** Set the database password in the root `compose.yaml` from `NEO4J_MDR_AUTH_PASSWORD`.

## Bug fixes

- **api:** Fixed an activity returning a 500 error (`GET /concepts/activities/activities/{activity_uid}`) after one of its draft activity instances was deleted.
- **api:** Fixed editing an activity's instance link in the SoA, which proposed instances of outdated activity versions. Only instances of the latest final activity version are offered now.
- **api:** Fixed a remaining cause of intermittent errors, and occasional worker crashes, when locking a study (`POST /studies/{study_uid}/locks`).
- **api:** Fixed authorisation in the API's interactive documentation: the OpenAPI specification declares bearer authentication on protected operations again.
- **api:** Fixed an intermittent 500 error when locking a study, caused by the Protocol SoA and Protocol lab SoA documents being built at the same time (`POST /studies/{study_uid}/locks`).
- **api:** Fixed creating Numeric Findings activity instances, which always failed on a mandatory item class that no longer exists. The test name is now read from the test name item.
- **api:** Fixed Study Population (Define Study › Study Population) failing with a "CTTerm not found" error after a therapeutic area, indication or diagnosis group was saved.
- **api:** Fixed a range of API error responses found by contract testing: unknown references in several endpoints now return 404 instead of 500 or 400, and template activation no longer fails when one of its pre-instances was deleted.
- **db:** Fixed the NeoDash Laboratory Data Specification report: visits without a study day, such as unscheduled visits and non-visits, are no longer dropped, the Visit tab follows the activity instances, and a warning shows when a selected visit class has no remaining assessments.
- **db_schema_migration:** Fixed the migration 024 verification, which failed on visits created with a suffix through the API.
- **frontend:** Fixed creating medicinal and pharmaceutical products (Concepts › Interventions), which failed because numeric values were sent as text.
- **frontend:** Fixed activity item class names missing from the activity instance wizard (Concepts › Activities).
- **frontend:** Fixed the activity, group, subgroup and activity instance overview pages (Concepts › Activities) failing to load in Safari.
- **frontend:** Fixed Study Activities (Define Study › Study Activities) keeping deleted rows selected after a batch delete, limited the time units offered in visit forms to days, weeks and years, and added a note on a sub-study's status table about where lock, unlock and release are available.
- **import_sponsor_data:** Fixed sponsor data imports failing on the terms of paired codelists. Codelists are now paired after they are created, and a new checker validates the sponsor CSV files offline (`uv run poe checkcsv`).
- **import_sponsor_data:** Fixed the sponsor library import to read the NCI preferred name from the `NCI_PREFERRED_NAME` column.
- **import_sponsor_data:** Fixed the library parameter the sponsor data importer sends to the API.
- **import_sponsor_data:** Removed the obsolete combined test name and code item class from the sample data.
- **import_sponsor_data:** Corrected the activity instance sample data so instances reference the right sub-domain classes.
- **import_sponsor_data:** Fixed re-importing existing sponsor terms, which created and approved a new name version for every term even when the name was unchanged.

## Renamed and moved

A few paths moved this release, mostly because the data-correction framework got its own folders. Update any paths you reference:

| Was | Now |
|---|---|
| `db_schema_migration/data_corrections/` (framework and templates) | `db_change_framework/` |
| `db_schema_migration/data_corrections/correction_wipe_study.py` | `db_data_corrections/db_data_corrections/correction_wipe_study.py` |
| `frontend/public/LICENSE-<old repository name>.md` | `frontend/public/LICENSE-<folder>.md` |
| `docs/adr/0005-bump-neo4j-min-version-2026-09.md` | `docs/adr/0006-bump-neo4j-min-version-2026-09.md` |
| `system_tests/…/library/functional_scenarios/concepts/activities/*.feature` | `system_tests/…/library/functional_scenarios/concepts/activities/general/*.feature` |
| `system_tests/…/define_study/study_structure/` feature files with dashes | the same files with snake_case names |

The legacy data corrections that lived in `db_schema_migration/data_corrections/` were removed rather than moved.

## Running the application

Ports, URLs and the gateway are unchanged: the application is still reached through the gateway on port 8080.

What did change:

- **Neo4j version.** Neo4j 2026.09 or later is required. The database image built from `db/` uses the latest Neo4j Enterprise release, so only a database you run yourself needs upgrading.
- **Database password.** The `database` service in `compose.yaml` now sets its own password from `NEO4J_MDR_AUTH_PASSWORD`, the same variable the role passwords already use.
- **Standards Import CDISC URL.** The `api` service setting `NEO4J_STANDARDS_IMPORT_CDISC_API_BASE_URL` is renamed `STANDARDS_IMPORT_CDISC_API_BASE_URL`. It defaults to `https://library.cdisc.org/api`; set it to empty to turn release discovery off. If you keep your own compose file, rename it.
- **Inactivity sign-out.** The `frontend` service accepts `IDLE_TIMEOUT_ENABLED` and `IDLE_TIMEOUT_MINUTES`.
- **Interface languages.** The API reads `SUPPORTED_LANGUAGES`, a comma-separated list of interface languages with the default first. `api/.env.example` sets it to `en`.
- **Semantic search model.** The `PRELOAD_EMBEDDING_MODEL` build argument (default `false`) downloads the semantic-search model into the API image at build time, instead of on the first request after each start. `EMBEDDING_MOCK=true` replaces the model with fake vectors for local development.
- **Export image.** `export/compose.yaml` builds with the new `osb_auth/` folder as an additional build context.
- **Database image.** The database image no longer loads dummy data when it is built.
- **Running Neo4j without Docker.** `db/create_neo4j_native.sh` installs and starts Neo4j directly on the host (macOS, Linux or WSL) as an optional alternative to the Docker database.

## Internal / Infrastructure

- **.github:** Added a per-pull-request API coverage table to CI.
- **.github:** Added a condition to skip the verifications build job on CVE findings.
- **.github:** Made CI regenerate out-of-date generated files and commit them to the pull request branch.
- **.github:** Started the Schemathesis test shards earlier in CI.
- **.github:** Fixed a CI workflow step that reported no match on large change sets.
- **.github:** Sped up CI by splitting the API unit tests into parallel shards, cleaning up in the background and using a lighter checkout.
- **.github:** Excluded binary file types such as images, fonts and documents from secret scanning.
- **_tools:** Fixed the editor hooks that protect generated files.
- **_tools:** Added a CI job chart script for judging CI changes.
- **_tools:** Sped up the Consumer API and Standards Import test jobs in CI.
- **_tools:** Added AI-assisted development tooling: Claude Code hooks, a Neo4j MCP server configuration and a single pre-commit configuration at the repository root.
- **api:** Upgraded filelock.
- **api:** Fixed database queries that used nested string interpolation after the Cypher 25 update.
- **api:** Documented the API's layered architecture and added import rules that enforce it.
- **api:** Published combined API test coverage in each CI run.
- **api:** Split the slowest CI test shards so pull request checks finish sooner.
- **api:** Fixed flaky tests caused by colliding test data, a moving menu and a slow listing.
- **api:** Fixed file ownership in the production API image so it runs as a non-root user.
- **api:** Updated the database queries to Cypher 25 and replaced most deprecated APOC procedures, in the API and the database tooling.
- **api:** Used a mock of the semantic-search model in the integration and consumer API tests to cut their memory use; `EMBEDDING_MOCK=true` does the same for local development.
- **docs:** Added a pull request check for architecture decision record numbering, and renumbered a duplicate record.
- **documentation_portal:** Upgraded the Alpine packages in the documentation portal and frontend web server images to pick up security fixes.
- **documentation_portal:** Added reviewed exceptions to the npm audit check for the documentation portal and frontend.
- **frontend:** Upgraded dompurify in the frontend and documentation portal to fix vulnerabilities.
- **frontend:** Added smoke tests that fill in and save 14 frontend forms.
- **frontend:** Checked every request the frontend sends in smoke tests against the API specification.
- **frontend:** Enabled the frontend unit tests in CI.
- **frontend:** Upgraded cross-spawn in the frontend to fix an npm audit finding.
- **frontend:** Updated third-party licence files across components.
- **neodash:** Fixed the NeoDash image build to install yarn.
- **repository root:** Added task shortcuts that run API and frontend commands from the repository root with only uv installed, plus `.env.example` templates for `export` and `load_tests`.
- **system_tests:** Completed the Study Title test specifications.
- **system_tests:** Rewrote the Study Title test specifications so they describe the application behaviour and the requirement they cover.
- **system_tests:** Renamed the Study Structure feature files to snake_case.
- **system_tests:** Made pull request checks fail when a licence file is missing or outdated, and added the missing licence files.
- **system_tests:** Added end-to-end tests for advanced search user and global preferences.
- **system_tests:** Added end-to-end tests for Protocol SoA reordering.
- **system_tests:** Upgraded minimatch in the system tests to fix a vulnerability.
- **system_tests:** Added end-to-end tests for advanced search when adding library activities to a study.
- **system_tests:** Upgraded glob and cross-spawn in the system tests to fix vulnerabilities.
- **system_tests:** Added end-to-end tests for advanced search on the library activities pages.
- **system_tests:** Added end-to-end tests for advanced search on the code list pages.
- **system_tests:** Added end-to-end tests for the remaining NeoDash report pages.
- **system_tests:** Fixed end-to-end tests, including combined search and status filters, and added missing CRF tests.
- **system_tests:** Added end-to-end tests for comparing study versions.
- **system_tests:** Fixed the end-to-end tests for study compound dosings.
- **system_tests:** Fixed the end-to-end tests for study activity process scenarios.
- **system_tests:** Fixed the end-to-end tests for auxiliary devices.
- **system_tests:** Fixed end-to-end tests that failed during verification of the previous release.
- **system_tests:** Corrected the wording of the study activities export test specification.
- **system_tests:** Updated every Gherkin feature file, in the system tests and the API acceptance tests, to reference the user requirement it tests.
- **system_tests:** Added end-to-end tests for CRF comment items.
- **system_tests:** Added end-to-end tests for copying the study structure from another study.
- **verifications:** Upgraded pydantic in the verifications for Python 3.15.

## V 2.12

## Highlights

- **Study Visits gained visit order, suffixes and expected time.** Visits can carry an A/B/C suffix and an expected time, the Schedule of Activities header can be shown, there is a visit catalogue, and duplicated visits get a unique number.
- **Migrated studies are supported end to end.** A study can be flagged as migrated and carry a migration comment, shown on the Study Type in Study Properties. The epoch lag time UI is available for migrated studies, and a feature flag can show it on all studies. The indicator and comment can also be set through the study API.
- **Age rules were added to Study Properties.** The Age at Baseline Rule and Age Group Rule are managed at *Studies › Define Study › Study Properties › Age Rules*, and the consumer API exposes them.
- **Study Auxiliary Devices were added.** Devices can be selected per study, are exposed in the consumer API, and the feature sits behind a feature flag that is off by default.
- **Study design population is available.** Subgroups and strata can be defined under Study Design.
- **Studies can now be compared.** A Study Comparison page appears in the Studies sidebar, backed by `GET /studies/{study_uid}/comparison`.
- **CRFs can now be compared.** A Compare tab in the CRF Builder compares CRF definitions, and `POST /odms/metadata/xmls/parse` parses ODM XML for comparison.
- **Footnotes in the Protocol are easier to manage.** A "Manage footnotes" menu is available in the Protocol and Protocol Lab Schedule of Activities layouts, and footnotes on checkmarks now carry over from hidden rows.
- **Controlled terminology can be updated from within the application.** A new Standards Import in the Library downloads CDISC controlled terminology packages, compares them with what is loaded, and lets you review codelist and term changes, resolve inconsistencies and assess the impact on sponsor content before applying them. See **Running the application**.
- **Feature flags now keep a history.** Changes are recorded at feature and table level, and `GET /feature-flags` now requires the ANY role.
- **A sample extension shows how to read library data from outside the application.** `GET /consumer-sample/ct-terms` on the Extensions API returns controlled terminology read-only, and the documentation no longer presents the Consumer API as a public component.
- **Breaking changes in the API.** Activity Item Class `display_name` is now `label`, Control Type is multi-select and its field is renamed, and the topic code reference table moved from the main API to the consumer API. Clients reading those fields need updating.
- **Docker Compose deployments need new settings.** The `api` service gains Standards Import settings, the gateway accepts larger uploads on `/api/`, and compose now requires `NEO4J_MDR_AUTH_PASSWORD`. See **Running the application**.
- **User guides were extended.** New or restructured guides cover NeoDash reports, Study Properties, study population, study structure, Activity Instance export, epoch lag time, auxiliary devices, age rules and the Activity Concepts Quick Guides.

## New features

- **api:** Added Age at Baseline Rule and Age Group Rule as study fields, with two new sponsor code lists. The consumer API exposes them as `age_bl_rule` and `age_grp_rule`.
- **api:** Added Study Auxiliary Devices, available under `/studies/{study_uid}/study-auxiliary-devices`, with `auxiliary_devices` in the consumer API and an algorithm attribute on controlled terminology terms.
- **api:** Added Study Comparison — `GET /studies/{study_uid}/comparison`.
- **api:** Added `GET /system/settings`, which reports instance settings, and the `STUDIES_STUDY_NUMBER_REGEX` environment variable to configure the study number pattern.
- **api:** Added free-text dose values on study compounds, and `GET /concepts/medicinal-products` can now be filtered by dose. The pharmacological class is shown in the study compound overview.
- **api:** Added optional comments on migrated studies to `POST /studies`, the clone endpoint and study updates.
- **api:** Added support for comment items in ODM, with a CRF item form switch.
- **api:** Added ODM XML parsing — `POST /odms/metadata/xmls/parse`.
- **api:** Added the `consumer_sample` extension to the Extensions API, with `GET /consumer-sample/ct-terms`. It is read-only and needs Library read access.
- **api:** Added feature flag history at feature and table level.
- **api:** Added a Standards Import service to the main API, with a configuration page under Administration.
- **frontend:** Added a Standards Import area in the Library for downloading CDISC controlled terminology packages, reviewing the differences against loaded content, working through review items and sponsor impact, and following the findings on a dashboard. The key for the CDISC service is entered on its configuration page.
- **frontend:** Added a Study Comparison page in the Studies sidebar.
- **frontend:** Added the Age Rules tab — *Studies › Define Study › Study Properties › Age Rules*.
- **frontend:** Added study design population, with subgroups and strata, under Study Design.
- **frontend:** Added a "Manage footnotes" menu to the Protocol and Protocol Lab Schedule of Activities layouts, and carried footnotes on checkmarks over from hidden rows. Footnotes that only point to hidden rows are no longer returned.
- **frontend:** Added visit order, an A/B/C suffix, expected time and a Schedule of Activities header to Study Visits, together with a visit catalogue and a unique number when a visit is duplicated.
- **frontend:** Added a Compare tab to the CRF Builder.
- **frontend:** Added feature flag history in Administration › Feature Flags.
- **frontend:** Added the migrated-study indicator and comment to the Study Type shown in Study Properties.

## Improvements

- **api:** Renamed the Activity Item Class `display_name` to `label`. `GET /v1/library/activity-item-classes` in the consumer API now returns `label`. **Breaking.**
- **api:** Made Control Type a multi-select, with the field renamed to `control_type_codes`. **Breaking.**
- **api:** Moved the topic code reference table from the main API to the consumer API and added the missing variables to it. **Breaking.**
- **api:** Made `title` optional on `POST /studies` and the clone endpoint.
- **api:** Allowed square brackets in syntax templates.
- **api:** Required the ANY role for `GET /feature-flags`.
- **api:** Added `activity_instances` and `end_date` to the ODM `fields` parameter.
- **api:** Added compound information to the Trial Summary query.
- **api:** Allowed `migrated_study_indicator` to be set through the study API.
- **api:** Added a feature flag for the epoch lag time, `study_epoch_ae_lag_time`, which is on by default.
- **api:** Added warnings on data supplier rules whose activity mapping is retired.
- **api:** Added an Algorithm column on codelist terms.
- **api:** Started storing the frozen Schedule of Activities in a new way, with a data migration for existing snapshots.
- **api:** Recorded the user in database transaction metadata.
- **api:** Resolved age rule term names at the study controlled terminology package date.
- **db:** Added the logical data model documentation, including the migrated-study indicator and auxiliary devices.
- **documentation_portal:** Added NeoDash user guides, a Study Properties guide, a Study Population guide, a Study Structure guide with a Quick Guide for study design, an Activity Instance Export guide, user guides for epoch lag time, auxiliary devices and age rules, and per-procedure Quick Guides for Activity Concepts. Updated the system component overview.
- **frontend:** Showed the epoch lag time UI for migrated studies, and for every study when the lag time feature flag is on.
- **frontend:** Changed the application logo.
- **frontend:** Showed the Activity Item Class label on the Activity Item Class screens and Non-Standard Variables.
- **frontend:** Reworked the unit form to show the dimension's master unit and moved Name before Dimension.
- **frontend:** Added a warning when a term submission value is already used by another term.
- **frontend:** Showed term definitions for the Age at Baseline Rule and Age Group Rule.
- **frontend:** Made transition rules editable inline.
- **frontend:** Switched new table columns on by default when there is no cached selection.
- **frontend:** Added a loading state and pagination to the CRF Tree, with a warning when a new version is created.
- **frontend:** Opened sidebar menu items in a new tab on Cmd/Ctrl+click.
- **frontend:** Added an extension point to the ODM Viewer export dropdown.
- **import_sponsor_data:** Updated the activity item class CSV, including SI and US conventional units.
- **import_sponsor_data:** Switched the Auxiliary Devices feature flag off by default. The tab is hidden until it is enabled, and running the import in update mode switches it off in existing environments.
- **import_sponsor_data:** Replaced the auxiliary device seed data with generic examples.
- **import_sponsor_data:** Added support for importing ordinal codelists, shown in Codelists.
- **api:** Updated the protocol docx template styling.
- **db_schema_migration:** Allowed migration scripts to sign in with SSO or a bearer token.

## Bug fixes

- **api:** Fixed branch arm names being unique across the study. They are now unique per Study Arm.
- **api:** Fixed filtering of activity groups and sub groups.
- **api:** Fixed age rule term names so they are resolved at the study controlled terminology package date.
- **api:** Added validation of the development stage code.
- **api:** Fixed item version retrieval so a specific version can be requested.
- **api:** Fixed the visit preview when editing a visit.
- **api:** Fixed topic codes not being shown in the consumer API when a study has no schedule.
- **api:** Fixed the Activity Item Class header clause after the `label` rename.
- **api:** Improved study load performance.
- **api:** Sped up the Activity Item Class overview and showed a loading state.
- **api:** Removed an unused optimized unit definition query.
- **db_schema_migration:** Made migration 024 stop with an error when a required code list is missing.
- **frontend:** Fixed the template selection.
- **frontend:** Allowed logout for users who have no read roles.
- **frontend:** Fixed scrolling in filter autocomplete lists.
- **frontend:** Fixed several issues on the Activities screens.
- **frontend:** Fixed the SoA milestone being missing in edit mode.
- **import_sponsor_data:** Made activity item classes case-insensitive.
- **import_sponsor_data:** Fixed a mismatch between Activity Items and Activity Item Classes.

## Running the application

The gateway routes, ports and `GATEWAY_PORT` / `BIND_ADDRESS` settings are as described for Release 2.11. The Consumer API container and its `/consumer-api/` gateway route are still present.

What did change:

- **Standards Import settings.** The `api` service now sets `NEO4J_STANDARDS_IMPORT_ENABLED`, `NEO4J_MAX_PACKAGE_FILE_BYTES`, `NEO4J_STAGING_BATCH_SIZE`, `NEO4J_JOB_STALE_AFTER_SECONDS`, `NEO4J_STANDARDS_IMPORT_CDISC_API_BASE_URL`, `NEO4J_STANDARDS_IMPORT_STAGING_DSN` and the `NEO4J_NEO4J_MDR_ROLE_USER` / `NEO4J_NEO4J_STAGING_ROLE_USER` settings with their passwords. If you keep your own compose file, add them.
- **Database password.** The role passwords are taken from `NEO4J_MDR_AUTH_PASSWORD`. Compose stops early with a message when that variable is not set.
- **Upload size.** The gateway's `/api/` location now accepts request bodies of up to 64 MB, so large package files can be uploaded.
- **Production API image.** The production image now removes test directories when it is built.
- **Extensions API.** The README lists the `extensions` app on port 8009 and no longer lists the Consumer API (port 8008) as a component. External read access is documented through the `consumer_sample` extension.
- **Feature flags.** Auxiliary Devices is off by default, and the epoch lag time flag is on by default. Review both in Administration › Feature Flags.
- **Database migration.** Migration 024 was corrected for CRF item value data types and now stops with an error when a required code list is missing.

## Internal / Infrastructure

- **.claude:** Tightened the shared developer assistant skills to best practices and renamed `CLAUDE.md` to `AGENTS.md` so the instructions work with other coding assistants.
- **.github:** Enabled the authentication tests in the CI pipeline.
- **.github:** Added merge queue support to the required PR checks and secret scan workflows.
- **.github:** Split the schemathesis tests into six parallel shards and sped up CI.
- **api:** Added ruff lint rules and tightened mypy, with more ruff rules enabled.
- **api:** Added port configuration for the development commands and scripts.
- **db_schema_migration:** Added a test that checks the feature flag structure after migrating a real database.
- **db_schema_migration:** Updated how migration 024 handles ODM item value data types.
- **frontend:** Refactored the study visits edit state and the table edit updates.
- **frontend:** Excluded Vuetify from Vite dependency pre-bundling.
- **system_tests:** Added or maintained end-to-end tests for Study Visits, Footnotes, Study Age Rules, Design Matrix transition rules, Study Auxiliary Devices, non-standard variables, activity instance interventions, epoch lag time and Process scenarios, and stabilised and fixed failing tests across the suite.
- **system_tests:** Drafted sample functional specifications in Gherkin and updated the Gherkin files to support them.
- **system_tests:** Updated test dependencies and enabled tests that had been tagged as manual or pending.
- **api:** Extended tests so the sponsor standard is optional.
- **api, frontend, load_tests, system_tests, db_schema_migration:** Updated dependencies to clear reported audit findings, including `authlib`, `joserfc`, `pyasn1`, `filelock`, `brotli` and `setuptools`, and sorted the SBOM output so it is reproducible.

## Other

- **api:** Updated dependencies and fixed vulnerabilities reported by dependency audits.
- **documentation_portal:** The documentation no longer describes the Consumer API as a public component. External read access is documented through the `consumer_sample` extension

## V 2.11

## Highlights

- **Study compound dosing is more flexible.** Dose values and dose frequencies can now be entered as free text or chosen from the library, a dose can optionally link to a dose collection activity instance, the form offers only Interventions-class activity instances, and the dose collection dropdown is sorted.
- **Data Supplier rules can now be managed.** Rules are available under _Library › Admin Definitions › Data Suppliers_ and on each study's Data Suppliers page, and the consumer API exposes a `blinded` flag on study data suppliers.
- **Breaking change: the Study CRF views and `GET /studies/{study_uid}/odm-forms` have been removed.** The Blank CRF, CDASH Annotated CRF, SDTM Annotated CRF, CRF Specifications, ODM Specification and ODM viewer screens are gone; any client calling that endpoint needs updating.
- **Unit definitions changed, and one migration needs re-running.** The SI unit and legacy code properties are removed, units that cannot be converted can no longer hold a conversion factor, and the unit table and form were updated. If you ran migration 024 for Release 2.10, run it again — see **Running the application**.
- **Tables and filters now keep their state.** Applied filters and pagination persist when switching tabs, filters refresh after data changes, Transition Rule visibility is remembered, and pagination is fixed in the Design Matrix and the Instances table.
- **The Schedule of Activities is faster and handles footnotes per layout.** Assigning visits to activities is around twice as fast and no longer hits the maximum payload size on large assignments, and study footnotes can be tied to a specific layout.
- **The user guides were refreshed.** The Reports and Dashboards guide now has one page per report, including CRF Impact Analysis, the Study Data Specifications guide was updated, the documentation portal's right-hand menu gained a third heading level, and a new document lists the code lists the application needs to function.
- **Python components are now built and run with uv and poe, and linted with ruff.** Container commands changed to `uv run poe export` and `uv run poe import_all`, and the API image now runs as a non-root user that owns `/app`. See **Running the application**.
- **Trial Summary Parameters were refined.** Controlled-terminology term names and code list terms now carry a short code, and code list terms carry a submission value test name.

## New features

- **api:** Added Data Supplier rules, which can be listed, created, versioned and activated — `GET /data-suppliers/rules`. In the application they are under _Library › Admin Definitions › Data Suppliers_, with a matching Data Suppliers page for each study under _Manage Study_.
- **api:** Added dose frequencies on Study Compound Dosing, entered as free text or chosen from the library, with the full create and edit flow in the application.
- **api:** Added free-text dose values on Study Compound Dosing, alongside values from the library.
- **api:** Added an optional link from Study Compound Dosing to a dose collection activity instance.

## Improvements

- **api:** Updated the Unit table and form — _Library › Concepts › Units_.
- **api:** Added an "SDTM domain" column to the Activity Instance table, with filter, search and sort — _Library › Concepts › Activities_.
- **api:** Refined Trial Summary Parameters following review: controlled-terminology term names and code list terms now carry a short code, and code list terms carry a submission value test name.
- **api:** Added a layout setting to Study Schedule of Activities footnotes, so a footnote can be tied to a specific layout, and fixed four related defects, including footnotes that could not be deleted once their template had been retired.
- **api:** Refined Trial Summary Parameters following review.
- **api:** Removed the SI unit and legacy code properties from unit definitions, and added safeguards so a unit that cannot be converted cannot carry a conversion factor. The "CT Unit terms" column in the unit table is now "CDISC CT Submission Values". Existing data is cleaned up by a database migration — see **Running the application**. Clients reading either removed property need updating.
- **api:** Removed the obsolete `GET /studies/{study_uid}/odm-forms` endpoint and the Study CRF views in the application — Blank CRF, CDASH Annotated CRF, SDTM Annotated CRF, CRF Specifications, ODM Specification and the ODM viewer. Clients calling that path need updating.
- **api:** Added a `blinded` field for study data suppliers in the consumer API.
- **api:** Reduced the size of the request used when assigning activities to visits in the Schedule of Activities, making assignment around twice as fast and avoiding the maximum payload size being reached when many activities are assigned to many visits in one request.
- **db:** Added a logical data model diagram for derived activity instances.
- **db:** Updated the physical data model diagram with two new fields on Study Compound Dosing, added six Interventions-class activity instances to the test data, and rounded the result of the compound dosing composition calculation.
- **db:** Updated the data model diagram for Study Visits.
- **db_schema_migration:** Added a data migration that makes the data type of CRF (ODM) items a controlled-terminology relationship. If you ran migration 024 for Release 2.10, run it again — see **Running the application**.
- **documentation_portal:** Restructured the Reports and Dashboards user guide into one page per report, each with annotated screenshots, and fixed the CRF Impact Analysis report so removed library items no longer appear in its results.
- **documentation_portal:** Added a third heading level to the documentation portal's right-hand menu.
- **documentation_portal:** Updated the Study Data Specifications section of the user guide.
- **frontend:** Sorted the values in the dose collection dropdown.
- **frontend:** Improved tables so applied filters and pagination are kept when switching between tabs within a menu option.
- **frontend:** Restricted the activity instances offered on the Study Compound Dosing form to those of the Interventions class.
- **frontend:** Set the table header labels to white in the high-contrast theme, improving accessibility.
- **frontend:** Improved Transition Rule display so its visibility is remembered between sessions.
- **import_sponsor_data:** Added a document listing the controlled-terminology code lists the application needs in order to function, what each is used for, and how a missing one shows up.
- **import_sponsor_data:** Added the `activity_instance_wizard_stepper_interventions` feature flag for interventions in the activity instance wizard, off by default, and changed the default library for non-standard variables in the import settings from CDISC to Sponsor.

## Bug fixes

- **api:** Fixed wildcard search on `GET /ct/terms`.
- **api:** Fixed filters not refreshing after data changes.
- **api:** Fixed the non-standard variable filter dropdown showing values mixed in with activity item classes.
- **api:** Fixed the order of study activities changing when only the activity is replaced.
- **api:** Fixed several issues in the non-standard variables table: added the missing XML data type column, renamed the semantic data type column, and fixed search and status filters.
- **api:** Fixed a released study version no longer listing its study activity instances once the live instances had been deleted.
- **api:** Fixed adding more than one washout epoch to a study.
- **frontend:** Fixed the lag time unit missing from the study epoch audit trail.
- **frontend:** Fixed nested filters in the Units table — _Library › Concepts › Units_.
- **frontend:** Fixed pagination in the Instances table.
- **frontend:** Fixed editing of study footnotes.
- **frontend:** Fixed new Sponsor terms so they are created in the Sponsor library.
- **frontend:** Fixed approval of a large CRF collection failing with HTTP 414 by batching the requests.
- **frontend:** Fixed an error when editing an activity instance, caused by incorrect initial values in the edit form.
- **frontend:** Fixed pagination in the Design Matrix, which is now disabled while editing.

## Renamed and moved

The developer assistant configuration that used to live separately in two components now sits once at the repository root. Paths referenced in scripts or documentation need updating:

| Old location | Now |
|---|---|
| `api/.claude/` | `.claude/` |
| `frontend/.claude/` | `.claude/` |

Every user-invokable skill is now prefixed `osb-`. Nothing else was renamed inside the repository this release.

## Running the application

The root `compose.yaml` and the `gateway` are unchanged, so the addresses, ports and `GATEWAY_PORT` / `BIND_ADDRESS` settings are as described for Release 2.10.

What did change:

- **Container commands.** The `export` and `import_sponsor_data` compose files now run `uv run poe export` and `uv run poe import_all` instead of `pipenv run export` and `pipenv run import_all`. The Dockerfiles for `api`, `db`, `export`, `import_sponsor_data` and `import_standards` now build with uv.
- **API image user.** The API image now runs as a non-root user that owns `/app`, because the virtual environment is created inside that folder. Anything that mounts or writes to `/app` should expect this.
- **Import settings.** `MDR_MIGRATION_NONSTANDARD_VARIABLES_LIBRARY` in `import_sponsor_data/.env.import` and `.env.e2e` now defaults to Sponsor instead of CDISC. If you keep your own copy of either file, update it.
- **Database migration.** If you ran migration 024 for Release 2.10, run it again. It now also converts the data type of CRF (ODM) items to a controlled-terminology relationship, and removes the SI unit and legacy code properties from units while resetting the conversion factor of units that cannot be converted. Both steps are safe to repeat.

## Internal / Infrastructure

- **.claude:** Consolidated the developer assistant skills and agents into a single configuration at the repository root, and prefixed every user-invokable skill with `osb-`.
- **_tools:** Replaced remaining references to the previous Python packaging tool in the build tooling and the documentation portal.
- **api:** Migrated Python linting from pylint to ruff.
- **api:** Moved the Python components from Pipenv to uv and poe: the Dockerfiles and READMEs for api, db, export, import_sponsor_data and import_standards were updated, and the container commands are now `uv run poe export` and `uv run poe import_all`. See **Running the application**.
- **api:** Added automated API contract tests to the API build validation.
- **docs:** Added an architecture decision record template under `docs/adr/`.
- **docs:** Added `docs/adr/` with decision records for the move from Pipenv to uv and poe and from pylint to ruff.
- **import_standards:** Updated the controlled-terminology verification queries in the README.
- **system_tests:** Added missing user requirement IDs to the dashboard end-to-end test scenarios.
- **system_tests:** Added missing user requirement IDs to the web application end-to-end test scenarios.
- **system_tests:** Fixed end-to-end tests for transition rules and units.
- **system_tests:** Fixed and refactored end-to-end tests for Trial Summary Parameters.
- **system_tests:** Automated previously manual end-to-end tests for managing a study.
- **verifications:** Upgraded the Jupyter notebook and JupyterLab packages.
- **verifications:** Upgraded the Jupyter server package.

## Other

- **db:** Updated three third-party libraries across the db, frontend, import_standards, import_sponsor_data and load_tests components to clear reported security advisories

## V 2.10

New Features and Enhancements
============

### Highlights

- **Trial Summary Parameters and other study attributes can now be maintained in the application** — a new library code list at *Library › Trial Summary Parameters*, a study-level attributes page, a migration bringing existing studies onto the new structure, importer support, and inclusion in the SDTM Study Design Datasets specification. The parameter slots are also readable directly through `GET /meta-study-fields`.
- **Study definitions are now available in USDM v4.** The remaining v4 field mappings are complete, study epoch labels carry through to the mapped definition, and a new in-application JSON viewer at *Studies › USDM* presents the definition as a collapsible tree with a sticky path bar.
- **Study creation and Schedule of Activities submission can be driven through the consumer API**, alongside a new study-metadata listing that returns the full study design structure — epochs, visits, design cells and arms.
- **Comments can be added to study activities** at *Studies › Study Activities*, with an indicator marking commented activities and a filter to show only those that carry comments.
- **Managing how activities link to activity instances has been reworked:** a new form handles group and subgroup linking, editing has moved onto *Library › Activities*, and the activity-instance wizard now covers findings creation and interventions.
- **Non-standard variables are now typed against a curated semantic data-type code list.** A new sponsor subset code list restricts which XML data types apply to them, and a consumer API endpoint exposes each variable's ODM data type alongside its semantic data type, so downstream tools can produce Define.xml without re-deriving it.
- **SDTM annotations can be shown automatically in CRFs.** Dataset variables are now retrievable for CRF activity instances, backed by a new report linking activity instance classes, SDTM dataset variables, activity item classes and code lists.
- **The documentation portal gained a reports and dashboards section** — eight new report and dashboard guides with an index page, a new page on navigating the portal, refreshed data-specification and protocol-milestone guides, and 94 new or updated screenshots.
- **The full stack now runs locally behind a single address.** A new `gateway` reverse-proxy container fronts every service, so `docker compose up` gives you the application, both extension APIs, the documentation portal, the dashboards and the database browser on one port instead of one address per service. See **Running the application** below.
- **The open-source components are now published as one repository.** See **Renamed and moved** below.
- **Readme** files got updated, please refere to the single component readme files

### Renamed, moved and restructured

There has been a huge refactoring for the structure of the components including renamings. The following changes are available:

| Old name | Now |
| --- | --- |
| `clinical-mdr-api` | `api/` |
| `studybuilder` | `frontend/` |
| `neo4j-mdr-db` | `db/` |
| `db-schema-migration` | `db_schema_migration/` |
| `mdr-standards-import` | `import_standards/` |
| `studybuilder-import` | `import_sponsor_data/` |
| `studybuilder-export` | `export/` |
| `documentation-portal` | `documentation_portal/` |
| `osb-neodash` | `neodash/` |
| `system-tests` | `system_tests/` |
| `verifications` | `verifications/` |
| `studybuilder-load-test` | `load_tests/` |
| `build-tools` | `_tools/` |

The application is now running through a gateway using a different default port. The default Services are now available on the following addresses:

| Address | Serves |
| --- | --- |
| `http://localhost:8080/` | Application frontend |
| `http://localhost:8080/api/` | API |
| `http://localhost:8080/consumer-api/` | Consumer API |
| `http://localhost:8080/extensions-api/` | Extensions API |
| `http://localhost:8080/doc/` | Documentation portal |
| `http://localhost:8080/neodash/` | Dashboards |
| `http://localhost:8080/browser/` | Database browser |

### New features

- **api:** Added Trial Summary Parameters and Other Study Attributes, with a new library code list, a study-level attributes page, and inclusion in the SDTM Study Design Datasets specification — `GET /meta-study-fields`.
- **api:** Added lag time values and units on study epochs, available behind a feature flag and included in the study epochs tabular export.
- **api:** Added consumer API endpoints for creating a study, submitting a Schedule of Activities, and listing projects — `GET /v1/library/projects`.
- **api:** Added the ability to run long-running operations as background jobs, with their status visible in the application — `GET /jobs`, `GET /jobs/{job_uid}` and `POST /studies/{study_uid}/clone/async`.
- **api:** Added an export of the study design matrix to a spreadsheet.
- **api:** Added retrieval of dataset variables for CRF activity instances, so SDTM annotations can be shown automatically in CRFs.
- **api:** Added a consumer API study-metadata listing covering the full study design structure, including epochs, visits and design cells.
- **api:** Added an API endpoint backing the new form for managing activity-to-instance groupings.
- **db:** Added a report linking activity instance classes, SDTM dataset variables, activity item classes and code lists.
- **frontend:** Added selectable application themes, including high- and low-contrast options, saved as a user preference — chosen under *Preferences* in the account menu.
- **frontend:** Added support for interventions in the activity instance wizard.
- **frontend:** Added a JSON viewer for USDM study definitions at *Studies › USDM*, with a collapsible tree and a sticky path bar.
- **frontend:** Added a form for managing how activities link to activity instances, moving group and subgroup editing onto *Library › Activities*.
- **frontend:** Refined the activity commenting experience following review feedback.
- **frontend:** Added commenting on study activities at *Studies › Study Activities*, with an indicator on commented activities and a filter to show only those that have comments.
- **repository root:** Added a Docker Compose configuration that runs the full application stack locally behind a new `gateway` reverse proxy, reachable at `http://localhost:8080`.

### Improvements

- **api:** Improved controlled terminology listing filters to cover plain columns as well as nested objects, and added caching for code list lookups.
- **api:** Added NCI concept identifier and name fields to activity instance classes.
- **api:** Removed the obsolete sponsor compound flag from compounds.
- **api:** Added consumer API support for non-standard variables, including data type alignment checks.
- **api:** Improved uniqueness checks so non-standard variable names are validated independently of activity item classes.
- **api:** Added study epoch lag time to the consumer API.
- **api:** Refined the list of available lag time units for study epochs.
- **api:** Added support for external questions in CDISC ODM and corrected inconsistent vendor extension attribute naming.
- **api:** Improved the controlled terminology values returned by the consumer API.
- **api:** Improved handling of multiple sponsor models so schemas are resolved dynamically.
- **api:** Added an option to automatically approve items created by the product catalogue import.
- **api:** Updated the product catalogue import to the latest external interface version and added support for importing unique ingredient identifiers.
- **api:** Added audit trail history for feature flags, and feature flags are now addressed by their unique identifier — `/feature-flags/{uid}` replaces `/feature-flags/{serial_number}`, so clients calling the old path need updating.
- **api:** Expanded USDM coverage with intervention administrations and procedures, schedule timing details, activity and epoch sequencing, and additional study fields.
- **api:** Replaced deprecated database query syntax, improving query performance.
- **api:** Improved reliability of study epoch operations by making them transactional.
- **api:** Changed CRF item data types to reference controlled-terminology terms instead of plain strings.
- **api:** Added a fields parameter to the CRF endpoints so clients can request only the data they need.
- **api:** Added support for specialisation relationships between controlled-terminology terms.
- **api:** Improved how user details are resolved for comments so displayed names stay current.
- **db:** Extended the data model with parent-type relationships between code-list terms.
- **db:** Extended the data model to support non-standard variables.
- **db_schema_migration:** Relaxed the ordinal term validation rule.
- **db_schema_migration:** Removed the previous External Data File Specifications dashboard ahead of its replacement.
- **db_schema_migration:** Added a data migration for the reorganised data-type code list.
- **documentation_portal:** Updated the Study Data Specifications section of the user guide.
- **documentation_portal:** Updated and finalised the Reports and Dashboards section of the user guide.
- **documentation_portal:** Updated the user guide for protocol Schedule of Activities milestones.
- **frontend:** Refined the *Library › Trial Summary Parameters* screens following review.
- **frontend:** Renamed the Compounds menu item to *Library › Interventions*, matching the current library structure.
- **frontend:** Improved the Activities by Grouping tab under *Library › Activities* to list only final activities.
- **frontend:** Added cohorts to *Studies › Study Structure* for studies with a manual design class, allowed text values for cohort codes, and disabled browser autofill across forms.
- **frontend:** Added validation to reject non-integer lag time values on study epochs.
- **frontend:** Improved the CRF editing screens following design review.
- **frontend:** Improved the Schedule of Activities so the expanded or condensed view is retained when switching tabs.
- **frontend:** Improved the USDM JSON viewer by rendering empty arrays and objects inline.
- **frontend:** Improved performance when selecting a study to copy properties or population from.
- **frontend:** Improved search results by highlighting the matching terms.
- **frontend:** Improved the drag-and-drop guard in the CRF tree to prevent invalid moves.
- **frontend:** Redesigned the CRF tree in *Library › CRF Builder* and reworked its reordering behaviour.
- **frontend:** Made the casing of CRF data-type names consistent.
- **frontend:** Improved page load times by requesting only the fields each view needs.
- **frontend:** Improved data tables across the application, including remembering each user's column layout between sessions.
- **frontend:** Improved data-type term matching so names are accepted with or without spaces.
- **frontend:** Added the ability to specify a specialisation when adding parent or child code-list terms.
- **frontend:** Improved the activity list so filter values reload to match the selected active or archived library.
- **frontend:** Further refined filter behaviour when switching between active and archived activities.
- **frontend:** Improved the activity list so filters reset when the archived-items switch is toggled.
- **import_sponsor_data:** Added a sponsor-defined subset code list for non-standard variable XML data types.
- **import_sponsor_data:** Improved non-standard variable imports to use the semantic data type code list.
- **import_sponsor_data:** Added 'Pre-filled syringe' to the compound dispensed-in code list.
- **import_sponsor_data:** Improved the code-list import so existing submission-value term names are updated, and made lookups faster.
- **import_sponsor_data:** Added a feature flag controlling the non-standard-variable capability.
- **import_sponsor_data:** Added nmol/mL to the strength unit code-list subset.
- **import_sponsor_data:** Added activity instances to the CRF import data files.
- **import_sponsor_data:** Added support for patching code-list names and attributes during import.
- **import_sponsor_data:** Restructured sponsor code-list definitions to introduce the new data-type subsets.
- **import_standards:** Reduced the memory required to import external data standards.

Fixes and Infrastructure
============

## Bug fixes

- **api:** Fixed failures when filtering controlled terminology terms.
- **api:** Fixed an error when opening filters on controlled terminology catalogues.
- **api:** Fixed several issues in the CRF module.
- **api:** Fixed line breaks in visit short names in the Protocol Schedule of Activities when the name contains a hyphen.
- **api:** Fixed null flavour values not being returned by the consumer API.
- **api:** Fixed the top row of the Protocol Schedule of Activities not always being representative.
- **api:** Fixed the CDISC-defined column not appearing for non-standard variables in the table and overview.
- **api:** Fixed study epoch labels in USDM output so the short name is passed through instead of repeating the name.
- **api:** Fixed study epoch creation so an epoch given an explicit order is inserted at the correct position.
- **api:** Fixed a set of API errors and schema mismatches surfaced by contract testing.
- **api:** Fixed sub-visits appearing out of chronological order in the detailed Schedule of Activities for studies with sub-parts.
- **api:** Fixed study locking and unlocking failing after a study sub-part acronym had been changed.
- **api:** Fixed reordering of CRF items so the chosen order is preserved and is not altered by vendor extensions.
- **api:** Fixed versioning of activity instance groupings to prevent data-integrity problems.
- **api:** Fixed a concurrency failure when deleting study activity schedules together with their activities.
- **api:** Fixed inconsistent timestamps when releasing and locking study versions.
- **api:** Fixed a validation error when retrieving study visits that prevented the Schedule of Activities from loading for some studies.
- **api:** Fixed an error in the header-values endpoint when filtering on fields other than the field name.
- **api:** Fixed footnotes being filtered out of the detailed Schedule of Activities view.
- **db:** Fixed the Visits Label tab in the external data file specification report.
- **db_schema_migration:** Fixed sponsor model import leaving dataset variables without a parent.
- **db_schema_migration:** Added a migration that creates the archived library in existing environments.
- **frontend:** Fixed study arm data not appearing in several screens.
- **frontend:** Fixed navigation back to the parent study from *Studies › Study List*.
- **frontend:** Fixed the delete confirmation showing an internal identifier instead of the activity instance name.
- **frontend:** Fixed numeric input validation.
- **frontend:** Fixed an error when saving a non-standard variable with all required information provided.
- **frontend:** Fixed the sub-part inheritance notice and the copy-from-study selection lists.
- **frontend:** Fixed a race condition between study epochs and the study design cell matrix.
- **frontend:** Fixed the study activity instances list not refreshing when the Reviewed checkbox is changed.
- **frontend:** Fixed empty columns in the activity groupings history dialog.
- **frontend:** Fixed an error when selecting a study directly from a row in *Studies › Study List*.
- **frontend:** Fixed footnote letters not being shown in the detailed Schedule of Activities when activity, group or subgroup names are long.
- **frontend:** Corrected which users are permitted to edit *Library › Template Study*.
- **frontend:** Fixed duplicate item-group names appearing in the CRF tree.
- **import_sponsor_data:** Fixed importer type handling after stricter API field validation.
- **import_sponsor_data:** Fixed an error when viewing archived items by ensuring the archived library is created during import.
- **import_standards:** Fixed a query syntax error in the standards import.



## Internal / Infrastructure

- **.github:** Excluded version control internals from the secret scan.
- **.github:** Extended the secret scan to cover the files changed in a pull request.
- **.github:** Added a daily automated secret scan of the main branch.
- **.github:** Added a traceability section to the pull request template.
- **.github:** Added an automated secret scan as a required pull request check.
- **.github:** Improved change detection so continuous integration runs only the affected component checks.
- **.github:** Consolidated the continuous integration setup for the verifications component.
- **.github:** Consolidated the continuous integration setup for five components.
- **.github:** Added an aggregator job so pull requests have a single required status check.
- **.github:** Wired continuous integration for the repository components.
- **api:** Reorganised the repository's developer assistant configuration.
- **api:** Removed obsolete build pipeline definitions and helper scripts.
- **api:** Consolidated the continuous integration setup for the API.
- **api:** Fixed failing tests around study versioning.
- **api:** Improved the internal review and summarisation tooling.
- **api:** Fixed API contract-test failures after a testing-framework upgrade.
- **api:** Relocated code-list ordinal and type properties onto sponsor name records.
- **api:** Added an internal tooling skill for summarising code changes.
- **db:** Added an automated container image build for the database component.
- **db:** Updated the graph structure so CRF items reference controlled-terminology terms for data types.
- **db:** Moved creation of the archived library out of the base database setup.
- **db:** Updated the data-model diagrams and reports for the relocated code-list properties.
- **db_schema_migration:** Added a schema migration for sponsor model schemas.
- **db_schema_migration:** Removed leftover artefacts from an earlier schema migration.
- **db_schema_migration:** Updated outdated documentation links.
- **db_schema_migration:** Consolidated the continuous integration setup for the schema migration component.
- **db_schema_migration:** Cleaned up unused files in the schema migration component.
- **db_schema_migration:** Made the data-type code-list migration tolerant of environments where that code list is absent.
- **db_schema_migration:** Updated pinned dependencies to clear reported vulnerabilities.
- **db_schema_migration:** Added a data migration for the relocated code-list ordinal and type properties.
- **documentation_portal:** Wired dependency vulnerability scanning into the build so it stops on high-severity findings.
- **frontend:** Updated the application to serve its web font locally instead of from an external content delivery network.
- **frontend:** Fixed the container build so the correct web server configuration template is selected.
- **frontend:** Updated the demo build to use the API specification from the repository instead of a vendored copy.
- **frontend:** Updated frontend dependencies to clear reported vulnerabilities.
- **frontend:** Reworked CRF components to use controlled-terminology submission values for data types.
- **frontend:** Wired dependency vulnerability scanning into the build so it stops on high-severity findings.
- **frontend:** Updated the code-list screens for the relocated ordinal and type properties.
- **import_sponsor_data:** Fixed a conflicting import path in the sponsor data import.
- **import_sponsor_data:** Renamed the sponsor data import component for consistency.
- **import_sponsor_data:** Aligned the importer with the updated CRF item endpoint.
- **import_sponsor_data:** Upgraded an HTTP client dependency.
- **import_sponsor_data:** Updated test data files to cover the new data-type code lists.
- **import_standards:** Moved code-list type and ordinal properties onto the sponsor name records during standards import.
- **load_tests:** Removed an obsolete submodule reference from the load test setup.
- **repository root:** Updated the logical data model diagram for study epoch lag time.
- **repository root:** Tidied up the component README files.
- **repository root:** Added repository orientation documentation.
- **repository root:** Standardised naming of all root folders to use underscores.
- **repository root:** Standardised naming of two root folders.
- **repository root:** Added a security policy to the repository root.
- **repository root:** Reorganised the repository root folder structure.
- **system_tests:** Fixed end-to-end tests ahead of the release.
- **system_tests:** Added end-to-end tests for Other Study Attributes and Trial Summary Parameters.
- **system_tests:** Updated end-to-end test dependencies flagged by automated dependency scanning.
- **system_tests:** Migrated end-to-end tests off a deprecated test runner interface.
- **system_tests:** Fixed end-to-end tests ahead of the release.
- **system_tests:** Added end-to-end tests for study epoch lag time.
- **system_tests:** Added end-to-end tests for the background jobs interface.
- **system_tests:** Fixed end-to-end tests ahead of the release.
- **system_tests:** Fixed and refactored end-to-end tests for study data suppliers.
- **system_tests:** Fixed end-to-end tests failing after recent changes.
- **system_tests:** Automated previously manual tests for study activity instances.
- **system_tests:** Adjusted end-to-end tests for the revised study cloning behaviour.
- **system_tests:** Fixed and cleaned up end-to-end tests for the CRF tree.
- **system_tests:** Updated the end-to-end test runner to clear a reported advisory.
- **system_tests:** Fixed end-to-end tests and updated their dependencies.
- **system_tests:** Updated end-to-end test dependencies to clear reported vulnerabilities.
- **system_tests:** Refactored end-to-end test file naming and folder layout for readability.
- **system_tests:** Fixed and cleaned up end-to-end test steps for status management.
- **system_tests:** Improved the continuous integration setup for the end-to-end test suite.
- **system_tests:** Consolidated the continuous integration setup for the end-to-end test suite.
- **system_tests:** Extended the automated test suite to cover activity instances with categorical findings.
- **system_tests:** Switched the automated test suite to configure feature flags through the API.
- **system_tests:** Adjusted automated tests for recent failures.
- **system_tests:** Extended the automated test suite to cover compound dosing composition.
- **system_tests:** Refactored the study activities scenarios in the automated test suite.
- **system_tests:** Adjusted the sign-in step used by the automated test suite.
- **system_tests:** Extended the automated test suite to cover archiving of placeholder activities.
- **system_tests:** Adjusted automated tests for changes in sponsor data.
- **system_tests:** Applied test fixes across the automated suite ahead of the release.
- **system_tests:** Corrected naming and scenarios in the automated test suite.
- **system_tests:** Improved automated testing of the reporting dashboards.
- **system_tests:** Extended the automated test suite to cover editing instance attributes through the wizard.
- **verifications:** Cleaned up the verifications folder.
- **verifications:** Fixed failing data-integrity checks.


# OpenStudyBuilder (OSB) Commits changelog

## V 2.9

New Features and Enhancements
============

### Fixes and Enhancements

- Many fixes in the Standard data model endpoints (SDTM). Non-exhaustive list : unstable or wrong ordering of elements, missing domains, duplicates in the results,...
Libraries are now managed in a way that truly enables having multiple sponsor libraries
- The ICH M11 preview under Studies, View Specifications is updated to the final M11 19 November 2025 version, with some improved display options.

### New Feature

- Added a display page for Sponsor Models. API to retrieve information are now in a first working state
- When adding a new study, you can now choose “Create a study with default settings.” This option copies study visits, epochs, and activities from a template study. This option is available only if a template study has been defined previously in Library, Admin Definitions, Template Study. Please note, that the studies that can be used as templates and are listed in the Template Study list are locked.
- E2E tests for "archived" library implemented.

### Performance Improvements
- Faster batch creation of study activities when selecting 'Select from Library' path.
- Faster editing of a single study activity.
- Faster batch editing of study activities in SoA, e.g. moving a couple of study activities to different SoA Group and assigning a few schedules to each study activity.

### End-to-End Automated test enhancements
- Various code improvements to ensure easier maintenance and overall tests stability.
- Administration > Feature Flags: Adjusted tests to the changes in the Feature Flags page.
- Library > Concepts > Activities > Activity Instances: Implemented tests for Events Activity Instance Class.
- Library > Concepts > Activities > Activity Instances: Adjusted tests to the changes in the Overview Page.
- Library > Concepts > Activities > Activity: Implemented tests for checking Study Linkage on the Activity Placeholder Overview Page.
- Library > Data Collection Standards > CRF Builder > CRF Items: Improved and implemented tests for Activity Instance linkage.
- Library > Data Collection Standards > CRF Builder > CRF Tree: Improved and implemented tests for Activity Instance linkage.
- Studies > Define Study > Study Activities > Schedule of Activities > Protocol - Lab Table: Defined and Implemented tests.
- Studies > Define Study > Study Interventions: Refactorization of Study Compounds and Study Compounds Dosings tests to use API calls for data creation.

Solved Bugs
============

### Studies

 **> Define Studies > Activity Instances** 

- Fix StudyActivityInstance creation when ActivityPlaceholder is exchanged for multiple StudyActivities


## V 2.8

New Features and Enhancements
============

### Fixes and Enhancements

- The rule for generating subpart study IDs is changed so this will be the main study ID concatenated with the study subpart acronym. Rule for study subpart acronym is changed to be in upper case, no blanks or special characters and a max length of 10. On the Studies, Study List an additional column is added displaying the main study ID.
- Creating placeholder activities is now much more streamlined - Users no longer need to choose whether they want to submit their placeholders or not, as we'll only have one type of placeholder activities going forward. It is now also possible to re-use placeholders with identical naming across studies. All placeholders can still be used in the SoA and will be processed by Standards Developers like they are today.
- Aligned naming of unscheduled study visits with SDTM standard
- On Studies, Manage Study, Study menu on Protocol Versions tab the distinct protocol document main versions are listed. This now include a column for the original first study definition version related to each protocol document version as well as the latest version. The modified dates and by columns are removed, as they do not reflect the protocol document version, and they are available on the study status tab for the study definition versions.

### New Feature

- Split of the activity instance model, to keep separate versioning of the instance groupings (activity, group, and subgroup), and all other properties. This will allow standards developers to only update the part that needs changes, like when adding a new grouping, while leaving everything related to the data specification unchanged. The result will be less time spent on maintaining the library, and a cleaner library with fewer versions of each instance.
- New slider switch added to Library - Concepts - Activities page with label Archived library off by default.

### Consumer API
- GET `/v1/library/activity-instances` endpoint: added information about activity instance class and activity items to response.
- GET `/v1/library/ct/codelist-terms` endpoint: added optional filtering by `codelist_uid`; added `codelist_uid`, `order` and `ordinal` fields to response.

### End-to-End Automated test enhancements

- Various code improvements to ensure easier maintenance and overall tests stability.
- Administration > Data Completness Tags: Defined and Implemented tests for adding, updating and removing data completness tags from studies.
- Library > Concepts > Activities: Adjusted tests to the Split of the activity instance model.
- Library > Syntax Templates: Moved generic checks on table level (table structure, search, filtering, pagination) to separate feature files.
- Library > Data Collection Standards > CRF Builder > CRF Items: Defined tests for Activity Instance linkage.
- Library > Data Collection Standards > CRF Builder > CRF Tree: Defined tests for Activity Instance linkage.
- Studies > Define Study > Study Activities: Adjusted and implemented new tests for Activity Placeholders.
- Studies > Define Study > Study Structure > Study Visits: Defined and implemented tests for unscheduled visits.
- Studies > Manage Study > Study Subparts: Defined and implemented tests for adding, updating and removing study subparts.

Solved Bugs
============

### Reports

 **Activity Library Dashboard > ReadMe** 

- laboratory_data_specification issues

## V 2.7

New Features and Enhancements
============

### Fixes and Enhancements

- General UI alignments have been implemented across the application. No new functionality, only visual updates.
- This release introduces several improvements across the CRF Builder, CRF Viewer, and Library modules, focusing on data accuracy, usability, and standards alignment.
- On Studies, Manage Study, Study menu on Protocol Versions tab the distinct protocol document main versions are listed. This now include a column for the original first study definition version related to each protocol document version as well as the latest version. The modified dates and by columns are removed, as they do not reflect the protocol document version, and they are available on the study status tab for the study definition versions.
- Consumer API - Improved handling of null and list values in 'GET /studies/audit-trail' endpoint

### New Feature

- Under Administration tab, a new Data Completeness Tag page is added where system administrator can fill which data sections of a given Study are completed. Data Completeness Tags are visible in the main 'Study List' table as a new column.

### Performance Improvements 
- Faster loading of StudyVisit tables (main and audit-trail tables)
- Introduced a leaner StudyVisitLite data model with faster retrieval
- Faster building of SoA tables and faster reconstruction of protocol SoA from snapshots (in case of locked/released study versions)
- Fixed performance pitfall when SoA was requested in DOCX format
- Improved handling of null and list values in 'GET /studies/audit-trail' endpoint

### End-to-End Automated test enhancements

- Various code improvements to ensure easier maintenance and overall tests stability.
- Library > Concepts > Activities: Moved generic checks on table level (table structure, search, filtering, pagination) to separate feature files.
- Library > Data Collection Standards: Adjusted tests to the change in the odm endpoint used for creation and updates of CRFs.

Solved Bugs
============

### Library

 **Data Collection Standards > CRF Builder > CRF Tree** 

- Binding a new Item remove the vendor extension

### Reports

 **Activity Library Dashboard > ReadMe** 

- Fix laboratory_data_specification issues

### Studies

 **Define Study > Data Specifications** 

- Error message for instance relationship

 **Define Study > Registry Identifiers** 

- Metadata is always displayed in the latest version

 **Define Study > Study Activities** 

- Add End User SoA footnotes is not working
- Empty list of available studies to select activity from

 **Define Study > Study Activities > Schedule of Activities** 

- Shaking Detailed SoA view

 **Define Study > Study Criteria** 

- Not possible to add criteria from other study

 **Study List** 

- Duplicated visits on cloning study


## V 2.6

New Features and Enhancements
============

### Fixes and Enhancements

- It is now possible to define a reason for releasing, locking or unlocking a study definition on 'Studies > Manage Study > Study' menu. If Other reason is selected, a description can be provided. Additionally, it is possible to link the released or locked version of the study definition to a protocol document version. The distinct list of related major document versions can be viewed on the Protocol Versions tab.
- The layout for SoA file downloads have been improved on 'Studies > Define Study > Study Activities' menu, Schedule of Activities tab.
- The issue "Study ID" for "requested" activities not displaying on the overview page is fixed now.
- The CRF Viewer tab now support a new stylesheet named "HTML" on 'Library > Data Collection Standards > CRF Viewer and CRF Builder' menu. The stylesheets are now showing the connection between a CRF Item and an Activity Instance by displaying the Topic Code and the Adam Param Code.
- The Item detail stepper and the CRF Tree view tabs are updated to improve the Activity Instance link stepper with a form or a table display on the 'Library > Data Collection Standards > CRF Builder' menu.
- The user interface now supports editing of editable fields for activity instance attributes and related activity items on 'Library > Concepts > Activities' menu, 'Activity Instances' tab.
- The user interface now supports creation and editing of activity instance of the Categoric Finding class on 'Library > Concepts > Activities' menu, 'Activity Instances' tab.

### New Feature

- Added GET endpoints for retrieving CT Codelists, Terms and Unit Definitions

### End-to-End Automated test enhancements

- Various code improvements to ensure easier maintenance and overall tests stability.
- Library: Introduced new folder structure to improve readibility and split feature files into smaller test batches
- Library > Concepts > Activities > Activity Instances: Defined and implemented tests for Textual Findings
- Library > Data Collection Standards > CRF Viewer: Defined and implemented tests for generting file for Downloadable Falcon (word) and HTML format 
- Library > Data Collection Standards > CRF Builder > CRF Viwer: Defined and implemented tests for generting file for Downloadable Falcon (word) and HTML format 
- Studies: Switched the study activity update and study activity instance update to be done via API to improve tests performance
- Studies > Define Study > Data Specification > Study Activity Instances: Defined and implemented tests for checking Library Instance Status in the Edit Instance Relationship form
- Studies > Manage Study > Study > Study Status: Defined and implemented tests for locking/unlocking study

Solved Bugs
============

### Library

 **Data Collection Standards > CRF Builder > CRF Tree** 

- Expansion of collection error message

### Reports

 **Activity Library Dashboard > ReadMe** 

- Fix laboratory_data_specification issues found in VAL

### Studies

 **Define Study > Study Activities** 

- Review activity updates - subgroup shown as updated even if only group has been changes

 **Define Study > Study Activities > Detailed SoA** 

- Unable to reorder activities in 'patient reported outcome' sub-group

  **Define Study > Study Structure > Study Visits** 

- "Epoch Allocation Rule" column missing when entering edit mode


## V 2.5

New Features and Enhancements
============

### Fixes and Enhancements

- The menu Library > Concepts > Activities > Activity Instances, now support editing of core attributes and associated activity items.
- The menu Library > Concepts > Activities > Activity Instances, now support defining the Activity Instance Class Categoric Finding including relationship to Categoric Response terms.
- Tables action buttons now expand on hover.
- Online help pop-ups are now movable by drag and drop (like dialog windows).

### New Feature

- The new "CRF Library Versions" report in NeoDash compares two versions of CRF forms in the CRF library.
- The system now supports the ability to develop UI and API extensions that can be deployed as an integrated part of the OSB system. See more details in the following readme files within the GitHub repository:
  https://github.com/NovoNordisk-OpenSource/openstudybuilder-solution/tree/main/clinical-mdr-api/exte…
  https://github.com/NovoNordisk-OpenSource/openstudybuilder-solution/tree/main/studybuilder/src/exte…

### Performance Improvements
- Faster UI performance of Detailed SoA page.
- Faster saving of audit trail information when creating/editing/deleting study selections, e.g. Study Activities, Visits, Epochs, Arms etc.
- Faster page load when opening detail page of activity instance classes.
- Faster loading and filtering of Library tables: Codelists, Activities.

### End-to-End Automated test enhancements
- Various code improvements to ensure easier maintenance and overall tests stability.
- Library > Concepts > Activities > Activities: Defined and implemented tests for multiple instance allowed checkbox.
- Studies > Define Study > Study Structure > Study Arms: Defined and implemented tests for study arm label.
- Studies > Define Study > Study Activities > Study Activities: Updated tests to reflect change to placeholder handling actions.
- Studies > Define Study > Study Activities > SoA > Detailed view: Defined and implemented tests for data exports.
- Studies > Define Study > Study Activities > SoA > Protocol view: Defined and implemented tests for data exports.
- Studies > Define Study > Study Interventions > Study Compounds: Defined and implemented tests for Study Compunds.
- Studies > Define Study > Study Interventions > Study Compound Dosings: Defined and implemented tests for Study Compunds Dosings.
- Studies > Study List > Copy Study: Updated tests to use custom test study with fully defined structured created via API.
- Reports > Neodash: Defined and implemened tests for CRFs versioning.

Solved Bugs
============

### API

- Fix ODM Item to Term relationship

### About Page

- UI fetches cached (i.e. old) SBOMs by default

### Library

 **API** 

- CT Terms order not retained
- Fix Odm Vendor Extension versioning

 **Concepts > Activity Instances > Overview Page** 

- Broken layout when topic code is very long

 **Data Collection Standards -> CRF Builder** 

- When you provide a wrong value for an attribute of a vendor extension, then we you save the item is created but the error is displayed, creating duplicate

 **Data Collection Standards > CRF Builder > CRF Items** 

- Unable to assign term in Step 3

 **Data Collection Standards > CRF Builder > Items** 

- Broken pagination for Units table
- CRF Item History page is not displaying the Number of Row

### Studies

 **Define Study -> Study Structure -> Disease Milestones** 

- Error thrown when performing search

 **Define Study > Study Activities** 

- Cannot edit subgroup of activity placeholder
- Issue with searching activity by name

 **Define Study > Study Activities > Detailed SoA** 

- Unable to reorder activities in 'patient reported outcome' sub-group

 **Define Study > Study Structure > Study Visits** 

- Unique visit number is not always unique


## V 2.4

New Features and Enhancements
============

### Fixes and Enhancements

- Corrections and improvements to Library -> Concepts -> Compounds and Studies -> Define Study -> Study Interventions.
- Simplified model for Activity Group and Subgroup. The link between subgroup and group has been removed. Activities are now free to choose any combination of group and subgroup. This change was made to make it easier to maintain the Activity library.
- Define Study, Study Structure, Design Matrix now support definition of SDTM transition rule.
- Adding two new flag attributes on relationship from Activity Instance Class to Activity Item Class for indicating if this is to be a default linkage or an additional optional selection. 
- Improvements on field labels in activity instance wizard stepper.
- User guide added in documentation portal for neodash CRF Library Version report.
- Support for USDM version 4.0. Note only for a partial scope, additional scope coverage will be gradually added in subsequent releases.
- In 'Define Study/Study Structure/Study Visits page' the Epoch column now stay visible when 'edit mode' is selected and the column selections doesn't reset when page is changed. 
- Removes duplicated query parameter to /concepts/activities/activities endpoints that splits one Activity object if it contains more than 1 activity grouping into separate instances. The same can be obtained by using already existing group_by_groupings query parameter.
- Activity requests (placeholders) can now be exchanged for multiple activities.
- The wizard stepper for creating activity instances now includes enhanced form restriction messages, more user-friendly notifications, and improved stability across the different phases of the form.
- Implement openapi.json changes to use unique titles for classes to enable class generators using titles as keys.

### New Feature

- It is now possible to onboard interventional device studies.
- The users will be able to set up studies with overlapping Main and Extension parts now as well as split Main and Extension SoAs in protocol.
- Study complexity score number added to the Detailed SoA page.
- Consumer API improved to support extract of masked audit trail data for process data mining.
- Study Data Specification, Study Activity Instances now support linkage to study data suppliers including definition of origin type and origin source.
- 'EU PAS number' added to registry identifiers, which will allow to onboard relevant (in-house) NIS and DAS studies.
- Initial pilot implementation of linking CRF elements to the Activity Instances and Activity Items, as the biomedical concepts in OSB. This is to support creation of initial CRF library content with Activity Concepts linkage. The implementation will continue with usability improvements in coming releases.
- The Study Activity Instances table now includes an edit mode, enabling batch add/modify of Important flag, Baseline visits and Data Supplier details (Name, Origin Type and Source) directly in the table.
- Added feature flags to control visibility of Study Data Suppliers page and create button in the UI.
- Added feature flag configuration entries (disabled in production, enabled in E2E test environment).
- Improved navigation within the collapsed visit functionality: 
  - Guidance on why some visits cannot be collapsed
  - That collapsed visits groups cannot be edited 
  - Handling of footnotes in collapsed visit groups and 
  - Possibility to collapse non-consecutive visits in a list view (relevant for large SoAs)

### Performance Improvements
 
Faster editing of Study Design Matrix on 'Study Structure > Design Matrix' page

### End-to-End Automated test enhancements

- Various code improvements to ensure easier maintenance and overall tests stability.
- Library > Concepts > Activities > Activity Instances: Tests refactorization to support changes for NumericFindings Activity Instance Class.
- Library > Concepts > Activities > Activity Instances: Defined and Implemented test for checking requested activities visibility in the Wizard Stepper.
- Library > Concepts > Activities > Activity Instances: Defined and Implemented test for checking visibility of selected activity in the Wizard Stepper.
- Library > Concepts > Activities: Adjusted tests to removal of group-subgroup linkage.
- Studies > Define Study > Study Structure > Design Matrix: Defined and Implemented tests for checking transition rules.
- Studies > Define Study > Study Structure > Study Visits: Defined and Implemented tests for multiple visits on same day.
- Studies > Define Study > Study Properties > Study Type: Updated tests for Study Development Stage Classification
- Studies > Define Study > Study Activities: Defined and Implemented tests for exchaning study activity and activity placeholder.
- Studies > Define Study > Study Activities > Protocol SoA: Defined and Implemented tests for splitting the view.
- Studies > Define Study > Study Activities > Detailed SoA: Updated tests for collapsing visits.
- Studies > Define Study > Study Activities > Detailed SoA: Defined and Implemented tests for Complexity Score.
- Studies > Define Study > Study Activities > Detailed SoA: Defined and Implemented tests for verification of placeholders visibility.
- Studies > Define Study > Data Specifications > Study Activity Instances: Defined and Implemented tests for verification of placeholders visibility.
- Studies > Define Study > Data Specifications > Study Activity Instances: Defined and Implemented tests for edition mode.
- Studies > Define Study > Data Specifications > Study Activity Instances: Defined and Implemented tests for assignment of Data Suppliers.

Solved Bugs
============

### CDISC

 **Import** 

- Update CDISC import script to use author_id for user identification

### Library

 **Concepts -> Activities -> Activities** 

- Missing loading indication when switching between statuses
- Search field value cleared when switching between status filter

 **Concepts -> Activities -> Activity Instance Classes -> Overview Page** 

- Search refresh issue

 **Concepts -> Activities -> Activity Overview Page** 

- Duplicated items in Activity groupings table

 **Data Collection Standards -> CRF Builder -> Items** 

- Edit Item - Alias - Rows per page - All
- Removed term are still selectable at the Item level

 **Overview Pages -> Study Structures** 

- Filters values are not sorted
- Poor performance on filtering

### Studies

 **Define Study -> Data Specification**

 - Sorting Activity Instance Column Returns an Error

 **Define Study -> Study Activities -> Schedule of Activities** 

- Visit grouping in locked protocol SoA

 **Define Study -> Study Properties -> Study Attributes** 

- Error thrown when trying to edit attributes of study subpart

 **Define Study -> Study Structure -> Design Matrix** 

- Incorrect Pagination

 **Define Study > Study Structure > Study Epochs** 

- Study Epoch API is not robust against changes in CDISC codelists

 **Manage Study > Study Core Attributes** 

- Not possible to edit study to update study number or project

 **Study List -> Study List** 

- Blocked save button, when trying to add a study with already existing number


## V 2.3

New Features and Enhancements
============

### Fixes and Enhancements

- Minor improvements to activity instance wizard stepper.
- It is now possible to exchange activities in the Study Activities list page, beside on the Detailed Schedule of Activities page.
- In the Schedule of Activities, when a user opens the action menu of a row displaying an activity, that row will also be highlighted.
- In the Schedule of Activities, rows displaying activity placeholder requests will be highlighted in the same way they already are in the Study Activities list page (using orange and yellow colors).
- Activity Placeholders created under detailed SoA is now also visible under Data Specifications, Study activity instances. The library will refer to 'Requested' and while the request is under evaluation it is not possible to select a related activity instance.
- The 'Study Structure' menu has been updated and it is now possible to edit 'Epochs' in the 'Study Visits table' when the table is in 'edit mode'. Furthermore, the 'Study' menu under Manage Study' menu has been updated. The possibility to 'add exiting study as study subpart' has been removed from the front end and it is now possible to create a new study as a subpart.
- Minor updates to API and data model for study data suppliers.

### New Feature

- Define Study, Data Specifications, Study Activity Instances now support defining baseline flags by visits for activity instances in operational SoA.


### End-to-End Automated test enhancements

- Various code improvements to ensure easier maintenance and overall tests stability.
- Studies > Manage Study > Study Data Supplier: Added study data supplier automation test implementation.
- Studies > Define Study > Data Specifications > Study Activity Instances: Defined Gherkins and implemented tests for Baseline Flags.


Solved Bugs
============

### Library

 **Code Lists -> CT Catalogues -> Codelist** 

- Catalogue Name is cleared when trying to save before filling all mandatory data

 **Code Lists > CT Catalogues > Terms** 

- Download of SDTM domain abbreviation codelist does not contain the abbreviation


### Studies

 **Manage Study > Study Core Attributes** 

- The API is very slow when deleting study activities


## V 2.2

New Features and Enhancements
============

### Fixes and Enhancements

- When a user updates the name of the group or subgroup, and approves it, then the linkage of the approved group or subgroup does NOT lose the activities linked to the previous version.
- The red bells appear in the 'Detailed SoA' and the 'Operational SoA' only when the actions are needed for the users.
- Field Customization Persistence: Replaced a page reload mechanism for saving field customizations (NCI Name, Submission Name, ADAM Code, Topic Code). The customizations are now saved locally, ensuring they persist without losing user changes.
- ADAM Parameter Auto-Fill: Resolved bugs related to the automatic population of ADAM parameters, improving data accuracy and consistency during the wizard flow.
- A few minor UI and API updates are made.
- Define Study, Data Specifications, Study Activity Instances now support specification of baseline flags for visit scheduling of an study activity instance.
- Add important flag for study activity instances in operational SoA to indicate important data for risk based data monitoring.

### New Feature

- It is possible for users to track which instances are confirmed as correct/has been reviewed. The new statuses are: Review not needed (green), Review needed (yellow), Reviewed (green), Add instance (red), Remove instance (yellow) and Not applicable (grey).
- For each study in OpenStudyBuilder, the data supplier(s) must be defined to ensure traceability of the data origin (for example, which EDC system the study is using or which laboratory vendor is delivering clinical results to the sponsor). To capture data-supplier information at the study level, a new page (Study Data Supplier) has been added under Manage Study. On this page, users can link a supplier from the library (Admin Definitions, Data Supplier) to a specific data type, or if the supplier is not yet present, add a new supplier.
- It is possible to compare different versions of library CRFs.
- CRF release notes can be viewed and extracted from the neodash report: CRF Library Versions.
- By releasing the update to the consumer api, it is possible to get study SoA data including topic codes, baseline flag and important assessment flag, which is the first enabler of multiple to transition SDTM generation from using MMA data to OSB data

### Performance Improvements

- Faster loading of 'Study Structure > Overview' and 'Study Structure > Design Matrix' pages.

### End-to-End Automated test enhancements

- Various code improvements to ensure easier maintenance and overall tests stability.
- Library > Concepts > Activities > Activity Group & Subgroup: Implemented test for cascade edits.
- Studies > Manage Study > Study Data Supplier: Added Gherkin specification for study data supplier verification.
- Studies > Define Study > Study Activities > Study Activities: Added Gherkin specification and tests implementation for red bell handling.
- Studies > Define Study > Study Data Specifications > Study Activity Instances: Added Gherkin specification and tests implementation for red bell handling.
- Studies > Define Study > Study Data Specifications > Study Activity Instances: Added Gherkin specification and tests implementation for reviewed flag.
- Studies > Define Study > Study Data Specifications > Study Activity Instances: Added Gherkin specification and tests implementation for isImportant flag.

Solved Bugs
============

### Library

 **Code Lists -> Terms** 

- Binding a term to another Codelist is not refreshing the page

 **Concepts -> Activities -> Activity Instances** 

- Missing data domain values on second step of wizard stepper

 **Concepts -> Units** 

- Missing front-end validation on 'Conversion factor to master'


## V 2.1

New Features and Enhancements
============

### Fixes and Enhancements

- The current implementation of the CRF library definitions of forms, item groups and item was individually versioned, and the aggregated definition of forms and collection of forms was based on root relationship, i.e. not versioned relationships. This has been changed so all aggregate definition of CRF collections, forms, item groups and items now is based on versioned relationships when these are in final state. When editing these in draft state the reference will always be to the latest draft version. Be aware that when you want to use a new version of an element, then you need also to modify the parent.
- Enhancements to the wizard stepper now allow the linking of activity instances with sponsor values, including codelists like LBTEST/LBTESTCD.
- The selection of the --TEST/TESTCD codelist is now possible for instance classes that represent categorical and textual findings.
- The option to add and edit a requested activity from the 'Requested Activities' page in the Library has been removed
- The link to the 'Operation SoA' has been removed from the Detailed SoA page under the Study Activities menu
- The 'Visit window unit' warning text has been updated to make it more clear that the unit selected for the FIRST visit will be used for ALL visits in the study

### New Feature

- The Activities tab of the Library presents the Activity Instance Classes, including various hierarchical levels of instance classes, along with the Activity Item classes linked to different instance classes, all arranged in a tabular layout.
- The Library's Activities tab now displays the overview of Activity Instance Classes and Activity Item classes.
- The CRF is able to display layers of  Completion instructions, Design Notes, CDASH, SDTM, Topic Codes, ADaM, and internal keys using floating buttons to switch them on an off independently, provided that the information exists.
- New version or NeoDash report called "External Data File Specifications" released to PRD.

### End-to-End Automated test enhancements
- Various code improvements to ensure easier maintenance and overall tests stability.
- Library > Admin Definitions > Data Suppliers: Added Gherkin specifications and partial tests implementation.
- Library > Data Collection Standards > CRFs: Adjustments connected to the split into CRF Viewer and CRF Builder.
- Library > Data Collection Standards > CRF Viewer > CRF Viewer: Added Falcon download Gherkin specifications.
- Library > Data Collection Standards > CRF Builder > CRF Tree: Added CRF tree Gherkin specifications.
- Library > Data Collection Standards > CRF Builder > CRF Versioning: Add CRF versioning automation test implementation.
- Library > Concepts > Activities > Activity Group: Added Gherkin specification for group linking verification.
- Library > Concepts > Activities > Activity Subgroup: Added Gherkin specification for subgroup linking verification.
- Library > Concepts > Activities > Activity Instance Classes: Added Gherkin specification and tests implementation for Activity Instance Classes table.
- Library > Concepts > Activities > Activity Item Classes: Added Gherkin specification and tests implementation for Activity Item Classes table.
- Library > Concepts > Activities > Activity Instance Classes > Overview Page: Added Gherkin specification and tests implementation for Activity Instance Classes Overview Page.
- Library > Concepts > Activities > Activity Item Classes > Overview Page: Added Gherkin specification and tests implementation for Activity Item Classes Overview Page.
- Library > Concepts > Activities > Requested Activities: Updated tests implementation to reflect removal of create option from Library level.
- Studies > Define Studies > Study Activities > SoA: Updated tests implementation to reflect removal of Operational SoA view.

Solved Bugs
============

### Library

 **Code lists -> Terms** 

- Removed terms are being added to the table

 **Codelists -> Sponsor CT Packages** 

- Cypher query error on sponsor CT package table

 **Concepts -> Activities -> Activities** 

- Cached filtering in NNTable.vue and ActivitiesTable.vue
- Filter drop-down on Activities table do not take status selection into account
- Instances shown in different groupings depending on the view

 **Concepts -> Activities -> Activity Instances** 

- Link to NCI changed
- Missing Author ID in overview pages and NCI details in activity instance overview

 **Concepts -> Activities ->Activity Subgroups** 

- Issue with searching activity on activity subgroup page

 **Concepts -> CRF Builder -> CRF viewer** 

- Encountered an error message for ODM element type 'Template'

 **Concepts -> CRF Builder -> Items** 

- Vendor extension value are not recorded for an Odm Element

### Studies

 **Define Study -> Study Activities -> Schedule of Activities** 

- Detailed SOA in some Study: Study Activity Schedule creation & deletion must acquire Study write lock

 **Define Study -> Study Properties -> Study Type** 

- Study Properties are locked for a substudy

 **Define Study -> Study Strucutre -> Study Visits** 

- api sometimes gives visits the wrong unique visit number

 **Manage Study -> Study -> Study Status** 

- Encountered an error when unlocking a study
- Problem in locked vs Draft status

## V 2.0

New Features and Enhancements
============

### Fixes and Enhancements

- Study List page performance was improved including data loading, filtering and searching. 
2 new columns were added for Study List table: 
  - Latest released version
  - Latest locked version

### New Feature

- A new model for Controlled Terminology (CT) has been implemented. The new model is compatible with the CDISC rules for Code Lists and Terms, this avoids many limitations and work around which otherwise have been needed.
The change is transparent for users only using the Studies module - i.e., they will not notice any impact of this change.
For Library users a Terms page has been added under Code Lists that makes it easier to search and explore Terms. The interface for adding terms to Code Lists has been improved and the overview pages for Terms and Code Lists have been extended with more information and functionality.   

### End-to-End Automated test enhancements
 
- Various code improvements to ensure easier maintenance and overall tests stability.
- Library > Code Lists > CT Catalogues: Extended tests scope.
- Library > Code Lists > Sponsor: Extended tests scope.
- Library > Code Lists > Terms: Extended tests scope.

Solved Bugs
============

### Studies

 **-> Study List -> Deleted Studies** 

- Deleted studies appear in the Select study list, but cannot be selected


## V 0.21

New Features and Enhancements
============

### Fixes and Enhancements

- Introduced the Lab Spec Report (neodash report) that can replace/support the current Excel-based specification.
- Vendor extension is updated in order to improve the management of them for each eCRF elements. The Alias management is also improved by replacing the drop-down menu by a searchable table.
- All StudyBuilder references replaced with OpenStudyBuilder.
- Minor improvements to neodash reports for study metadata comparison, data exchange data models, and syntax template dashboards.

### New Feature

- A new menu item has been added to Library->Admin Definitions: Data Suppliers. Functionality for listing, creating, updating, retiring, reactivating and viewing the history of Data Suppliers is available in this new page.

### Performance Improvement

- Faster loading of 'Study Activity Instances' table.
- Faster loading of filters on 'Library Activities' and 'Library Activity Instances' pages.

### End-to-End Automated test enhancements
 
- Various code improvements to ensure easier maintenance and overall tests stability.
- Library > Admin Definitions > Data Suppliers: Added Gherkin specifications and partial tests implementation.
- Library > Data Collection Standards > CRFs: Adjustments connected to the split into CRF Viewer and CRF Builder.
- Library > Data Collection Standards > CRF Viewer > CRF Viewer: Added Falcon download Gherkin specifications.
- Library > Data Collection Standards > CRF Builder > CRF Tree: Added CRF tree Gherkin specifications.
- Library > Data Collection Standards > CRF Builder > CRF Versioning: Add CRF versioning automation test implementation.

Solved Bugs
============

### Library

 **Concepts -> Activities -> Activities Groups** 

- StudyActivity should select subgroup and group based on its current version in scope of selected activity

 **Concepts -> Activities -> Activity Instances** 

- Wizard stepper gets stuck when adding a new instance

### Studies

 **Define Study -> Study Activities** 

- Audit trail endpoint fails for a study

 **Define Study -> Study Activities -> Study Activities** 

- When creating StudyActivity from Library and searching for some value in the table, the /activities/headers endpoint fails

 **Define Study -> Study Structure -> Study Visits** 

- Export of study visits: study_id is empty

 **Define Study -> Study Title** 

- User with Read-only permissions - edit button not greyed out


## V 0.20

New Features and Enhancements
============

### Fixes and Enhancements

- The consumer API for Papillon has been updated to include topic codes that have no crosses (i.e. no visits linked to it).

### New Features

- In the Studies module, the Analysis Study Metadata page has been expanded with a MVP of the MDFLOW view.  
  MDFLOW is a representation of the flowchart (Schedule of Activity) containing one record (row) per parameter per analysis visit. 
  Organising the SoA in this way helps to generate ADaM datasets.   
  Please note that the MVP is not compliant with the NN ADaM master model.
- The users will be able to set up studies with subgroups now. This will allow the users to onboard studies with cohorts as well as disease sub-groups e.g. renal impairment studies.

### Performance improvement

- Introduced compact versions of GET /study-activities, /study-activitiy-instances, /study-soa-footnotes endpoints that are going to be used on the Detailed SoA page in the UI.
- Introduced compression of API responses.
- Improved throughput of the Consumer API by allowing it to process multiple requests concurrently.

### End-to-End Automated test enhancements
 
- Various code improvements to ensure easier maintenance and overall tests stability.
- Library > Concepts > Activities > Overview Pages: Refactored test code and extended test scope.
- Library > Concepts > CRFs > CRF View: Updated Gherkin specifactions and tests implementation.
- Studies > Define Study > Study Structure Wizard Stepper: Defined Gherkin specifactions and added tests implementation.
- Studies > Define Study > Study Activities > Schedule of Activities: Extended scope of tests for Protocol and Detailed view.

Solved Bugs
============

### Library

 **Code Lists -> Sponsor** 

- Code list table does not refresh after adding a new code list
- NCI preferred name should not be mandatory when adding a new code list

 **Code lists -> CT catalogues -> Show term -> Add term** 

- Missing check that name and sentence case name match

 **Concepts -> Activities -> Activity Instances** 

- Creating new activity instances error, odm mandatory when they should not.
- Wizard stepper gets stuck when adding a new instance

 **Concepts -> Activities -> Requested Activities** 

- ActivityRequest get automatically Retired when removing ActivityPlaceholder in a Study

### Studies

 **Define Study -> Data Specifications -> Study Activity Instances** 

- Filtering unstable

 **Define Study -> Study Activities -> Study Activities** 

- The filter restriction carries over when users try to add a new activity

 **Define Study -> Study Structure -> Study Visits** 

- Export of study visits: study_id is empty

 **Manage Study -> Study** 

- User with Read-only permissions allowing to delete the Study in the Application



## V 0.19

New Features and Enhancements
============

### Fixes and Enhancements

- The CRF View was updated:
     - Stylesheets options:
         - Radio buttons replaced with dropdown
         - "Blank" option removed
         - "SDTM Annotation" renamed to "CRF with annotations"
         - New option "Downloadable Falcon (word)" added
- Renamed buttons on the "CRF with annotations" view:
     - "CRF implementation guidelines" is named "Implementation guidelines"
     - "CRF completion guidelines" is named "Completion guidelines" 
     - "Sdtm" is named "SDTM"
- Addition of toggle button for viewing the underlying ODM XML of the CRF report
- The activity instances can be updated to add relevant activity items. The activity items can be seen in Activity instance overview page in OSB UI.
- For the Activities pages in the library new filtering options have been added over the tables to provide a more readily available way to filter activities, instances, groups and subgroups between the states "All", "Final", "Retired" and "Draft"
- The logic behind, when red bells appear in the 'Study Activities' tab and 'Study Activity Instance' tabs have been updated to only appear when an action is needed by the user. The updates ensure that:
     - Red bells will only appear in the 'Study Activities' tab, if changes are made in the library to the fields: Activity group, Activity subgroup or Activity name 
     - Red bells will only appear in the 'Study Activities Instances' tab, if changes are made in the library to to the fields: Instance name, Instance Class or TOPICCD
- IT Security updates are done part of Operations and Maintenance.
### Performance improvements

- Performance improvements in back-end when listing study visits, epochs and footnotes which also improved the performance of SoA Faster API endpoints for viewing and creating SoA footnotes, which result in improved end-user experience of handling SoA

### Consumer API updates

- The following changes are introduced to the OpenStudyBuilder Cosumer API, refer below:
   - New endpoints added
      - GET /v1/studies/{uid}/study-activity-instances
      - GET /v1/library/activities
      - GET /v1/library/activity-instances
   - Changes to existing endpoints: Additional fields are included in the following endpoints' responses.
      - GET /v1/studies/{uid}/study-activities 
          Added fields: 
          - activity_nci_concept_id
          - activity_nci_concept_name
      - GET /v1/studies/{uid}/detailed-soa
         Added fields:
          - study_activity_uid
          - activity_uid
          - activity_nci_concept_id
          - activity_nci_concept_name
      - GET /v1/studies/{uid}/operational-soa
         Added fields:
         - study_activity_uid
         - activity_nci_concept_id
         - activity_nci_concept_name
         - activity_instance_nci_concept_id
         - activity_instance_nci_concept_name

### End-to-End Automated test enhancements
 
- Various code improvements to ensure easier maintenance and overall tests stability.
- Library > Concepts > CRFs > CRF View: Added Gherkins specifications for CRF View page.
- Library > Concepts > Activities: Added tests for new way of filtering by Status.
- Studies > Define Study > Study Activities > Study Activities Placeholder: Added tests for red bell.

Solved Bugs
============

### Library

 **Concepts -> Activities -> Activities** 

- Missing definitions and synonyms to Activity views in Library

 **Concepts -> Activities -> Activities Instances** 

- Error shown when clicks on Hyperlink of 'Chloride Excretion Rate Urine' (one of the Activity Instance)

 **Concepts -> Activities -> Activity Instances** 

- Activity Instance table shows only a single group and subgroup combination for each instance
- Activity Instances can't be filtered by name column

 **Concepts > Activities > Activity Subgroups** 

- Rows per page not showing correct number of rows

### Reports

 **Neodash** 

- The Landing page is not shown when starting the NeoDash Report module

### Studies

 **Define Study -> Study Activities -> Schedule of Activities** 

- Missing definitions, synonyms and abbreviations to SoA activity selection interface

 **Define Study -> Study Activities -> Schedule of Activities -> Protocol** 

- Download of Protocol SOA in excel or csv doesn't contain the protocol SOA

 **Define Study -> Study Activities -> Study Activities** 

- Misaligned Activity Status returned by study-activities endpoint

 **Define Study -> Study Activities -> Study Visits** 

- History for manually defined visits not working

 **Define Study-> Study Structure -> Study Elements** 

- API Request not triggered on hitting save button

 **Manage Study -> Study** 

- User with Read-only permissions allowing to delete the Study in the Application


## V 0.18

New Features and Enhancements
============

### Fixes and enhancements

- The Activity Instances overview page in the Library module has gotten an visual overhaul as well as new functionality to make it easier for standards developers to view and manage the existing content of activities.
- Documentation Portal updates - typos are fixed.
- Added a faster endpoint for fetching a list of studies (used in the 'Select Study' dialog). 
- Improved speed of endpoints for fetching detailed/operational/protocol SoA.

### End-to-End Automated test enhancements
 
- Various code improvements to ensure easier maintenance and overall tests stability.
- Library > Concepts > Activity > Overview Pages: Added Gherkins specification for table Filtering.
- Library > Concepts > Activity > Activity Instance > Overview Page: Enabled tests verifing linked items.


Solved Bugs
============

### API

- Transaction related errors

### Library

 **Concepts -> Activities -> Activities** 

- Version number replicated in the UI for each deactivation and activation

 **Concepts -> Activities -> Activities Instances** 

- Fix activity instance class parent relationship

 **Concepts -> Activities -> Activity Groups** 

- Activity Group Overview not displaying Drafts subgroups
- Activity group overview page shows the wrong status for linked retired subgroups.
- Filters on the Overview page shows more data than included in the data table

 **Concepts -> Activities -> Activity Instances** 

- Creating new activity instances for the activity that exist
- Lack of Alphabetic sorting in the data domain dropdown list when adding activity instance in Step 2
- Not able to remove molecular weight for Numeric Findings activity instances in StudyBuilder UI

 **Concepts -> CRFs ->CRF View** 

- File extension is missing for downloaded CRFs

 **Syntax Templates -> Objective Templates -> Parent** 

- Scroll bar missing in add or edit parent template stepper

### Reports

 **Neodash** 

- The Landing page is not shown when starting the NeoDash Report module

### Studies

 **Define Study -> Study Activities** 

- The search field in the column filter dropdowns is not working
- Unchanged 'Activity groups' and 'Activity Subgroups' has to reselect it again

 **Define Study -> Study Activities -> Schedule of Activities -> Operational SoA** 

- Do not collapse visits

 **Define Study -> Study Structure** 

- Broken Study Structure - Study epochs copying is not possible


## V 0.17

New Features and Enhancements
============

### Fixes and enhancements

- The Activity Subgroups overview page in the Library module has gotten an visual overhaul as well as new functionality to make it easier for standards developers to view and manage the existing content of activities.

### New Features

- For Schedule of Activities, requested placeholders can now be shared between studies.  The studies sharing the same request will be informed about the updated information in a small pop-up when clicking on the red (!)-mark. Furthermore, the pop-up functionality is implemented for updates to activities in general to improve the user experience when activities are up-versioned.
- We will now be able to display collapsed/merged visits as a range or a list depending on requirements. This means that when collapsing 3 or more visits, timing of all visits will remain visible in protocol SoA.
- The consumer API has been expanded with a first version of a new SoA endpoint tailored for Papillons (Internal SoA consumption tool)

### Performance Improvements

- Improved performance of endpoints for fetching library activities and activity instances.

### End-to-End Automated test enhancements
 
- Various code improvements to ensure easier maintenance and overall tests stability
- Studies > Define Study > Study Activities > Schedule of Activities: Implemented tests for Handling Collapsed Visits
- Studies > Define Study > Study Activities > Study Activities: Implemented tests for Study Activities Placeholders
- Library > Concepts > Activity > Overview Pages: Extended tests scope for Activity, Activity Instance, Activity Group and Activity Subgroup
- Library > Syntax Templates: Extended tests scope & major refactorization to improve code maintenance

Solved Bugs
============

### API

 **Miscellaneous** 

- Operational/Detailed SoA issues with Xs and groupings

### Consumer API

 **Miscellaneous** 

- Filtering of Studies is not possible in Consumer API

### Library

 **Concepts -> Activities -> Activity Instances** 

- Creating new activity instances error, odm mandatory when they should not.
- Creating new activity instances for the activity that exist

### Studies

 **Define Study -> Study Activities -> Schedule of Activities -> Detailed** 

- Operational SoA discrepancy in sorting order

 **Define Study -> Study Structure -> Study Visits** 

- Study visits duplication is possible when created at the same time instead it should not allow it

 **Select Study** 

- Error in study acronym when changing between trials in production

 **View Specifications -> ICH M11** 

- ICH M11 page throwing error as 'list index out of range' with no further response

## V 0.16.1

### Fixes and Enhancements

- More than one special visit can now be created per epoch. The purpose of this feature is to update user guidelines and online help to reflect how special visits can be utilized in studies.

Solved Bug
============

### Studies

 **Define Study -> Study Activities -> Schedule of Activities -> Operational** 

- Request never completes for Operational SoA


## V 0.16

New Features and Enhancements
============

### New Features

- The new guided flow (wizard stepper) for creating Activity Instances has been updated in the application to cover additional activity instance classes.
- We will now be able to add more than one special visit (e.g. Early discontinuation visit) per epoch.

### Fixes and Enhancements

- The formatting of the Protocol SoA preview in OpenStudyBuilder has been updated so it aligns with how the format looks in the Protocol document.
- The Activity and Activity Groups overview pages in the Library module has gotten an visual overhaul as well as new functionality to make it easier for standards developers to view and manage the existing content of Activities and Activity Groups.
- Marked HTML properties of data models with format="html" in OpenAPI schema and added an HTML cleaner to input validator of those properties, allowing only a subset of HTML tags pass. (See the documentation for a complete list of supported HTML.) Fixed XSS vulnerabilities in the UI by adding missing HTML escaping or otherwise applying HTML sanitizer on data for rendering.
- Full text search for Activities. Auto scroll that "returns" to last edited Activity, Group etc.  Empty state for SoA table with redirect options to Study Activities and Study Visits pages. Various UI improvements and bug fixes.
- Updated existing DDF USDM adapter mappings to USDM version 3.11.0.
- Renamed prefix of DDF endpoints to USDM Add Registry Identifiers to USDM studies extracted from OpenStudyBuilder.
- Added Registry Identifiers to M11 study protocol extracted from OpenStudyBuilder. 
- Added Control Type to M11 study protocol extracted from Open StudyBuilder.
- Added Intervention Type to M11 study protocol extracted from OpenStudyBuilder.
- Added Population Type to M11 study protocol extracted from OpenStudyBuilder.
- Added Population Condition to M11 study protocol extracted from OpenStudyBuilder.
- Added units to Population age  to M11 study protocol extracted from OpenStudyBuilder.
- Updated Trial Phase code with human-readable decode meaning in M11 study protocol extracted from OpenStudyBuilder.
- The logic in the API for updating existing activity related content has been simplified to accept a full definition instead of changes. This will make the API easier to maintain and test.
- Neodash page UIs have been cleaned up to give the user a more polished and consistent experience.
- Consumer API endpoints updated to clearly indicate retrieved study version. Fixed issues with retrieval of study visits, activities, detailed and operational SoA.
- Improved performance of GET /study-activities and /study-activity-instances endpoints.

# End-to-End Automated test enhancements
 
- Various code improvements to ensure easier maintenance and overall tests stability
- Improvements to features and scenarios naming to enhance the way test results are grouped
- Studies & Library: Added tests for Online help
- Studies > Define Study > Study Structure > Study Visits: Added tests for Special Visits
- Studies > Define Study > Study Activities > Schedule of Activities > Detailed: Added tests for searching activity
- Studies > Study List > Study List: Added tests for Copy Study
- Studies > View Listings > Analysis Study Metadata (New): Added gherkin specifications
- Library > Concepts > Activity > Activity Instances: Extended scope of tests for New wizard stepper
- Library > Concepts > Activity > Activity: Extended scope of tests for overview page
- Library > Concepts > Activity > Activity Groups: Added gherkin specifications for overview page
- Library > Concepts > Activity > Activity Subgroups: Added gherkin specifications for overview page
- Library > Code Lists > Terms: Added gherkin specifications for CT terms
- Library > Admin Definitions > Clinical Programmes: Extended tests scope
- Library > Admin Definitions > Clinical Projects: Extended tests scope

Solved Bugs
============

There are no Bugs listed or resolved for this Release.



## V 0.15

New Features and Enhancements
============

### Fixes and Enhancements

- Added support for Sponsor Controlled Terminology terms through USDM Code instances fetching data from database. Updated USDM Intervention model, Study phase, Trial phase, Study type code, Arms type, Epoch type, Objective level, Endpoint level, Visit type, Visit contact modes, Therapeutic area codes, Trial types, Trial intent types. Reintegrated previously remove Study intervention export mapping.
- Added functionality to change the epoch if it was selected incorrectly for a newly added visit. Previously, the only option in such situations was to delete the visit and then add it again with the correct epoch. Now, a visit with the wrong epoch can be edited, the epoch can be corrected, and the visit can be saved.
- Various code improvements for better performance in the history pages of study structure. 
- Various quality improvements in the API for easier maintenance and better stability.  
- Improved logic for ODM descriptions in the API. It is now possible to select SoA groups for many activities at once when adding study activities.
- UI improvements to Schedule of Activities to accommodate smaller screens.
- Bulk edit feature has been updated to make the 'SoA group' field not required. This allows users to leave the field blank when completing the bulk edit of multible activities.

### New Features
- New compontent was added: The StudyBuilder Word Add-In can be build and installed on Microsoft Word as an Add-In to connect to an OpenStudyBuilder instance enabling live updates in a Protocol Word document.
- Drag-and-drop reordering of the SoA.  Rows in the detailed SoA can now be reordered using drag-and-drop. To enable, click the 3 dots to the left of a row title, select 'Reorder' in the menu and then you can reorder rows using your mouse.
- A first version of a new guided flow (wizard stepper) for creating Activity Instances has been included in the application.  This first version covers the creation of the numerical findings activity instance class and will later be extended to cover more activity instance classes as well as adding editing functionality.
- In the Library, overview pages have been added for Activity Groups and Activity Subgroups similar to the existing overview pages for Activities and Activity Instances. This will provide a better overview of the hierarchy of activities and their groupings.
- When creating a new study it is now possible to copy the study design from an existing structure. This will make it easier to set up sister trials as once the first trial has been setup it can be replicated with almost no effort.
- Study Audit Trail Version Filtering:  A new "Study Audit Trail" tab has been introduced, allowing users to select a Study UID and filter changes between two specific versions. This enhancement provides greater traceability by enabling users to view only the changes that occurred between selected study versions, improving audit clarity and version comparison.
- A new option, Allowed Extensions, has been added for including and excluding specific vendor extensions when generating the CRF View.

# End-to-End Automated test enhancements
- Various code improvements to ensure easier maintenance and overall tests stability.
- Implemented tests for table search.
- Implemented tests for table pagination.
- Implemented tests for exporting data in different formats.
- Studies > Study Structure > Study Vistis: Added test for epoch edition.
- Library > Concepts > Activities: Added tests for overview page (version 1.0).
- Library > Concepts > Activity > Activity Instances: Added tests for New wizard stepper (version 1.0).
- Library > Concepts > Units: Added tests for optional conversion factor.
- Library > Concepts > Activities: Moved test data creation to API calls.
- Library > Concepts > Units: Moved test data creation to API Calls.
- Library > Syntax Templates > Objectives & Endpoints: Moved test data creation to API calls.

Solved Bugs
============

### Library

 **Code Lists -> CT Packages** 

- Filtering CT Catalogues and others by date picker is not sending the requests

 **Concepts -> Activities** 

- Error in counting of rows in the view in Concept Library
- It should be impossible to use a newly drafted Activity Group in a study

 **Concepts -> Activities -> Activities** 

- Not able to save edited item from the existing activities

 **Concepts -> Activities -> Activities by Grouping** 

- Activities by Grouping showing wrong Group/Subgroup combinations

 **Concepts -> Activities -> Activity Subgroups** 

- Group name not shown in activity subgroup history table

 **Concepts -> Activities -> Activity instances** 

- PATCHing to remove optional values doesn't work

 **Concepts -> CRFs -> CRF Tree** 

- When adding a new Form to a Template, then the tree is not reloaded

 **Concepts -> CRFs -> CRF View** 

- The SDTM annotation are badly colorised versus the ItemGroup Domain color

### Reports

 **NeoDash** 

- NeoDash Study Compare report fail study visit comparison in some cases

 **NeoDash** 

- Download of CSV from Neodash report is blocked

### Studies

 **About Studies - > View Listings** 

- Analysis Study Metadata (New) is visible on Studies Summary page when feature flag is turned off

 **Define Study -> Data Specifications** 

- Downloaded file of Study Activity Instances does not have STUDY ID

 **Define Study -> Study Activities** 

- Exclamation mark doesn't disappear when updating the activity version
- Issue with selecting activity from other studies

 **Define Study -> Study Activities ->  Study Activities** 

- Not able to edit the data collection flag for a requested activity
- User is unable to create activity from another study

 **Define Study -> Study Activities -> Schedule of Activities -> Detailed** 

- Detailed SoA table misalignment in user interface (UI) view
- Performance issue in detailed soa with hiding and/or unhiding activities groups and/or subgroups
- issue with selecting or deselecting checkboxes next to activities

 **Define Study -> Study Activities -> Study Activities** 

- Retiring a SoA group results in error in study SoA

 **Define Study -> Study Structure** 

- API performance issue on Study Structure version history

 **Define Study -> Study Structure -> Study Visits** 

- Save button is not responding when user is editing non-visit, unscheduled visit and special visit
- Special visit and the issue with editing it in edit mode
- Unique visit number is editable for non-visit and unscheduled visit

 **Define Study -> Study Title** 

- When editing study title results in error due to study has subparts

 **Study List** 

- Problem with mouse-over in Study List on the column list

 **View Specifications -> ICH M11** 

- ICH M11 page error with no further response

 **View Specifications -> USDM** 

- USDM page results in error



## V 0.14.2

New Features and Enhancements
============
This release does not include any new features.

Solved Bugs
============
### Studies

 **Define Study -> Study Activities -> Schedule of Activities -> Detailed** 

- Issue in detailed soa with hiding and/or unhiding activities groups and/or subgroups

## V 0.14.1

New Features and Enhancements
============

- Enhancements to API performance concerning study visits, study epochs, and study activities are expected to significantly boost the performance of the StudyBuilder system when managing the Schedule of Activities (SoA).
- Schema migration scripts updated which unifies window units for StudyVisits within a single study. This migration also resulted in the unification of window units for Locked Studies.
- An option is now available to select the same Schedule of Activities (SoA) group for all chosen Study Activities.

Solved Bugs
============

### Library

 **Concepts -> Activities -> Activities** 

- Automatic instance up versioning creates more than one new version of instances
- User is unable to save edited item from the existing activities resulted in showing '2 Validation errors'

### Studies

 **Define Study -> Study Activities ->  Study Activities** 

- Error while adding Library activities to a study with a Bulk copying function

 **Define Study -> Study Activities -> Schedule of Activities -> Protocol** 

- Issue where some Activity groups and subgroups were missing in the protocol SoA, that affected both draft and locked studies.


## V 0.14

### Fixes and Enhancements

- Refactored the way we store end-user information so that we can properly identify and maintain unique users of the system.   Instead of just storing user initials, we now store user's id, username, name and other relevant information embedded in their JWT (authentication token).  In the UI we are now displaying username instead of initials of each change author.
- Ensuring that the Protocol SoA design doesn't changed for a locked study over time.
- Consistency requirement has been build in for the use of visit window time units across visits in a study. The visit window unit selected for the first visit created in a study will be used for all subsequent visits added to that study.
- The data model for activity instances has been expanded with properties for molecular weight, research lab and NCI concept names.
- The Activity Instance table now includes Activity Groups and Activity Subgroups. Updates to the sponsor import script to follow changes in the API Stricter validation of required text fields, such as name, to ensure that the text fields do not have redundant white spaces. This will improve the content quality of the StudyBuilder database. Improved handling of batch operations in the API, this ensures that the entire batch operation either succeeds or fails as a  whole. Various quality improvements in the API for easier maintenance and better stability
- We have implemented a new Boolean field to indicate complex unit conversion, and "molecular weight" has been included as an activity instance property. Please note that the feature implementation is ongoing, and additional updates will be released in upcoming versions.
- Alias is a temporary solution to hold Veeva internal identifiers, until an actual Veeva namespace is implemented.
- Updates to the import scripts and import data to prepare for the future activity instance wizard stepper, this is mostly relevant while developing the StudyBuilder application. Added extensions to the API to support the upcoming activity instance wizard stepper.
- Removed "Process Overview" screen as it did not add value as the process steps can be followed along the navigation menu

### New Features

- Leveraging USDM JSON metadata, we have added a new page to the Frontend displaying the ICH M11 template alongside the current metadata.
- It is now possible to bulk edit and bulk delete activities from the Detailed SoA.    A bulk edit and bulk delete button has been introduced in upper right hand corner of the Detailed SoA page. To use the bulk feature select the activities by clicking in the selection boxes in front of the activity and click on the Bulk action button and follow the guide on the screen. Only allowed edits (e.g. SoA group, Visit) will be possible via the screen.
- It is now possible to add a new activity directly from the Detailed SoA. This is done by clicking on the three small dots in front of an activity. Then select 'Add activity' from the pop-up and follow the flow.
- Configuring a new Neodash report entails presenting a Pre-define.xml report specifically tailored to a designated Study. This report includes a dataset list, SDTM variables, and, when relevant, a list of CT terms. These metadata selections are derived from the chosen ActivityInstance originating from the Schedule of Activity.
- Introducing the DDF USDM to StudyBuilder data model mapping for version 3.6. More technical adjustments on API layer will commence in further release.


Solved Bugs
============

### General

 **Miscellaneous** 

- Word "environment" to be removed from Production Application Home page

### Library

 **Code Lists -> Sponsor -> SDTM CT** 

- Error while trying to show all the codelist values

 **Concepts -> Activities -> Activities** 

- Not showing the correct Group in overview
- Sorting order is not in Alphabetical order

 **Concepts -> Activities -> Activities Instances** 

- Incorrect duplication check when creating new instances

 **Concepts -> Activities -> Activity Subgroups** 

- Activity Subgroup creating error while editing a draft activity subgroup

 **Concepts -> Units** 

- Edited unit is not shown in the table
- History is missing at Units table

### Studies

 **Define Study -> Data Specifications  -> Study Activity Instances** 

- Red-bell alert is not disappearing even after Dispensing visit instance changing into new version for some of trial IDs

 **Define Study -> Study Activities** 

- Unable to edit and submit Study Activity

 **Define Study -> Study Activities ->  Study Activities** 

- 'Update Activity Version' should be removed/nor displayed for placeholders which were rejected.
- Menu item option "delete" should be changed to "remove" for consistency
- Searching is not working as intended

 **Define Study -> Study Activities -> Schedule of Activities** 

- "Left/Right" scroll bar to be displayed in Protocol and Operational SoA without need to scroll to the bottom of the page

 **Define Study -> Study Activities -> Schedule of Activities -> Detailed** 

- 'Data validation error' when batch editing in SoA
- Collapse visits in detailed SoA: not possible if the activities are different. Wrong Pop-up message showing that visits are not the same
- Footnotes from other studies cannot be added
- Issue with displaying Activity/Visit when linking footnotes
- Unable to group visits that have sub-visits

 **Define Study -> Study Activities -> Schedule of Activities -> Protocol** 

- Some Trials having issue with displaying the protocol SoA table, throwing XML token error

 **Define Study -> Study Activities -> Schedule of Activities ->Detailed** 

- Activity instance contain blank option when edit SoA footnote

 **Define Study -> Study Properties -> Study Type** 

- Trial type cannot be updated under Study Type section

 **Define Study -> Study Structure -> Design Matrix** 

- Columns sliders are not showing correct status of columns in table

 **Define Study -> Study Structure -> Study Visits** 

- Duplicating special visit, unscheduled visit or non visit should not be possible.
- Study Visits can be edited to create circular timing relationships
- When visits are collapsed and de-collapsed, the visit type is also merged

 **View Specifications -> Clinical Transparency** 

- Make the Clinical Transparency XML file configurable to allow for sharing as Open Source
- Removal of the page header 'PharmaCM Specification'

 **View Specifications -> SDTM Study Design Datasets -> Trial Arm** 

- SDTM Study Design Datasets - trial arm table can not be shown due to missing value in ARMCD


## V 0.13

New Features and Enhancements
============

### Fixes and Enhancements

- It is now possible to exchange an activity directly on the Detailed SoA page by clicking the three dots in front of the activity.
- The Consumer API version 1 has been extended with two new GET endpoints: /studies/{uid}/detailed-soa /studies/
- The disclosure information from OpenStudyBuilder can now be downloaded as an XML file for upload to PharmaCM Specification.
- The SoA group for an activity can now be edited from the Detailed SoA page.
- Neodash dashboards are changed from Neo4j style to OpenStudyBuilder style.
- Clean-up of the API code to improve readability and maintainability. The API has been upgraded to run on Python 3.13.0 from 3.11.0.  The Study Visits endpoint in the Consumer API version 1 has been improved to give a relevant response for studies with no visits defined. Minor improvements to the CRF module in the Library. The title of the middle step of the "Add SoA footnotes" stepper has been changed from 'Create template' to 'Create footnote' to indicate that when creating a footnote from scratch it's not a template.  In the Unlink footnote pop-up window, that comes when hovering over an activity with a footnotes and pressing the "-" sign, the wording has been updated to make it more clear that the footnote is being unlinked from this particular activity. The previous wording could be interpreted as the footnote was going to be completely deleted. The Clinical Programmes & Projects pages under Admin Definitions in the library have been improved by adding filtering and column selection buttons. Further a title has been added to the two pages to align with the general look and feel of StudyBuilder.

### New Features

- A new menu option (Need help?) has been added to the Help menu (? icon) to allow navigation to the https://openstudybuilder.com/ site.
- In the Library a new Study Structures overview page is introduced. It will assist Standards Developers by offering an overview of how existing trials have been defined and allows users to view the study structures they can replicate, identify trends, and spot any deviations. The Study Structures page aims to increase consistency when setting up new trials. Studies that share the same structure are grouped together and listed in the table under the same row. The columns display numeric values indicating the number of arms/epochs/elements in the trial or Y/N to indicate if cohorts are part of the trial design.
- To facilitate that the different StudyBuilder environments are used for their intended purposes the top bar and front page of StudyBuilder environments: Development, Test, Preview, Validation and Education will now clearly indicate what environment the user is about to log on to.
- A feature toggle has been implemented to allow a StudyBuilder administrator to toggle on/off the "Analysis Study Metadata (New)" page under View Listings in the Studies module.
- New Neodash Dashboard for Activity Metadata Check.


Solved Bugs
============

### API

- When user tries to edit instance, an error appears on the screen

 **Miscellaneous** 

- It is still possible to link to an activity in requested library

### Library

 **Admin Definitions -> Projects** 

- Possible to create multiple projects with the same number

 **Code Lists -> Sponsor CT package** 

- Blank page with no data, no further response

 **Concepts -> Activities** 

- 'Clear All' not working as expected in the Filters
- 'Modified by' column has disappeared from Library/activities

 **Concepts -> Activities -> Activities** 

- Activity overview page fetches concepts/activities/activities/Activity_00000n twice
- Adding filter and use hyperlink is not aligned across library and study
- Legends for page history is covered by the lower 'close' bar

 **Concepts -> Activities -> Activity Subgroups** 

- Add missing translation entries for activity subgroup

 **Data Exchange Standards -> CDASH** 

- Misalignment between page content and breadcrumbs

 **Syntax Templates -> Templates -> Footnote templates** 

- Template footnote cannot be removed/unlinked using "-" function

 **Syntax Templates -> Time frames -> Parent** 

- Deleting Timeframe Template resets the table length

 **Template Instantiations -> Endpoints** 

- Clicking on view button is not working for Template Instantiations

### Reports

 **NeoDash** 

- NeoDash report for Syntax Templates do not show empty template parameters

### Studies

 **Define Study -> Data Specifications  -> Study Activity Instances** 

- If more than 10 instances exists, then it is not possible to select linkage
- Multiple required instances cannot be added after the activity is added to the study
- Activity Instance is linked to non-data carrying Activity.

 **Define Study -> Study Activities ->  Study Activities** 

- In the add activity flow - add from studies/acronym cannot be selected alone
- to remove DUPLICATE for manually defined visits

 **Define Study -> Study Activities -> Schedule of Activities** 

- Visit window with zero appears as '+0'

 **Define Study -> Study Activities -> Schedule of Activities -> Detailed** 

- Misalignment of text in Schedule of Activities

 **Define Study -> Study Activities -> Study Activities** 

- When sub group is not chosen, an error appears on the screen

 **Define Study -> Study Properties -> Study Attributes** 

- Align design of dialog box for copying study metadata
- Missing data on form when data were imported and then you want to edit them

 **Define Study -> Study Structure -> Study Visits** 

- Missing columns in downloaded versions (CSV and Excel)
- Repeating visit - repeating frequency is not populated in table

 **Manage Study -> Study -> Study Status** 

- Locking study should have a 'Locking description' title instead 'Release description'

 **Manage Study -> Study -> Study Subparts** 

- Adding subpart from existing studies, studies that do not belong to same project as parent study are on the list
- Adding subpart from existing studies: Study ID column is missing
- It should not be possible to change master study acronym for the subpart
- Removal of subpart is not present in audit trail

 **View Specifications -> Protocol Elements -> Study Population** 

- All criterias are not shown in Study Population section
- Empty rows show up in Study Population page
- Unnecessary functionality in Study Population

 **View Specifications -> USDM** 

- Misalignment between page content and breadcrumbs


## V 0.12.1

New Features and Enhancements
============

This release does not include any new features.

Solved Bugs
============

### Library

 **Concepts -> Activities** 

- Error Message appears when activating an activity

### Studies

 **Define Study -> Study Activities -> Schedule of Activities** 

- User cannot able to see the study activities in the protocol view due to error showing 'Maximum recursion depth exceeded in comparison'


## V 0.12

New Features and Enhancements
============

### Fixes and Enhancements

- Minor visual changes have been made to the System Announcement functionality to increase readability
- The edit "Activity Instance" form has been rewritten so it only fetches up to 20 activities instead of all (1000+) activities. This makes the form usable after a fraction of a second instead of the more than 20 seconds it used to take. The parameters in the URL path has gotten a unified naming scheme making the API easier to use for API users. In the "Add Visits" form it is now more intuitive for Standard Developers what information needs to be filled out when creating a visit meant to be a Global Anchor visits.  The Protocol SoA no longer shows "+/-" in front of a time window value of 0. Neomodel has been upgraded to version 5.3
- Various quality improvements by increased coverage of automated tests for the System Announcements functionality.
- The online help has been updated to include details about selection by Study Acronym.
- Footnotes can now be managed from the SoA table directly.
- Backend updates have been implemented to prepare for the need to save the Protocol SoA in a new database design. No changes to the frontend or impact on end users.
- Backend updates have been implemented to prepare for the ability to edit activity grouping
- Up-versioning an Activity now retains the existing links between Activities and Activity Instances. This significantly improves the time spend on managing Activities for Standards Developers as it requires 10 mouse clicks to to add a link to an Activity Instance from an Activity
- Under manage study StudyBuilder now support selection of Sponsor and CDISC CT Package. This selection will control display and submission values for study selections related to sponsor and/or CDISC CT.
- Updated activity instance classes and activity item classes.

### New Features

- Implemented API endpoints to read and write the state of feature flags, which are simple toggles for enabling or disabling selected parts of the application. The features in question can be anything from a complete module, such as the "Compounds" module under Library/Concepts, or something much smaller as a single button in a form. Once fully implemented this will allow us to perform more targeted user research (e.g. A/B testing) as well as allow the open source community to configure what parts of the application to use.
- The first version of the consumer API has been initiated and contains three endpoints to get a list of studies, a list of study visits for a study and an operational SoA for a study.
- It is now possible to remove an activity directly from the Detailed Schedule of Activities (SoA) page
- In the Studies part of the application the menu option 'Clinical Transparency' has been added. The new menu ensures the transparency information needed for upload to clinicaltrial.gov is made available in a downloadable format.



Solved Bugs
============

### API

 **Miscellaneous** 

- Fix linking to System Information API in Swagger

### General

 **Miscellaneous** 

- Performance issue or Slowness in StudyBuilder Application

### Library

 **Code Lists -> CT Catalogues** 

- Error message when adding an existing term to a codelist
- Remove codelist_library_name filter from term search in CT Catalogues

 **Code Lists -> Sponsor -> All** 

- Searched text gets added to output string

 **Concepts -> Activities -> Activities Instances** 

- Not able to change the activity for an activity instance

 **Concepts -> Activities -> Requested Activities** 

- Handling placeholders are not looking as expected
- User cannot able to change subgroup in handling of activity request

 **Syntax Templates -> Endpoint Templates** 

- Rows per page dropdown not working for User Defined Syntax Templates

### Studies

 **Define Study -> Data Specifications -> Study Activity instances** 

- When data collection = No, then 'add instance' must not be an option

 **Define Study -> Study Activities -> Schedule of Activities > Detailed** 

- Activities are assigned to non-visit and unscheduled visits via batch editing option
- Cannot able to remove a few Study Footnotes from the same item in SoA by issuing a few API endpoint calls

 **Define Study -> Study Activities -> Study Activities** 

- Filtering in Study activities causes error
- SoA group change having a dependency to activity grouping

 **Define Study -> Study Structure -> Study Branch** 

- Add branch arm: save button is spinning after the warning that subject number is higher than in arm

 **Define Study -> Study Structure -> Study Branches** 

- issue with ordering Study Branches

 **Define Study -> Study Structure -> Study Visits** 

- Issue with displaying save icon when Study visits in edit mode
- It is possible to mark visits without timing (non-visit, unscheduled visit) as SoA milestone via edit mode

 **Manage Study -> Study -> Study Subparts** 

- Sorting not working as expected in Study Subparts table
- It should be not possible to update study id of the study subpart
- Study subpart was created without "study acronym" which cannot be edited further




## V 0.11.2

No New features and/or enhancements added


Solved Bugs
============

### Library

 **Code Lists -> Sponsor -> All** 

- Terms deleted from sponsor codelists are removed or deleted from locked studies

 **Concepts -> Activities -> Activity Instances** 

- New Activity Instance versions sometimes link to an old version of the Activity


## V 0.11.1

No new features and/or enhancements added

Solved Bug
============

### Studies

**Define Study -> Study Activities ->Activities**

- Search doesn't result in relevant results


## V 0.11.0

## Fixes and Enhancements

- In the Protocol SoA the top-left cell text is now always displaying the word "Procedure" in an alignment with both the Novo Nordisk and TransCelerate protocol templates.
- Various quality improvements by increased coverage of automated tests. Various improvements to data import scripts for activity content. Simplified the process for creating new visit types in the Library and removed restrictions on what epochs a visit type can belong to.

## New features

- A new administration page has been created where administrators of the StudyBuilder application can toggle system wide announcements. This can be used for eg communicating closing windows to the end-users.



Solved Bugs
============

### Library

 **Code Lists -> Sponsor -> All** 

- Code list 'search with terms' shows terms connected to non-sponsor library

 **Concepts -> Activities -> Activities** 

- Cannot add a space while searching for a term or word

 **Concepts -> Activities -> Activities by Grouping** 

- Activity grouping showing incorrect result

 **Concepts -> Activities -> Requested Activities** 

- Incorrect system behaviour when trying to 'Add activity request'

### Studies

 **Define Study -> Data Specifications -> Study Activity Instances** 

- Selection of instances showing list includes instances not yet approved (Final)

 **Define Study -> Study Activities ->  Study Activities** 

- While adding study activities from other studies, an issue identified with displaying studies acronyms in the drop down list

 **Define Study -> Study Activities -> Schedule of Activities > Detailed** 

- Only the first 10 footnotes are visible in the protocol SoA
- visit numbers appears in the batch edit activities in detailed SoA

 **Define Study -> Study Activities -> Study Activities** 

- Colour for 'Not submitted' placeholder is not matching with the colour displayed as reference stated below the table

 **Define Study -> Study Structure -> Study Visits** 

- Additional sub visit radio button is missing
- Numbers for 'non-visit' and 'unscheduled visit' has been mixed up
- Required fields are not marked with '*' when creating visits under 'Study structure'

 **Process Overview -> Protocol process** 

- Study Activities menu items has incorrect links

## V 0.10.0

## Fixes and Enhancements

- The automatic visit numbering and naming functionality now support naming a visit as 'Visit 0' when the first visit in the study timeline is defined as an information visit.
- CDISC USDM generation is now integrated into the native API and can also be displayed and downloaded under the menu Studies -> View Specifications -> USDM.
- Introducing a new visit subclass called Repeating visit, which can typically be used in non-interventional studies. It is useful when participants need to return for the same visit multiple times based on their individual needs (for example, one participant may come to visit 3 five times, while another may have 10 visits as visit 3). If there are any requirements about the repetition of such visits (daily, weekly, monthly), then it can be defined via the Repeating frequency item. Note that Repeating visits should be used if you do not know in advance the number of repeats that will occur. If a fixed number of similar visits is planned, then these should be created as single scheduled visits and grouped in a consecutive visit group. Please find more details in the StudyBuilder Documentation Portal.
- Compound API partly prepared for refactoring, but functionality is not yet enabled for use.
- The API supports returning study selections related to sponsor and CDISC CT for the specific CT package selected for the study.
- It is now possible to edit and delete Clinical Programmes and Project on the Admin Definitions pages in Library.
- Study Visits can be marked as a SoA milestone, and then the related visit type can be displayed in the protocol SoA table header. On the protocol SoA page you can decide to display the SoA milestone, the study epochs, or both. The SoA milestones can also be displayed on the Study Design figure.
- Various performance improvements for Activities in Library
- When adding a study visit, the list of "Existing visits Names and Timing" can now show visit timing as either Week or Day depending on what "Time unit" the user selects in the Add study visit form. A sticky bar has been added to all History pages making actions for download or closing the window easy available at all times without the need for scrolling.
- When adding Activities from other studies it is now possible to search for a study to select from by using its acronym instead of the study id.
- Selected components in tables (eg. search fields, filter, dropdowns and action buttons) of the StudyBuilder user interface have been aligned to the Novo Nordisk design system to increase the visual consistency of the user interface.
- Front-end refreshes data from the back-end on switching pages/tabs
- Redesign of the Schedule of Activities and the footnotes section has been initiated. Among other improvements several of the SoA tabs have been combined into one tab.

## New Features

- New Neodash report to search and list CT code list and terms with history evolution over time.
- First version of StudyBuilder Consumer API exposing GET /studies endpoint
- A "Reports" button have been added to the top bar. Clicking this button opens a landing page in a new tab where existing NeoDash reports and dashboards are available. These reports can be used to deep dive in the standards and study information available in the StudyBuilder database.


Solved Bugs
============

### Library

#### Code Lists -> CT Catalogues

- Search bar has to be reloaded to show records when the search delivered none results

#### Code Lists -> Sponsor -> All

- Code list 'search with terms' creates duplicate search string and errors

#### Concepts -> Activities -> Activities

- Even after clearing the filter value the resulting rows are still showing in the window
- Filter does not return the full list of relevant results
- Filter on 'activity status=final' is not effective after selection of an activity

#### Concepts -> Activities -> Activity Groups

- Filter issues in library activity groups
- Search term is not removed when the page is refreshed

#### Concepts -> Activities -> Activity Instances 

- Wrong breadcrumbs (i.e. Navigation path) shown in Library section when navigated via Studies

#### Syntax Templates

- Adding missing new_version_default_description entry in locales

#### Syntax Templates -> Criteria Templates

- Audit trail part not working as expected both in Parent and Pre-instance of Inclusion criteria

#### Syntax Templates -> Criteria Templates -> Exclusion -> Parent

- Default filters are not selectable again after being removed

#### Syntax Templates -> Criteria Templates -> Inclusion -> Parent

- Error in header values when filtering in criteria templates

#### Syntax Templates -> Endpoints

- Endpoint template added twice at the same time

#### Syntax templates -> Objective templates -> Pre-instance

- For pre-instances unit is in uppercase if put it in start of sentence

### Studies

#### About Studies

- text in 'View Listing' is wrong

#### Define Study -> Registry Identifiers

- Edit form not reloading field values (after entry)

#### Define Study -> Study Activities

- Reload SoA Preferences & Time Unit when switching SoA tabs and opening SoA Settings

#### Define Study -> Study Activities -> Study Activities

- Removing search time does not update view

#### Define Study -> Study Criteria 

- When adding a Criteria based on a parent template from the Library, if the table on the screen has not loaded completely after toggling from pre-instances to parents, then the application throws an error

#### Define Study -> Study Criteria -> Inclusion Criteria

- Error in number of rows displayed per page

#### Define Study -> Study Population

- selection for PINF in study population disappears

#### Define Study -> Study Purpose -> Study Objectives

- Not possible to copy objectives from another study

#### Define Study -> Study Structure -> Study Cohorts

- Cohort short name 20 char limit not working

#### Define Study -> Study Structure -> Study Visits

- Duplicating study visits reverts table length to 10 items
- Fields visit number 1 and visit name visit 1 are not unique of the study as a manually defined value exists for some trials

#### Define Study-> Study Criteria-> Inclusion Criteria

- Activity groups are Title case inside sentences in Inclusion criteria
- Cannot able to view more than 10 rows in Inclusion criteria

#### General

- Study set-up user cannot save endpoints, error message is appearing for some trials

#### Manage Study -> Study ->  Study Core Attributes

- Cannot edit study acronym from study core attributes

#### Studies

- Studies main page - studies page has non functional buttons

#### Study List

- Sorting is not working in the 'Study list' menu


## V 0.9.2

New Features and Enhancements
============
No new features and/or enhancements are added

Solved Bugs
============

### Library

#### Concepts -> Activities -> Requested Activities

- Activity requests are missing from the 'Requested Activities' tab under 'Activities' in the Library

### Studies

#### Define Study -> Study Activities -> Study Activities

- Unable to change the SoA groups

#### Define Study -> Study Activities ->Activities

- Missing activities in "Studies" part compared with "Libary" part

#### Define Study -> Study Structure -> Study Visits

- Bulk edit for study visits not working
- When editing study visits the existing timing value is cleared

## V 0.9.1

New Features and Enhancements
============
No new features and/or enhancements are added

Solved Bugs
============

### Library

#### Concepts -> Activities -> Activities Instances

- Not able to change the Activity group / activity subgroup combination on an activity instance

### Studies

#### Define Study -> Study Activities -> Study Activities

- Not able to view History page - Results in 404 error
- Issue with creating manually defined visit
- Study Activities are having wrong order when navigating to next page

#### Define Study -> Study Purpose -> Study Objectives

- Can select Requested activities as template parameters

## V 0.9

New Features and Enhancements
============

### Disabled Features

- The placeholder tab for 'Activity instructions' has been removed from the 'Study Activities' page under the 'Define Study' menu as this functionality is not developed yet. The tab is planned to be added back once the functionality has been completed.  The placeholder tab for 'Study Estimands' has been removed from the 'Study Purpose' page under the 'Define Study' menu as this functionality is not developed yet. The tab is planned to be added back once the functionality has been completed.
- The compound module is under refactoring to be aligned with the Identification of Medical Products (IDMP) model, as this is not yet completed the Compound menu under Library, Concepts and the Study interventions menu under Studies, Define study is disabled. These will be added again in a future release.

### Fixes and Enhancements

- Improvements to API GET endpoints for an internal SDTM solution supplying metadata supporting SDTM generation.
- Improved workflow and functionalities for handling study activity placeholders and requests.
- The Neodash environment now support multiple reports and selection between them within the Neodash navigation panel.
- The entire StudyBuilder frontend have been migrated from Vue2 to Vue3
- When adding a new study it is now possible to search for the project ID. 
- When The main page of the Studies module now have additional descriptions of the different menu items under Studies. 
- When adding activities the Definition field is no longer mandatory to fill out The pre-selected filters for Activity Instances have been reduced to Activities, Activity instances, Status, Topic code and Legacy status Various minor update to the Library menu to improve readability. 
- When adding a Study Visit, the drop down list to select the time unit is now shown before the field to capture the timing - this will reduce the likelihood of users getting errors due to visits being defined out of order Various text fields for Study Properties and Study Populations have been made longer on the screen to avoid text being truncated when displayed.
- Various minor improvements to sorting and filtering
- Refactoring of API to improve performance when working with study selections Refactoring of UI to improve performance when working with drop down lists and filters
- The study visits pages now support manually defined visits with manually defined visit numbers and names.
- Implement support for additional registry identifiers in UI (API support was implemented in previous release).
- In the Detailed SoA identical activity groups are merged, so they not are displayed as duplicates. Improved error handling for import of study activity schedules. Performance improvements for study activities and SoA.
- Additional API tests are made to ensure that the study selections leave trace on the audit trail on every library update after the selection, so we can be in compliance with audit trail and study versioning solution design.
- Improved synchronisation logic between parent study and study subparts. Existing studies can be added as a study subpart. Correction to audit trail information for study subparts.
- When defining a Study Criteria, a warning text and exclamation mark is now shown to users if the criteria text exceeds 200 characters  The left-side menu is now highlighting the page currently shown on the screen after reloading the screen
- Refactoring of API to improve performance when working with Schedule of Activities (SoA).
- The system support selection of study duration time in days and weeks with baseline time as time 0.
- A number of performance improvements have been made for the SoA DOCX generation including a spinner when the system is processing the DOCX generation.

### New Features

- New functionality to define Sponsor CT Packages that enable a persistent reference to sponsor names and terms for a CDISC CT package.
- New main menu item under Studies, Define Study, Data Specifications for managing Study Activity Instance selections and display of the Operational SoA.
- New Neodash report for comparing two studies or two versions of a study.
- New Neodash report listing available template parameters, values, syntax templates for all types as well as study usage.
- New Neodash report that enable searching and listing audit trail information across data domains by users and datetime. This is a supplement to the view history forms within the application, as these is limited to a specific data domain.
- New Neodash report enabling listing all data exchange data models.


Solved Bugs
============

### API

#### Miscellaneous
- Clearing a StudyField get recorded in a non-standard way in audit trail
- Error message for syntax instances
- Front End sends multiple duplicated requests to API

### General

#### Both Studies and Libraries
- Navigation paths are missing in Breadcrumbs

### Library

#### Code Lists -> CT Catalogues
- 502 error appearing several times
- Putting a filter for "Submission value" on the page "All" causes an error

#### Code Lists -> CT Packages
- Modify the API endpoint dealing with displaying the CT Packages with only the Codelists/Terms belonging to the package

#### Code Lists -> Sponsor
- Duplicate options visible while searching for a term in sponsor codelists

#### Concepts
- Menubar items in Study affected by menubar items in Library and vice versa

#### Concepts -> Activities
- Sorting on Activity Group and/or Subgroup table throws error

#### Concepts -> Activities -> Activity Subgroups
- Filtering on Status column for Activity Subgroups not showing all options
- Sorting on Activity Group does not work
- Sorting on tables is not carried over when viewing next 10 items in a table

#### Concepts -> Activities -> Requested Activities
- Possible to select non-approved activity placeholders in the syntax templates in studies

#### Concepts -> CRFs -> CRF Templates
- UI CRF building cannot reorder questions (Items) in an ItemGroup
- UI CRF building does not retain previous data when adding new items
- UI ODM export length error

#### Concepts -> CRFs -> CRF Tree
- The Reorder toggle in the CRF Tree tab is not working

#### Concepts ->Activities
- 'Retired' state of requested Study Activities are displayed

#### List -> General Clinical Metadata
- Page is still showing for General Clinical Metadata (Removal needed)

#### Syntax Templates
- If you hide a parameter in a sequence of parameters the sentence generation is incorrect (Applicable for all Syntax templates)
- Library subsection name not aligned as 'Activity Instructions'

#### Syntax Templates -> Criteria Templates -> Inclusion (Parent)
- Searching for syntax templates extend the scope of the list
- Study can select criteria in draft state

#### Syntax Templates -> Endpoint Templates
- Activity parameter shown default in Step 1 is not reflected in the Step 2 (Test template)

#### Syntax templates
- URL for all of the templates showing wrong if you are navigate to 'Parent' template

#### Syntax templates -> Objective templates
- 'NA' answer is not stored correctly for the Template index when updating

### Studies

#### Define Study
- Missing sorting options (Ascending or Descending) under three dot menu of the column headers

#### Define Study -> Registry Identifiers
- Study Fields not cleaning the field value when selecting NA
- Page for Registry Identifiers do not display content for a study subpart

#### Define Study -> Study Activities
- Adding activities from other studies - "Requested" activities cannot be added by other studies
- 502 error appearing several times when adding new study activity
- Adding activity placeholder should not be possible from other studies.
- After changing the initial grouping of requested activity, then for this activity the activity group and subgroup are lost on study level
- Copy all button is not working when copying activities from other studies
- It must not be possible to copy a requested activity from one study to another
- Non-Display of Activities seen in Study Activities tab
- Search functionality comes with partly wrong results
- Study Set-up user must be able to edit any 'user-defined' syntax template
- Studies are not able to copy when adding Study Activities
- Study set-up users cannot edit their own SoA footnotes due to limited access (i.e, Library.Write access)
- Unable to add multiple activities from library due to an error stating one activity is already there
- Unable to copy all footnotes from one study to another study
- Batch edit study activities functionality is not working
- Fix time-unit mismatch in the Detailed SoA
- Adding footnotes from other studies has performance issue with displaying footnotes
- Lacking of footnote SoA tag when first time edit and assign the footnote SoA to a study activity
- SoA DocX performance issue

#### Define Study -> Study Criteria -> Inclusion Criteria
- Alignment of items in filter section
- Filtering in add study criteria from template is not unique to the type of criteria
- Filtering on in/exclusion criteria shows filtering options for both inclusion and exclusion criteria
- Retired criteria templates are appearing when choosing from library syntax template
- Template parameters starting letter appears with lower case (case sensitive)

#### Define Study -> Study Purpose -> Study Endpoints
- Copy all button is not working when copying activities from other studies
- Edit endpoint form doesn't support multiple units as there's no field for entering unit separator
- Study Endpoint not showing the separator dropdown menu when editing and adding multiple units
- Unable to create Study endpoints resulted in throwing error

#### Define Study -> Study Structure
- "Existing visits Names and Timing" on Add Study Visit is not showing all previously entered visits or not showing any visits at all
- The "Timeline preview" on the Study Visits tab is incorrectly limited to only show the amount of visits set to be shown by the "Rows per page" dropdown list at the bottom of the page

#### Define Study -> Study Structure -> Study Visits
- Could not delete Final treatment  ('End of treatment' ) as it is showing  Error: "NoneType" object has no attribute "visit_order"
- Time line preview is not refreshing automatically after adding the visit
- Adding visits manually defined visits in "Existing visits Names and timing window" not displayed in proper order
- Error in calculation of negative study duration time

#### Define Study -> Study Structure -> Study branches
- Updates to number of Patients in arm is only impacting in branch after F5

#### Define Study -> Study properties
- History page not showing study intent type null value code

#### Manage Study -> Study -> Study Core Attributes
- Navigation path for Study core Attributes missing (Breadcrumb error)

#### Manage Study -> Study -> Study Status
- Possible to open release and lock form for study subpart

#### Manage Study -> Study -> Study Subparts
- Multiple issues found when adding new study (or) existing study as Study Subparts
- Not possible to Edit a study subpart when logged in as a 'Study Setup User'
- Option to edit and reorder study subparts should be disabled for a locked parent study
- Possible to add a study subpart to a locked parent study

#### Study List
- Filtering on study list is not working correctly for study subparts
- It must be possible to add a study without Study number
- Not possible to see who has created a study
- The lack of sorting order for Project IDs made it difficult to search for specific individual Project IDs


## V 0.8.1

## New Features
- Initially one NeoDash report is included in the deployment process into the database. The NeoDash report can be opened when connecting manually to the database, see system user guide. Short NeoDash userguide added on the documentation protal.
- Under Library, Admin Definitions new pages support maintenance of Clinical Programmes and Projects.

## Feature Enhancements

### General
- Release number correctly displayed on About page. Various minor improvements to table displays.

### Studies
- Empty column is added to the Protocol SoA to support manual references to protocol sections.
- Add display of additional timing variable in Study Visits table. If a footnote is added to a level, that is hidden for the protocol SoA, then the footnote letter should be carried up to the next level above.  Hide retired library activities from the listing on the Add new study activity from library form.  Add unit name in API response for /concepts/numeric-values-with-unit.  Return all code lists for a CT term in API response from /ct/terms/{term_uid}/names.
- Possibility to control the display of the SoA groups in the Protocol SoA from the detailed SoA. Improved filtering on activity group and subgroup. DocX generation supported for Detailed SoA and available for download together with .csv files.
- All pages under Define Study menu now supports display of a released or locked study.
- Study Structure, Study Activities and Study Interventions pages also support display only views that can be used by all user groups including users with view only access.
- Under Manage studies the system supports defining sub part studies for a parent study, thereby supporting study definitions covering multiple parts with independent study design, SoA, etc.

### Libraries
- Performance Improvements done for Syntax Templates to work bit faster and to achieve better user experience.
- Additional attributes and minor improvements to activity request form (activity placeholders).
- Support multiple groupings can be defined for activity concepts.
- Improvements of sponsor preferred names for a number of CDISC controlled terminology as part of sample datasets.
- Overview pages for activities and activity instances now include an simple CDISC COSMoS YAML display page with a download option. Overviews are improved including cross reference hyperlinks.
- Uppercase first letter in template instantiation when first text is a Template Parameter.
- Add permanent filters on Library/concept/activities/List of activities and Activities Instances. Avoid overwriting existing choices in batch edit functionality in detailed SoA. Improve About StudyBuilder page front end. Option to go one step back in Library overview pages. Correct sorting of project ID when adding studies. Change key criteria column in criteria template table to Yes/No from True/False and include selection of value to edit dialogue. Update display of SBOM in About page.

### API
- Refactoring parts of the API code, including reduction of the number of calls made by the backend to the DataBase, to improve loading times when working with syntax templates
- API support study activity instances as part of the Operational SoA, UI implementation will follow in next release.
- Implement support for additional registry identifiers in API (UI implementation will follow in next release).
- Indexes and constraints added to the database to improve query performance. This reduces loading times for the various pages related to syntax templates in the front-end.


## Bug Fixes

### API
-  StudyBuilder Production Application stops working due to API logging overloaded
-  API cannot find correct authentication key after keyrotation.
-  Clearing a StudyField get recorded in a non-standard way in audit trail.
-  DELETE /ct/terms/{term_uid}/attributes/activation -> Unable to retire a term that is not included in the latest CT Package.

### DB Schema migration
- Missing relationships in Activities in the Library

### Library
-  Code Lists -> CT Packages:  Viewing code lists in past CDISC packages does not include all terms.
-  Code Lists -> CT catalogues: 502 error appearing several times (Temporary fix applied).
-  Concepts -> Activities: Default filters are bypassed when changing some other filtering parameter.
-  Concepts -> Activities: Error when filtering out Activity Group in Activity Subgroups tab.
-  Concepts -> Activities: The history pages of Activity Instances do not show Activity name.
-  Concepts -> Units: It is not possible to filter units on Unit Subset.
-  Concepts ->Activities: Handling placeholder request form greyes out.
-  Concepts ->Activities: Possible to select draft activities while creating and editing activity instances.
-  Syntax Templates -> Criteria Templates: When exporting preinstance templates to Excel the exported file contains no data and the column headers are not releated.
-  Syntax Templates -> Criteria templates: When downloading Inclusion Criteria pre-instances only the column headers are included in the downloaded file.

### Studies
-  Define Study -> Study Activities: Adding activities from other studies - "Requested" activities cannot be added by other studies
-  Define Study -> Study Activities: After adding activity placeholders, system does not allow to hide activity grouping
-  Define Study -> Study Activities: Creating activity placeholders without activity group and subgroup gives an error
-  Define Study -> Study Activities: Not possible to change preferred time unit in visit overview
-  Define Study -> Study Activities: Sorting of reference visit for special visit is not in ascending order
-  Define Study -> Study Activities: Retired' and 'Draft' activities are also shown by default in the 'Add study activities' window
-  Define Study -> Study Activities: Batch editing several activities in Detailed SoA sometimes adds an activity to more visits than selected
-  Define Study -> Study Activities: Clicking on the Protocol SoA tab returns an error in some cases
-  Define Study -> Study Activities: Default filters are bypassed when changing some other filtering parameter in the pop-up window to Add study activities from Library
-  Define Study -> Study Activities: It is not possible to filter on more than one column at a time when adding Activities from Library on the Study Activities tab
-  Define Study -> Study Activities: Performance issues when grouping visits on the Detailed SoA tab
-  Define Study -> Study Activities: Studies in production cannot remove activities 
-  Define Study -> Study Activities: The export of Study Activities do not include information in all columns
-  Define Study -> Study Activities: User is not directed back to the Edit dialogue after saving the footnote assignment on the Detailed SoA page
-  Define Study -> Study Activities: When adding activities from library, the filter put to selecting study activities is showing final activity request that have not yet been approved.
-  Define Study -> Study Activities: When creating a placeholder for a new activity request then it is possible to select subgroups that are still in draft, this makes the application throw an error
-  Define Study -> Study Activities: 502 error appearing several times when add new study activity (Temporary fix applied).
-  Define Study -> Study Criteria: Cannot change rows per page for criteria's
-  Define Study -> Study Criteria: When filling in any template some codelists have Empty 'codes' 
-  Define Study -> Study Criteria: Units showing in lower case in inclusion Criteria
-  Define Study -> Study Criteria: Filtering selection fields showing long HTML scripted text format of 'Guidance text'
-  Define Study -> Study Purpose: Difference in objective/endpoint from define to view spec to download
-  Define Study -> Study Purpose: Endpoint titles come with HTML when using a filter
-  Define Study -> Study Purpose: Previous selection does not disappear after importing a template
-  Define Study -> Study Purpose: Duplicated template parameters found in the Study Endpoint section.   
-  Define Study -> Study Structure: In Study Elements only 10 elements are shown even though more elements have been created
-  Define Study -> Study Structure: This page is not functional if a "Special Visit"  incorrectly is the only visit in a "Study Epoch" 
-  Define Study -> Study Structure: Week selected as preferred time unit is not reflected in Protocol SoA
-  Define Study -> StudySoAFootnotes is automatically updated when FootnotesRoot is updated, API returning latest FootnotesValue
-  View Listings -> Analysis study Metadata(New):  Page displays "white page" on Analysis Study Metadata page
-  View Specification -> SDTM Study Design Datasets: Excel download replace Null value by None - Should stay as empty cells


##  V 0.7.3 (01-FEB-2024)

## Fixes and Enhancements

### Studies
- Unwanted HTML tags are removed when listing 'Study Endpoint' template parameter values for selection in e.g. Study Objectives of Study Purpose.
- In the Version history table for various study elements, HTML characters in the text columns have been removed in Study Criteria.
- SDTM study design datasets can now be downloaded without error.
- Hiding retired activities and showing only Final activities in the list by default for better view in 'Studies' Module.

### Libraries
- Out of Memory error issue resolved when comparing the first and last version of a SDTM CT package in codelists.
- Removing "ADaM parameter code" as a mandatory field when adding a new Activitiy instance under concepts.
- If you hide a parameter in a sequence of parameters, the sentence generation is in correct format going forward for all template categories under Syntax templates.
- Hiding retired activities and showing only Final activities in the list by default for better view in 'Library' Module.
- On the "Overview" pages of "Activities" and "Activities Instances" boolean values are now displayed properly on the OSB YAML pane.
- Downloaded (.csv file) version of Inclusion Criteria Pre-instances contains all information going forward.

### API
- Refactoring parts of the API code, including reduction of the number of calls made by the backend to the DataBase, to improve loading times when working with syntax templates.
- The fundamental fix on API query parameter 'at_specified_date_time'is implemented resulted with no errors in API endpoints going forward.

##  V 0.7.2 (28-NOV-2023)

### Fixes and Enhancements
- Physical data model updates made for relationships from ActivityItemClass via ActivityItems to CTTerms for each ActivityInstnance, including simplifying the relationship cardinality. Name attribute removed from ActivityItem node, and ActivityItem node is no longer individually versioned in root/value pairs, but versioned as part of the outbound relationship from ActivityInstanceValue nodes..
- Study activity selection support selection of a specific activity grouping combination. Support the same activity can be added to the study activities multiple times under different groupings. Ability to display/hide groups for specific Activity Group combination. Ability to add SoA footnote at Activity Group level for specific group combination. Data collection Boolean added when searching and selection activities. Filtering corrected when searching and selection activities.is not working yet.
- New tabs added under Library -> Concepts -> Activities to support to support definition of activity groups and subgroups.Definition of activities and activity instances updated to use new activity groupings. Exiting tab for Activities by Groping now only support a hierarchal display of activity groupings. Page/size numbering is corrected when displaying activities in multiple groups. Data collection Boolean added for activities. NCI concept ID added for activities, activity instances and activity item class. Filtering and other display issues are corrected.
- Deleting a study epoch now reorders the remaining epochs correctly.
- The content on the Study Epoch page now remains visible after loading the Study Epochs page
- Adding a new visit more than once is now possible without reloading the Study Visit page under Study Structure.
- Proper error handling of strings with unbalanced parenthesis in Syntax Templates has been implemented in the API.
- API patching has been implemented for activityitemclass, if more than one version exists.
- Users are now able to select multiple study endpoints for secondary objectives under Study Purpose.
- The search bar on the Study Endpoints under Study Purpose is now working as intended.
- Indexes and constraints added to the database to improve query performance. This reduces loading times for the various pages related to syntax templates in the front-end.


### Other Changes

- StudyBuilder now supports creation and maintenance of footnotes in the Protocol SoA.

##  V 0.6.1 (27-SEP-2023)

### Fixes and Enhancements
- Syntax template refactorting includes 
    - Audit trial settings
    - API endpoints to retrieve Acitivity template instances
    - UI/UX improvements for study selections of syntax templates under study criteria
    - Study purpose and study activities, refinement of sequence numbering
    - Updates to 'edit' function for Objectives and Criterias
    - A number of improvements to both parent and pre-instance templates including display of history on both row and page level.

- Support multiple groupings and sub-groupings can be defined for activity concepts for both studies and libraries.

### New Features
- Under Study Activities sections, menu items and breadcrumbs where 'Flowchart' renamed to 'SoA' (Schedule of Activities), 'List of Study activities'renamed to 'Study Activities', 'Detailed Flowchart' renamed to 'Detailed SoA' and 'Protocol flowchart' renamed to 'Protocol SoA' in accordance with TransCelerate Common Protocol Template and ICH M11 terminology.
- SoA Footnotes implemented under Activities tab for Studies Module which helps the user can decide if the Activity Group or Subgroup is to be displayed or hidden in the Protocol SoA.

### Technical updates
- Renaming of 'data-import' repository to 'studybuilder-import'
- DDF adaptor repo changes from 'DDF-translator-lib' to 'studybuilder-ddf-api-adaptor'
- Neo4j DB version upgrade from V.4.4 to V.5.10, which includes Cypher changes (new syntax updates) and Management changes (changes to neo4j-admin, new command options, new backup file format and Custom procedures declaration updates). The versions precisely as neo4j DB version 5.10.0 and APOC version 5.10.1.

##  V 0.5 (05-JUL-2023)

### Fixes and Enhancements
- Improvements to audit trail tracking changes in outbound relationships to related nodes as changes.
- Documentation regarding packaging of python components (e.g. API) is outdated in several places. Corrected API issues reported by schemathesis. Auto-increment of version number enabled in the auto-generated openapi.json API specification.
Upgrade to Python version 3.11.
- Adding missing 'Number of Studies' column for Timeframe instance.
- Some column displays for activity instances has been removed, they will for the moment only be part of detailed displays.
- Improvements to license and SBOM display on About page.
- Various UI, Audit trail and Stability improvements.
- Syntax template functionalities in Library is refactored with improved data model and consistency.

### New Features
- System documentation and Online help on Locking and Versioning of Studies improved.
- Initial implementation for display of Data Exchange Standards for SDTM in Library menu (Part of the foundational data model representation linked to the Activity Concepts model similar to the CDISC Bio-medical Concepts mode).
- Import of core SDTM and SDTMIG data models from CDISC Library is supported going forward.
- New pre-instantiations of syntax templates replacing previous default values.
- Create and Maintain ClinSpark CRF Library using StudyBuilder
- Two sample study Metadata (MD) listings implemented to support ADaM dataset generation.

## V 0.4 (24-APR-2023)

### Fixes and Enhancements
- UI/UX improvements.
- Activity Placeholder updates and its corresponded API, UI, Logical and Physical data model updates.
- Sharing OpenStudyBuilder Solution code to Public gitlab (NN SBOM task file updates).
- Activity concepts model improvements, logical & physical data model updates.
- Enabling Study Metadata Listings, properties for generation of SDTM and relevant API endpoint updates.
- Improvements of CRF Management with vendor extension, CRF display in HTML or PDF format and OID & UID refactoring.
- Database Consistency Checks for Versioning Relationships on Library Nodes.
- Additional capabilities on Activity Instance and Item Class Model.
- Improved support for ODM.XML vendor extensions.
- Legacy migration of Activity Instance concepts have been adjusted to match the updated data model. Note the content is not fully curated yet, improvements will therefore come in next release.
- Global Audit Trail report shared as a NeoDash report (intially NeoDash report runs separately).

### New Features
- Locking and Versioning of Study Metadata (incl. API and UI Designs, Logical and Physical Data model updates).
- Import of core SDTM and SDTMIG data models from CDISC Library is supported now (Part of the foundational data model representation linked to the Activity Concepts model similar to the CDISC Bio-medical Concepts mode).
- The Data Model and Data Model IG data structures is extended with a number of attributes to support sponsor needs. Note the UI is not yet made for these part - sample data is loaded into the system database for utilisation by NeoDash reports.
- Initial version of DDF API adaptor enabling Digital Data Flow (DDF) compatible access to StudyBuilder as a DDF Study Definition Repository (SDR) solution.
- The data import repository will also include a DDF sample study. 
- The listing of activity concepts include links to overview pages of bot an Activity Concept and an Activity Instance Concept. This is on two separate tabs, one showing a form based overview and one showing a simplifies YAML based overview. The YAML based overview will in a later release be made fully CDISC COSMoS compliant.
- A NeoDash Report displayed with outbound relationships from the versioned value node.
- A NeoDash based report is included with a more comprehensive display and browsing capabilities of Activity Concepts. This NeoDash report in shared in the neo4j-mdr-db git repository and must be launched manually. 

## V 0.3 (17-FEB-2023)

### Fixes and Enhancements
- Fixes on CRF library
  - Issues on the Reference Extension on the Front-end fixed.
- Improvements on Study structure and Study Interventions.
- Fix applied on visual indication of required/mandatory (*) fields in UI so unnecessary error messages can be avoided.

### New Features
- Further additions to CRF library module.
- API refactoring done, majorly use of snake case and aligning SB API with Zalando Rest API guidelines.
- Implemented API to support Activity Placeholders and User Requested Activity Concept Requests.
- Audit trail history studies.
- Implemented Disease Milestones under Study Structure.
- OS packages has been added for generating PDF. OS software licenses are included in git repositories, including the third party licenses. 


## V 0.2 (12-DEC-2022)

### Fixes and Enhancements
- Locked version of documentation portal. 
- neo4j database version updated in dockerfile. 
- Updated README to correct default password error.
- Added README section about platform architectures and docker.
- Added separate README to allow for starting up the OpenStudyBuilder only using Docker for neo4j and the respective technologies for the rest of the components, such as python and yarn. This can be found in DeveloperSetupGuide.md.
- General source code quality improvements, below mentioned:
  - Aligned SB API with Zalando REST API Guidelines, e.g. naming of endpoints, query and path parameters, proper usage of HTTP methods etc.
  - A number of API refactorings to be more consistent in design and use of snake case including: Aligned StudyBuilder API with Zalando REST API Guidelines, e.g. naming of endpoints, query and path parameters, proper usage of HTTP methods etc.
  - Fixed major warnings reported by Pylint/SonarLint static code analyzers.
  - Removed unused endpoints and code.
- Filtering corrected for Activities in a number of places.
-  A number of fixes and improvements to CRF module:
  - Edit references from CRF tree.
  - Improvements in UI for CRF Instructions.
  - Support for exporting attributes as ODM.XML alias.
  - A number of corrections and improvements to the CRF Library pages and ODM.XML import and export capabilities
  - Improvements for ODM-XML Import.
  - API: Added a new field 'dispaly_text' on the relation between OdmItemRoot and CTTermRoot.
  - Data Model: Added 'display_text' between ODM Item and CT Term.
  - Mapper for ODM XML export added.
  - Added Import library for ClinSpark.
- A number of bug fixes including: 
   - All Study Field Selections related to CT must have relationships in the database to selected CT Term.
   - StudyBuilder is hanging when duplicating a StudyVisit is fixed.
   - All timings are available for syntax templates
- Improvements to sample data, data import and readme descriptions
- Improvements to SDTM Study Design dataset listings.
- Improvements on ease-of-use, clean and simplify sample data
- Page level Version History on Study Activities, Study Endpoints, Study Intervention, Registry identifier pages.
- Fix applied for Page level version history on Study Properties and on row level studies/criterias.

### New Features
- Flowchart fitting for studies with many visits.
- Improvements to Word add-in
- Support creation of special visits without a specific time point reference
- Support multiple ODM.XML styles and extensions.
- Initial implementation to support generation of Clinical Trial Registration information in CDISC CTR.XML format. Note this is in part one only available via the API, a display via the View Spcifications menu item will be added later. Study Objectives & Endpoints HTML table built in the UI.


## V 0.1 (24-OCT-2022)

Initial commit to Public Gitlab.
