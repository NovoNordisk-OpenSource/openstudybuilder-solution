"""
Imports a new version of a Sponsor Model from its CSV files.

Two phases share the same analysis:

- ``analyze`` is read-only: it maps the CSVs exactly like the ``import_sponsor_data``
  script, checks their columns against the latest schema and compares them with the
  previous version of the model;
- ``start_import`` repeats the analysis (nothing the client says is trusted) and hands
  the resulting plan to a background job that writes everything in ONE transaction.

All reads that go through ``@db.transaction`` services happen in the analysis, in the
request thread. The job only calls services that join an open transaction, so a failure
anywhere rolls back the schema version, the model, its datasets, Domain terms and
variables together.
"""

import hashlib
import json
import logging
from collections.abc import Sequence
from dataclasses import asdict, dataclass, field
from typing import Any

from fastapi import BackgroundTasks
from pydantic import ValidationError

from clinical_mdr_api.domain_repositories.libraries.library_repository import (
    LibraryRepository,
)
from clinical_mdr_api.domain_repositories.standard_data_models.sponsor_model_repository import (
    SponsorModelRepository,
)
from clinical_mdr_api.domain_repositories.standard_data_models.sponsor_model_schema_repository import (
    SponsorModelSchemaRepository,
)
from clinical_mdr_api.domains.standard_data_models.sponsor_model_import.csv_input import (
    ImportIssue,
    ParsedCsv,
    error_issue,
    parse_csv,
)
from clinical_mdr_api.domains.standard_data_models.sponsor_model_import.import_preparation import (
    DOMAIN_CODELIST_UID,
    CaselessMap,
    ImportContext,
    PreparedDatasets,
    PreparedRow,
    prepare_datasets,
    prepare_variables,
)
from clinical_mdr_api.domains.standard_data_models.sponsor_model_import.model_diff import (
    DATASET_IGNORED_FIELDS,
    DATASET_KEY,
    DATASET_LOSSY_FIELDS,
    VARIABLE_KEY,
    VARIABLE_LOSSY_FIELDS,
    EntityDiff,
    diff_items,
    flatten_stored_dataset,
    flatten_stored_variable,
)
from clinical_mdr_api.domains.standard_data_models.sponsor_model_import.property_definition import (
    PropertyDefinition,
)
from clinical_mdr_api.domains.standard_data_models.sponsor_model_import.schema_check import (
    IMPORTABLE_ENTITIES,
    RESERVED_CSV_COLUMNS,
    NewFieldDefinition,
    UndeclaredColumn,
    find_undeclared_columns,
    uncovered_columns,
    validate_new_fields,
)
from clinical_mdr_api.domains.standard_data_models.sponsor_model_import.schema_definition import (
    ENTITY_DATASET,
    ENTITY_DATASET_VARIABLE,
    SchemaDefinition,
    SchemaDefinitionError,
    parse_schema,
)
from clinical_mdr_api.domains.standard_data_models.sponsor_model_import.schema_generator import (
    SchemaGenerationError,
    generate_next_schema,
)
from clinical_mdr_api.models.controlled_terminologies.ct_term import (
    CTTermCodelistInput,
    CTTermCreateInput,
)
from clinical_mdr_api.models.jobs.job import JobResponse
from clinical_mdr_api.models.standard_data_models.sponsor_model import (
    SponsorModelCreateInput,
)
from clinical_mdr_api.models.standard_data_models.sponsor_model_dataset import (
    SponsorModelDatasetInput,
)
from clinical_mdr_api.models.standard_data_models.sponsor_model_dataset_variable import (
    SponsorModelDatasetVariableInput,
)
from clinical_mdr_api.models.standard_data_models.sponsor_model_import import (
    SponsorModelImportAnalysis,
    SponsorModelImportDiff,
    SponsorModelImportDiffItem,
    SponsorModelImportEntityDiff,
    SponsorModelImportFieldChange,
    SponsorModelImportIgnoredColumn,
    SponsorModelImportInfo,
    SponsorModelImportIssue,
    SponsorModelImportNewField,
    SponsorModelImportResult,
    SponsorModelImportUndeclaredColumn,
)
from clinical_mdr_api.models.standard_data_models.sponsor_model_schema import (
    SponsorModelSchemaCreateInput,
)
from clinical_mdr_api.services._background_job import background_job, job_log
from clinical_mdr_api.services.controlled_terminologies.ct_codelist import (
    CTCodelistService,
)
from clinical_mdr_api.services.controlled_terminologies.ct_codelist_attributes import (
    CTCodelistAttributesService,
)
from clinical_mdr_api.services.controlled_terminologies.ct_term import CTTermService
from clinical_mdr_api.services.standard_data_models.sponsor_model import (
    SponsorModelService,
)
from clinical_mdr_api.services.standard_data_models.sponsor_model_dataset import (
    SponsorModelDatasetService,
)
from clinical_mdr_api.services.standard_data_models.sponsor_model_dataset_variable import (
    SponsorModelDatasetVariableService,
)
from clinical_mdr_api.services.standard_data_models.sponsor_model_schema import (
    SponsorModelSchemaService,
)
from clinical_mdr_api.services.standard_data_models.sponsor_model_schema_interpreter import (
    SponsorModelSchemaInterpreter,
)
from common.auth.user import user
from common.config import settings
from common.exceptions import (
    AlreadyExistsException,
    BusinessLogicException,
    NotFoundException,
    ValidationException,
)

log = logging.getLogger(__name__)

MAX_REPORTED_WARNINGS = 20
DOMAIN_TERM_CATALOGUE = "SDTM CT"
MAX_MESSAGE_ERRORS = 5


@dataclass(frozen=True)
class ImportPlan:
    """Everything the job needs to write; computed and validated before it starts."""

    info: SponsorModelImportInfo
    model_name: str
    schema_version: int
    base_schema_version: int
    new_schema_text: str | None
    dataset_bodies: list[dict[str, Any]]
    variable_bodies: list[dict[str, Any]]
    domain_terms: list[CTTermCreateInput]
    warnings: list[ImportIssue]


@dataclass
class _Analysis:
    info: SponsorModelImportInfo
    model_name: str
    model_exists: bool = False
    latest_schema_version: int | None = None
    issues: list[ImportIssue] = field(default_factory=list)
    undeclared: list[UndeclaredColumn] = field(default_factory=list)
    uncovered: list[UndeclaredColumn] = field(default_factory=list)
    ignored: list[tuple[str, str]] = field(default_factory=list)
    dataset_rows: list[PreparedRow] = field(default_factory=list)
    variable_rows: list[PreparedRow] = field(default_factory=list)
    domain_terms: list[CTTermCreateInput] = field(default_factory=list)
    domain_terms_existing: int = 0
    new_schema_text: str | None = None
    previous: tuple[str, int] | None = None
    dataset_diff: EntityDiff | None = None
    variable_diff: EntityDiff | None = None
    fingerprint: str | None = None

    @property
    def errors(self) -> list[ImportIssue]:
        return [issue for issue in self.issues if issue.is_error]

    @property
    def warnings(self) -> list[ImportIssue]:
        return [issue for issue in self.issues if not issue.is_error]

    @property
    def can_commit(self) -> bool:
        return not self.errors and not self.uncovered

    @property
    def creates_new_schema_version(self) -> bool:
        return self.new_schema_text is not None

    @property
    def target_schema_version(self) -> int | None:
        if self.latest_schema_version is None:
            return None
        return self.latest_schema_version + (
            1 if self.creates_new_schema_version else 0
        )


def _to_issue(issue: ImportIssue) -> SponsorModelImportIssue:
    return SponsorModelImportIssue(
        code=issue.code,
        severity=issue.severity,
        message=issue.message,
        entity=issue.entity,
        row=issue.row,
        column=issue.column,
    )


def _to_undeclared(column: UndeclaredColumn) -> SponsorModelImportUndeclaredColumn:
    return SponsorModelImportUndeclaredColumn(
        entity=column.entity,
        header=column.header,
        default_api_field=column.default_api_field,
        suggested_type=column.suggested_type,
        samples=list(column.samples),
    )


def _to_entity_diff(diff: EntityDiff) -> SponsorModelImportEntityDiff:
    def refs(items) -> list[SponsorModelImportDiffItem]:
        return [
            SponsorModelImportDiffItem(key=list(item.key), label=item.label)
            for item in items
        ]

    def changed(items) -> list[SponsorModelImportDiffItem]:
        return [
            SponsorModelImportDiffItem(
                key=list(item.key),
                label=item.label,
                changes=[
                    SponsorModelImportFieldChange(
                        field=change.field, old=change.old, new=change.new
                    )
                    for change in item.changes
                ],
            )
            for item in items
        ]

    return SponsorModelImportEntityDiff(
        new_count=len(diff.new),
        changed_count=len(diff.changed),
        removed_count=len(diff.removed),
        reordered_count=len(diff.reordered),
        unchanged_count=diff.unchanged,
        new_items=refs(diff.new),
        changed_items=changed(diff.changed),
        removed_items=refs(diff.removed),
        reordered_items=changed(diff.reordered),
        added_fields=diff.added_fields,
        removed_fields=diff.removed_fields,
    )


def _domain_new_field(new_field: SponsorModelImportNewField) -> NewFieldDefinition:
    return NewFieldDefinition(
        entity=new_field.entity,
        source_field=new_field.source_field,
        api_field=new_field.api_field,
        type=new_field.type,
        default=new_field.default,
        column_title=new_field.column_title or None,
        default_visible=new_field.default_visible,
        order=new_field.order,
        ignore=new_field.ignore,
    )


class SponsorModelImportService:
    def __init__(self) -> None:
        self.author_id = user().id()
        self._model_repository = SponsorModelRepository()
        self._schema_repository = SponsorModelSchemaRepository()
        self._ct_term_lists: dict[str, CaselessMap] = {}

    def __del__(self) -> None:
        model_repository = getattr(self, "_model_repository", None)
        if model_repository is not None:
            model_repository.close()

    # ------------------------------------------------------------------ analysis

    def analyze(
        self,
        info: SponsorModelImportInfo,
        datasets_csv: bytes,
        variables_csv: bytes,
        new_fields: Sequence[SponsorModelImportNewField] = (),
    ) -> SponsorModelImportAnalysis:
        analysis = self._analyze(
            info,
            datasets_csv,
            variables_csv,
            [_domain_new_field(f) for f in new_fields],
            include_diff=True,
        )
        diff = None
        if analysis.dataset_diff is not None and analysis.variable_diff is not None:
            diff = SponsorModelImportDiff(
                previous_model_name=analysis.previous[0] if analysis.previous else None,
                previous_version_number=(
                    analysis.previous[1] if analysis.previous else None
                ),
                datasets=_to_entity_diff(analysis.dataset_diff),
                dataset_variables=_to_entity_diff(analysis.variable_diff),
            )
        return SponsorModelImportAnalysis(
            sponsor_model_name=analysis.model_name,
            model_exists=analysis.model_exists,
            library_name=analysis.info.library_name,
            latest_schema_version=analysis.latest_schema_version,
            target_schema_version=analysis.target_schema_version,
            creates_new_schema_version=analysis.creates_new_schema_version,
            dataset_count=len(analysis.dataset_rows),
            variable_count=len(analysis.variable_rows),
            domain_terms_to_create=len(analysis.domain_terms),
            domain_terms_existing=analysis.domain_terms_existing,
            errors=[_to_issue(issue) for issue in analysis.errors],
            warnings=[_to_issue(issue) for issue in analysis.warnings],
            undeclared_columns=[_to_undeclared(c) for c in analysis.undeclared],
            uncovered_columns=[_to_undeclared(c) for c in analysis.uncovered],
            ignored_columns=[
                SponsorModelImportIgnoredColumn(entity=entity, header=header)
                for entity, header in analysis.ignored
            ],
            diff=diff,
            can_commit=analysis.can_commit,
            analysis_fingerprint=analysis.fingerprint,
        )

    def _analyze(
        self,
        info: SponsorModelImportInfo,
        datasets_csv: bytes,
        variables_csv: bytes,
        new_fields: list[NewFieldDefinition],
        *,
        include_diff: bool,
    ) -> _Analysis:
        version_number = int(info.sponsor_model_version_number)
        model_name = self._model_repository.generate_name(
            ig_uid=info.ig_uid,
            ig_version_number=info.ig_version_number,
            version_number=info.sponsor_model_version_number,
            name_qualifier=info.name_qualifier,
        )
        result = _Analysis(info=info, model_name=model_name)
        issues = result.issues

        self._check_target(result)
        schema, latest_text = self._load_latest_schema(result)

        datasets_parsed, dataset_issues = parse_csv(
            datasets_csv,
            entity=ENTITY_DATASET,
            file_label="The datasets file",
            max_bytes=settings.sponsor_model_import_max_file_bytes,
        )
        variables_parsed, variable_issues = parse_csv(
            variables_csv,
            entity=ENTITY_DATASET_VARIABLE,
            file_label="The variables file",
            max_bytes=settings.sponsor_model_import_max_file_bytes,
        )
        issues += dataset_issues + variable_issues
        if schema is None or datasets_parsed is None or variables_parsed is None:
            return result

        parsed_by_entity = {
            ENTITY_DATASET: datasets_parsed,
            ENTITY_DATASET_VARIABLE: variables_parsed,
        }
        undeclared_by_entity = {
            entity: find_undeclared_columns(schema, entity, parsed_by_entity[entity])
            for entity in IMPORTABLE_ENTITIES
        }
        result.undeclared = [c for cols in undeclared_by_entity.values() for c in cols]
        issues += validate_new_fields(
            schema,
            new_fields,
            {
                entity: {c.header for c in cols}
                for entity, cols in undeclared_by_entity.items()
            },
        )
        result.uncovered = uncovered_columns(result.undeclared, new_fields)

        # Columns the schema ignores, plus the ones the user chose to ignore.
        ignored_columns: dict[str, set[str]] = {}
        for entity in IMPORTABLE_ENTITIES:
            declared_undeclared = {c.header for c in undeclared_by_entity[entity]}
            ignored_columns[entity] = set(schema.entity(entity).ignored) | {
                f.source_field
                for f in new_fields
                if f.entity == entity
                and f.ignore
                and f.source_field in declared_undeclared
            }
            result.ignored += [
                (entity, header)
                for header in parsed_by_entity[entity].headers
                if header in ignored_columns[entity]
            ]

        # Columns the user has not defined yet are mapped with the suggested
        # definition so the review already shows realistic values; a commit refuses
        # to proceed until every one of them is defined.
        definitions = self._definitions(schema, new_fields, result.uncovered, issues)

        context = ImportContext(
            ig_uid=info.ig_uid,
            ig_version_number=info.ig_version_number,
            sponsor_model_version_number=info.sponsor_model_version_number,
            library_name=info.library_name,
            sponsor_model_name=model_name,
        )
        prepared_datasets, mapping_issues = prepare_datasets(
            datasets_parsed,
            definitions[ENTITY_DATASET],
            context,
            dynamic_columns=frozenset(),
            ignored_columns=ignored_columns[ENTITY_DATASET],
        )
        issues += mapping_issues
        result.dataset_rows = prepared_datasets.rows

        codelist_uids = self._codelist_lookup(variables_parsed)
        result.variable_rows, variable_mapping_issues = prepare_variables(
            variables_parsed,
            definitions[ENTITY_DATASET_VARIABLE],
            context,
            {row.body["dataset_uid"] for row in prepared_datasets.rows},
            codelist_uids,
            self._terms_of_codelist,
            dynamic_columns=RESERVED_CSV_COLUMNS,
            ignored_columns=ignored_columns[ENTITY_DATASET_VARIABLE],
        )
        issues += variable_mapping_issues

        self._plan_domain_terms(result, prepared_datasets)
        self._prepare_new_schema(result, latest_text, new_fields)

        result.previous = self._model_repository.find_previous_version(
            ig_uid=info.ig_uid,
            ig_version_number=info.ig_version_number,
            name_qualifier=info.name_qualifier,
            library_name=info.library_name,
            version_number=version_number,
        )
        if include_diff:
            self._compute_diff(result)
        result.fingerprint = self._fingerprint(
            info, datasets_csv, variables_csv, new_fields, result
        )
        return result

    def _check_target(self, result: _Analysis) -> None:
        info = result.info
        try:
            library = LibraryRepository().find_by_name(info.library_name)
            if not library.is_editable:
                result.issues.append(
                    error_issue(
                        "library_not_editable",
                        f"The library '{info.library_name}' cannot be modified.",
                    )
                )
        except NotFoundException:
            result.issues.append(
                error_issue(
                    "library_not_found",
                    f"The library '{info.library_name}' doesn't exist.",
                )
            )
        if not self._model_repository.ig_version_exists(
            info.ig_uid, info.ig_version_number
        ):
            result.issues.append(
                error_issue(
                    "ig_version_not_found",
                    f"Version '{info.ig_version_number}' of the Implementation "
                    f"Guide '{info.ig_uid}' doesn't exist.",
                )
            )
        if not self._model_repository.data_model_catalogue_exists(info.ig_uid):
            result.issues.append(
                error_issue(
                    "catalogue_not_found",
                    f"The data model catalogue '{info.ig_uid}' (named like the "
                    "Implementation Guide) doesn't exist; the datasets are linked "
                    "to it.",
                )
            )
        result.model_exists = self._model_repository.name_exists(result.model_name)
        if result.model_exists:
            result.issues.append(
                error_issue(
                    "model_exists",
                    f"A sponsor model named '{result.model_name}' already exists.",
                )
            )

    def _load_latest_schema(
        self, result: _Analysis
    ) -> tuple[SchemaDefinition | None, str]:
        library = result.info.library_name
        published = SponsorModelSchemaService().get_all(library_name=library)
        if not published:
            result.issues.append(
                error_issue(
                    "no_schema",
                    f"No sponsor model schema is published for the library "
                    f"'{library}'. Publish one first (the import_sponsor_data script "
                    "does this).",
                )
            )
            return None, ""
        result.latest_schema_version = max(item.schema_version for item in published)
        stored = self._schema_repository.get_by_version(
            library, result.latest_schema_version
        )
        if stored is None:
            result.issues.append(
                error_issue(
                    "schema_changed",
                    f"Schema version {result.latest_schema_version} disappeared "
                    "while checking; re-run the analysis.",
                )
            )
            return None, ""
        text = stored.schema_vo.schema
        try:
            return parse_schema(text), text
        except SchemaDefinitionError as exc:
            result.issues.append(
                error_issue(
                    "schema_unusable",
                    f"The latest schema (version {result.latest_schema_version}) "
                    f"cannot be used for importing: {exc}",
                )
            )
            return None, ""

    @staticmethod
    def _definitions(
        schema: SchemaDefinition,
        new_fields: list[NewFieldDefinition],
        uncovered: list[UndeclaredColumn],
        issues: list[ImportIssue],
    ) -> dict[str, list[PropertyDefinition]]:
        definitions = {
            entity: schema.property_definitions(entity)
            for entity in IMPORTABLE_ENTITIES
        }
        failed = {(i.entity, i.column) for i in issues if i.is_error}
        for new_field in new_fields:
            if (
                new_field.entity in definitions
                and not new_field.ignore
                and (new_field.entity, new_field.source_field) not in failed
            ):
                definitions[new_field.entity].append(new_field.to_property_definition())
        taken = {
            entity: {d.api_field for d in defs} for entity, defs in definitions.items()
        }
        for column in uncovered:
            if (
                column.default_api_field
                and column.default_api_field not in taken[column.entity]
            ):
                suggestion = NewFieldDefinition(
                    column.entity,
                    column.header,
                    column.default_api_field,
                    column.suggested_type,
                )
                definitions[column.entity].append(suggestion.to_property_definition())
                taken[column.entity].add(column.default_api_field)
        return definitions

    def _codelist_lookup(self, variables: ParsedCsv) -> CaselessMap:
        if not RESERVED_CSV_COLUMNS & set(variables.headers) and (
            "term" not in variables.headers
        ):
            return CaselessMap()
        # Same listing the script reads from GET /ct/codelists/attributes.
        codelists = CTCodelistAttributesService().get_all_ct_codelists(
            catalogue_name=None, library=None, package=None, page_size=0
        )
        return CaselessMap(
            (item.submission_value, item.codelist_uid)
            for item in codelists.items
            if item.submission_value
        )

    def _terms_of_codelist(self, codelist_uid: str) -> CaselessMap:
        if codelist_uid not in self._ct_term_lists:
            terms = CTCodelistService().list_terms(
                codelist_uid=codelist_uid,
                include_removed=False,
                include_ts_parameters=False,
                page_size=0,
            )
            self._ct_term_lists[codelist_uid] = CaselessMap(
                (item.submission_value, item.term_uid)
                for item in terms.items
                if item.submission_value
            )
        return self._ct_term_lists[codelist_uid]

    def _plan_domain_terms(
        self, result: _Analysis, prepared_datasets: PreparedDatasets
    ) -> None:
        """Domain terms the datasets need, skipping the ones that already exist."""
        if not prepared_datasets.domain_terms:
            return
        try:
            existing = CTCodelistService().list_terms(
                codelist_uid=DOMAIN_CODELIST_UID,
                include_removed=False,
                include_ts_parameters=False,
                page_size=0,
            )
        except (NotFoundException, BusinessLogicException) as exc:
            result.issues.append(
                error_issue(
                    "domain_codelist_unavailable",
                    f"The Domain codelist {DOMAIN_CODELIST_UID} is needed for "
                    f"non-standard datasets but cannot be used: {exc}",
                    ENTITY_DATASET,
                )
            )
            return
        submission_values = {item.submission_value for item in existing.items}
        names = {item.sponsor_preferred_name for item in existing.items}

        for spec in prepared_datasets.domain_terms:
            if spec.submission_value in submission_values:
                result.domain_terms_existing += 1
                continue
            if spec.label in names:
                result.issues.append(
                    error_issue(
                        "domain_term_name_conflict",
                        f"A Domain term named '{spec.label}' already exists for "
                        f"another dataset, so one cannot be created for "
                        f"'{spec.submission_value}'.",
                        ENTITY_DATASET,
                    )
                )
                continue
            try:
                term_input = CTTermCreateInput(
                    catalogue_names=[DOMAIN_TERM_CATALOGUE],
                    codelists=[
                        CTTermCodelistInput(
                            codelist_uid=DOMAIN_CODELIST_UID,
                            submission_value=spec.submission_value,
                            order=spec.order,
                        )
                    ],
                    nci_preferred_name="UNK",
                    definition=spec.definition or "",
                    sponsor_preferred_name=spec.label,
                    sponsor_preferred_name_sentence_case=spec.label.lower(),
                    library_name=result.info.library_name,
                )
            except ValidationError:
                result.issues.append(
                    error_issue(
                        "domain_term_invalid",
                        f"The Domain term for dataset '{spec.submission_value}' is "
                        "incomplete; check its label and comment.",
                        ENTITY_DATASET,
                    )
                )
                continue
            result.domain_terms.append(term_input)
            submission_values.add(spec.submission_value)
            names.add(spec.label)

    def _prepare_new_schema(
        self,
        result: _Analysis,
        latest_text: str,
        new_fields: list[NewFieldDefinition],
    ) -> None:
        if not new_fields or result.uncovered or result.errors:
            return
        try:
            result.new_schema_text = generate_next_schema(
                latest_text, new_fields, model_name=result.model_name
            )
        except (SchemaGenerationError, SchemaDefinitionError) as exc:
            result.issues.append(error_issue("schema_generation_failed", str(exc)))

    def _compute_diff(self, result: _Analysis) -> None:
        new_datasets = [row.body for row in result.dataset_rows]
        new_variables = [row.body for row in result.variable_rows]
        stored_datasets: list[dict[str, Any]] = []
        stored_variables: list[dict[str, Any]] = []
        if result.previous is not None:
            previous_name, previous_version = result.previous
            # Variable instances are shared by the model versions that did not change
            # them, so the version is needed to get the rows of this model only.
            stored_datasets = [
                flatten_stored_dataset(item.model_dump())
                for item in SponsorModelDatasetService()
                .get_all_items(
                    sponsor_model_name=previous_name,
                    sponsor_model_version=str(previous_version),
                    page_size=0,
                )
                .items
            ]
            stored_variables = [
                flatten_stored_variable(item.model_dump())
                for item in SponsorModelDatasetVariableService()
                .get_all_items(
                    sponsor_model_name=previous_name,
                    sponsor_model_version=str(previous_version),
                    page_size=0,
                )
                .items
            ]
        result.dataset_diff = diff_items(
            new_datasets,
            stored_datasets,
            DATASET_KEY,
            ignored_fields=DATASET_IGNORED_FIELDS,
            lossy_fields=DATASET_LOSSY_FIELDS,
        )
        result.variable_diff = diff_items(
            new_variables,
            stored_variables,
            VARIABLE_KEY,
            lossy_fields=VARIABLE_LOSSY_FIELDS,
        )

    @staticmethod
    def _fingerprint(
        info: SponsorModelImportInfo,
        datasets_csv: bytes,
        variables_csv: bytes,
        new_fields: list[NewFieldDefinition],
        result: _Analysis,
    ) -> str:
        payload = {
            "info": info.model_dump(),
            "datasets": hashlib.sha256(datasets_csv).hexdigest(),
            "variables": hashlib.sha256(variables_csv).hexdigest(),
            "new_fields": sorted(
                (asdict(f) for f in new_fields),
                key=lambda f: (f["entity"], f["source_field"]),
            ),
            "latest_schema_version": result.latest_schema_version,
            "previous_model": result.previous[0] if result.previous else None,
        }
        return hashlib.sha256(
            json.dumps(payload, sort_keys=True, default=str).encode("utf-8")
        ).hexdigest()

    # -------------------------------------------------------------------- import

    def start_import(
        self,
        info: SponsorModelImportInfo,
        datasets_csv: bytes,
        variables_csv: bytes,
        new_fields: Sequence[SponsorModelImportNewField],
        analysis_fingerprint: str,
        background_tasks: BackgroundTasks,
    ) -> JobResponse:
        analysis = self._analyze(
            info,
            datasets_csv,
            variables_csv,
            [_domain_new_field(f) for f in new_fields],
            include_diff=False,
        )
        if analysis.errors:
            shown = "; ".join(i.message for i in analysis.errors[:MAX_MESSAGE_ERRORS])
            raise ValidationException(
                msg=f"The import cannot proceed ({len(analysis.errors)} error(s)): "
                f"{shown}"
            )
        if analysis.uncovered:
            columns = ", ".join(
                f"'{c.header}' ({c.entity})" for c in analysis.uncovered
            )
            raise ValidationException(
                msg=f"These columns are not declared in the schema and have no "
                f"definition: {columns}."
            )
        if analysis.fingerprint != analysis_fingerprint:
            raise AlreadyExistsException(
                msg="The analysis is stale: the files, the definitions or the "
                "published schemas changed since it was made. Run the analysis again."
            )

        plan = self._build_plan(analysis)
        return self._execute_plan(
            plan,
            background_tasks=background_tasks,  # type: ignore[call-arg]
            job_name=f"Import sponsor model {plan.model_name}",
        )

    @staticmethod
    def _build_plan(analysis: _Analysis) -> ImportPlan:
        assert analysis.latest_schema_version is not None
        assert analysis.target_schema_version is not None
        return ImportPlan(
            info=analysis.info,
            model_name=analysis.model_name,
            schema_version=analysis.target_schema_version,
            base_schema_version=analysis.latest_schema_version,
            new_schema_text=analysis.new_schema_text,
            dataset_bodies=[row.body for row in analysis.dataset_rows],
            variable_bodies=[row.body for row in analysis.variable_rows],
            domain_terms=analysis.domain_terms,
            warnings=analysis.warnings,
        )

    @background_job(default_job_name="import_sponsor_model")
    def _execute_plan(self, plan: ImportPlan) -> SponsorModelImportResult:
        """Runs inside the job's single transaction; any exception rolls everything back."""
        library = plan.info.library_name
        try:
            return self._write_plan(plan)
        except BaseException:
            # The rolled back schema version may already sit in the process-wide
            # caches; drop it so it cannot be served afterwards.
            SponsorModelSchemaService.evict_cached(library, plan.schema_version)
            SponsorModelSchemaInterpreter.evict_cached(library, plan.schema_version)
            raise

    def _write_plan(self, plan: ImportPlan) -> SponsorModelImportResult:
        info = plan.info
        library = info.library_name

        # Serialise with any other import: both re-checks below are only meaningful
        # once concurrent writers have committed.
        self._schema_repository.acquire_write_lock(library)
        if self._model_repository.name_exists(plan.model_name):
            raise AlreadyExistsException(
                msg=f"A sponsor model named '{plan.model_name}' already exists."
            )
        published = SponsorModelSchemaService().get_all(library_name=library)
        latest = max((item.schema_version for item in published), default=None)
        if latest != plan.base_schema_version:
            raise AlreadyExistsException(
                msg=f"The sponsor model schema changed while the import was "
                f"starting (latest version is now {latest}, the analysis used "
                f"{plan.base_schema_version}). Run the analysis again."
            )

        if plan.new_schema_text is not None:
            try:
                SponsorModelSchemaService().publish(
                    SponsorModelSchemaCreateInput(
                        schema_version=plan.schema_version,
                        schema=plan.new_schema_text,
                        library_name=library,
                    )
                )
            except AlreadyExistsException as exc:
                raise AlreadyExistsException(
                    msg="Another schema version was published while the import "
                    "was starting. Run the analysis again."
                ) from exc
            job_log(f"Published sponsor model schema version {plan.schema_version}")

        SponsorModelService().create(
            SponsorModelCreateInput(
                ig_uid=info.ig_uid,
                ig_version_number=info.ig_version_number,
                version_number=info.sponsor_model_version_number,
                library_name=library,
                name_qualifier=info.name_qualifier,
                schema_version=plan.schema_version,
            )
        )
        job_log(f"Created sponsor model {plan.model_name}")

        dataset_service = SponsorModelDatasetService()
        for body in plan.dataset_bodies:
            dataset_service.create(SponsorModelDatasetInput(**body))
        term_service = CTTermService()
        for term_input in plan.domain_terms:
            term_service.create(term_input)
        job_log(
            f"Created {len(plan.dataset_bodies)} datasets and "
            f"{len(plan.domain_terms)} Domain terms"
        )

        variable_service = SponsorModelDatasetVariableService()
        for body in plan.variable_bodies:
            variable_service.create(SponsorModelDatasetVariableInput(**body))
        job_log(f"Created {len(plan.variable_bodies)} variables")

        return SponsorModelImportResult(
            sponsor_model_name=plan.model_name,
            schema_version=plan.schema_version,
            created_schema_version=plan.new_schema_text is not None,
            dataset_count=len(plan.dataset_bodies),
            variable_count=len(plan.variable_bodies),
            domain_terms_created=len(plan.domain_terms),
            warning_count=len(plan.warnings),
            warnings=[
                self._warning_text(w) for w in plan.warnings[:MAX_REPORTED_WARNINGS]
            ],
        )

    @staticmethod
    def _warning_text(issue: ImportIssue) -> str:
        where = f" (line {issue.row})" if issue.row else ""
        return f"{issue.message}{where}"
