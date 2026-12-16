import re
from collections import defaultdict
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from clinical_mdr_api.domains.standard_data_models.sponsor_model_import.csv_input import (
    ImportIssue,
    ParsedCsv,
    error_issue,
    warning_issue,
)
from clinical_mdr_api.domains.standard_data_models.sponsor_model_import.parsers import (
    parse_bool,
)
from clinical_mdr_api.domains.standard_data_models.sponsor_model_import.property_definition import (
    PropertyDefinition,
)
from clinical_mdr_api.domains.standard_data_models.sponsor_model_import.row_mapper import (
    MissingRequiredColumnError,
    RowMapper,
)
from clinical_mdr_api.domains.standard_data_models.sponsor_model_import.schema_definition import (
    ENTITY_DATASET,
    ENTITY_DATASET_VARIABLE,
)

MAX_ISSUES_PER_CODE = 50

DOMAIN_CODELIST_UID = "C66734"


class CaselessMap:
    """Case-insensitive str -> str lookup; the last pair for a key wins."""

    def __init__(self, pairs: Iterable[tuple[str, str]] = ()) -> None:
        self._data = {key.lower(): value for key, value in pairs}

    def __contains__(self, key: object) -> bool:
        return isinstance(key, str) and key.lower() in self._data

    def get(self, key: str | None) -> str | None:
        if key is None:
            return None
        return self._data.get(key.lower())

    def __len__(self) -> int:
        return len(self._data)


class IssueCollector:
    """Collects issues, keeping only the first few per code to bound payload size."""

    def __init__(self, limit: int = MAX_ISSUES_PER_CODE) -> None:
        self._limit = limit
        self._by_code: dict[tuple[str, str | None], list[ImportIssue]] = defaultdict(
            list
        )
        self._dropped: dict[tuple[str, str | None], int] = defaultdict(int)

    def add(self, issue: ImportIssue) -> None:
        key = (issue.code, issue.entity)
        if len(self._by_code[key]) < self._limit:
            self._by_code[key].append(issue)
        else:
            self._dropped[key] += 1

    def extend(self, issues: Iterable[ImportIssue]) -> None:
        for issue in issues:
            self.add(issue)

    def issues(self) -> list[ImportIssue]:
        result: list[ImportIssue] = []
        for key, items in self._by_code.items():
            result.extend(items)
            if self._dropped[key]:
                first = items[0]
                result.append(
                    ImportIssue(
                        code=first.code,
                        severity=first.severity,
                        message=f"... and {self._dropped[key]} more '{first.code}' "
                        "issue(s) of the same kind.",
                        entity=first.entity,
                    )
                )
        return result


@dataclass(frozen=True)
class ImportContext:
    ig_uid: str
    ig_version_number: str
    sponsor_model_version_number: str
    library_name: str
    sponsor_model_name: str

    def common_body_params(self) -> dict[str, Any]:
        return {
            "target_data_model_catalogue": self.ig_uid,
            "sponsor_model_name": self.sponsor_model_name,
            "sponsor_model_version_number": self.sponsor_model_version_number,
            "library_name": self.library_name,
        }


@dataclass(frozen=True)
class PreparedRow:
    body: dict[str, Any]
    row: int


@dataclass(frozen=True)
class DomainTermSpec:
    submission_value: str
    order: int | None
    label: str
    definition: str | None


@dataclass
class PreparedDatasets:
    rows: list[PreparedRow] = field(default_factory=list)
    domain_terms: list[DomainTermSpec] = field(default_factory=list)


def _build_mapper(
    parsed: ParsedCsv,
    definitions: Sequence[PropertyDefinition],
    dynamic_columns: Collection[str] | None,
    ignored_columns: Collection[str],
    entity: str,
    collector: IssueCollector,
) -> RowMapper | None:
    try:
        return RowMapper(parsed.headers, definitions, dynamic_columns, ignored_columns)
    except MissingRequiredColumnError as exc:
        collector.add(
            error_issue(
                "missing_required_column",
                f"Required column '{exc.column}' is missing from the CSV.",
                entity,
                row=1,
                column=exc.column,
            )
        )
        return None


def prepare_datasets(
    parsed: ParsedCsv,
    definitions: Sequence[PropertyDefinition],
    context: ImportContext,
    *,
    dynamic_columns: Collection[str] | None = None,
    ignored_columns: Collection[str] = (),
) -> tuple[PreparedDatasets, list[ImportIssue]]:
    """Map dataset CSV rows to API bodies (port of the script's ``handle_datasets``)."""
    collector = IssueCollector()
    prepared = PreparedDatasets()
    mapper = _build_mapper(
        parsed, definitions, dynamic_columns, ignored_columns, ENTITY_DATASET, collector
    )
    if mapper is None:
        return prepared, collector.issues()

    order_auto = "enrich_build_order" not in parsed.headers
    counter = 0
    seen: dict[str, int] = {}
    common = context.common_body_params()

    for row, row_number in zip(parsed.rows, parsed.row_numbers, strict=True):
        try:
            body = mapper.map_row(row)
        except (ValueError, KeyError, AttributeError) as exc:
            collector.add(
                error_issue(
                    "row_mapping_failed", str(exc), ENTITY_DATASET, row=row_number
                )
            )
            continue
        if order_auto:
            counter += 1
            body["enrich_build_order"] = counter
        body.update(common)

        dataset_uid = body.get("dataset_uid")
        if not dataset_uid:
            collector.add(
                error_issue(
                    "missing_key",
                    "Dataset has no value in the dataset (Table) column.",
                    ENTITY_DATASET,
                    row=row_number,
                )
            )
            continue
        if dataset_uid in seen:
            collector.add(
                error_issue(
                    "duplicate_key",
                    f"Dataset '{dataset_uid}' is repeated (first on line "
                    f"{seen[dataset_uid]}).",
                    ENTITY_DATASET,
                    row=row_number,
                )
            )
            continue
        seen[dataset_uid] = row_number

        for list_field in ("keys", "sort_keys"):
            values = body.get(list_field) or []
            repeated = sorted({value for value in values if values.count(value) > 1})
            if repeated:
                collector.add(
                    warning_issue(
                        "repeated_key",
                        f"Dataset '{dataset_uid}' lists {list_field.replace('_', ' ')} "
                        f"more than once: {', '.join(repeated)}.",
                        ENTITY_DATASET,
                        row=row_number,
                    )
                )

        if body.get("is_basic_std") is False:
            label = body.get("label")
            if not label:
                collector.add(
                    error_issue(
                        "missing_label",
                        f"Dataset '{dataset_uid}' is not a basic standard dataset, "
                        "so a Domain term is created from its label, but the label "
                        "is empty.",
                        ENTITY_DATASET,
                        row=row_number,
                    )
                )
                continue
            prepared.domain_terms.append(
                DomainTermSpec(
                    submission_value=dataset_uid,
                    order=body.get("enrich_build_order"),
                    label=label,
                    definition=body.get("comment"),
                )
            )
        prepared.rows.append(PreparedRow(body=body, row=row_number))
    return prepared, collector.issues()


def parse_referenced_ct(
    row: Mapping[str, str],
    codelist_uids: CaselessMap,
    terms_for_codelist: Callable[[str], CaselessMap],
) -> tuple[list[str], list[str], list[str]]:
    """
    Resolve the codelists/terms a variable references (port of the script's
    ``parse_referenced_ct``). Returns ``(codelist_uids, term_uids, problems)``;
    ``problems`` lists values that did not resolve (the script drops them silently).
    """
    references_codelists: list[str] = []
    references_terms: list[str] = []
    problems: list[str] = []

    xml_codelist_multi = parse_bool(row.get("xmlcodelist_multi", ""))
    raw_term = row.get("term", "")
    if xml_codelist_multi is True and (raw_term or None) != "*":
        for raw_value in raw_term.split("|"):
            submission_value = re.sub(r"[()]", "", raw_value)
            if submission_value in codelist_uids:
                references_codelists.append(codelist_uids.get(submission_value) or "")
            elif submission_value:
                problems.append(f"codelist '{submission_value}' was not found")
    else:
        codelist_name = row.get("xmlcodelist", "")
        codelist_uid = codelist_uids.get(codelist_name)
        if codelist_uid:
            references_codelists.append(codelist_uid)
            values = row.get("xmlcodelistvalues", "")
            if values:
                available_terms = terms_for_codelist(codelist_uid)
                for raw_value in values.split("|"):
                    term_value = "UNKNOWN" if raw_value == "U" else raw_value
                    if term_value in available_terms:
                        references_terms.append(available_terms.get(term_value) or "")
                    else:
                        problems.append(
                            f"term '{term_value}' was not found in codelist "
                            f"'{codelist_name}'"
                        )
        elif codelist_name:
            problems.append(f"codelist '{codelist_name}' was not found")
    return references_codelists, references_terms, problems


def prepare_variables(
    parsed: ParsedCsv,
    definitions: Sequence[PropertyDefinition],
    context: ImportContext,
    dataset_uids: Collection[str],
    codelist_uids: CaselessMap,
    terms_for_codelist: Callable[[str], CaselessMap],
    *,
    dynamic_columns: Collection[str] | None = None,
    ignored_columns: Collection[str] = (),
) -> tuple[list[PreparedRow], list[ImportIssue]]:
    """Map variable CSV rows to API bodies (port of ``handle_dataset_variables``)."""
    collector = IssueCollector()
    prepared: list[PreparedRow] = []
    mapper = _build_mapper(
        parsed,
        definitions,
        dynamic_columns,
        ignored_columns,
        ENTITY_DATASET_VARIABLE,
        collector,
    )
    if mapper is None:
        return prepared, collector.issues()

    order_auto = "order" not in parsed.headers
    counters: dict[str, int] = defaultdict(int)
    seen: dict[tuple[str, str], int] = {}
    unknown_datasets: dict[str, int] = {}
    common = context.common_body_params()
    known_datasets = set(dataset_uids)

    for row, row_number in zip(parsed.rows, parsed.row_numbers, strict=True):
        row_by_header = dict(zip(parsed.headers, row, strict=True))
        try:
            body = mapper.map_row(row)
        except (ValueError, KeyError, AttributeError) as exc:
            collector.add(
                error_issue(
                    "row_mapping_failed",
                    str(exc),
                    ENTITY_DATASET_VARIABLE,
                    row=row_number,
                )
            )
            continue

        dataset_uid = body.get("dataset_uid")
        variable_uid = body.get("dataset_variable_uid")
        if not dataset_uid or not variable_uid:
            collector.add(
                error_issue(
                    "missing_key",
                    "Variable needs a value in both the table and column columns.",
                    ENTITY_DATASET_VARIABLE,
                    row=row_number,
                )
            )
            continue
        if dataset_uid not in known_datasets:
            unknown_datasets.setdefault(dataset_uid, row_number)
            continue
        key = (dataset_uid, variable_uid)
        if key in seen:
            collector.add(
                error_issue(
                    "duplicate_key",
                    f"Variable '{dataset_uid}.{variable_uid}' is repeated (first on "
                    f"line {seen[key]}).",
                    ENTITY_DATASET_VARIABLE,
                    row=row_number,
                )
            )
            continue
        seen[key] = row_number

        if order_auto:
            counters[dataset_uid] += 1
            body["order"] = counters[dataset_uid]

        codelists, terms, problems = parse_referenced_ct(
            row_by_header, codelist_uids, terms_for_codelist
        )
        for problem in problems:
            collector.add(
                warning_issue(
                    "unresolved_ct_reference",
                    f"{dataset_uid}.{variable_uid}: {problem}.",
                    ENTITY_DATASET_VARIABLE,
                    row=row_number,
                )
            )
        body["references_codelists"] = codelists
        body["references_terms"] = terms
        body.update(common)
        prepared.append(PreparedRow(body=body, row=row_number))

    for dataset_uid, first_row in unknown_datasets.items():
        collector.add(
            error_issue(
                "unknown_dataset",
                f"Variables reference dataset '{dataset_uid}', which is not in the "
                "datasets file.",
                ENTITY_DATASET_VARIABLE,
                row=first_row,
            )
        )
    return prepared, collector.issues()
