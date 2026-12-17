"""Check sponsor codelist definitions and codelist terms against the API's business rules.

The checks read the CSV files only. Rules that depend on what is already in the
database (CDISC submission values, terms left behind by earlier imports) are out of reach,
so a clean result means the files agree with each other, not that the import cannot fail.
The rules, and where each is enforced, are listed in importers/csv_checks/rules.py.
"""

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass

from importers.csv_checks.core import CsvFile, Row
from importers.csv_checks.rules import Finding, finding
from importers.functions.parsers import map_boolean

DEFINITION_COLUMNS = frozenset(
    {"submission_value", "new_codelist_name", "codes_submission_value"}
)
# epoch_order.csv has CODELIST_SUBMVAL and TERM_SUBMVAL too, but only orders existing terms.
TERM_COLUMNS = frozenset({"CODELIST_SUBMVAL", "TERM_SUBMVAL", "SPONSOR_NAME"})

REQUIRED_DEFINITION_COLUMNS = (
    "library",
    "catalogue",
    "new_codelist_name",
    "submission_value",
)
TBD_DEFINITION_COLUMNS = ("preferred_term", "definition")
BOOLEAN_DEFINITION_COLUMNS = ("extensible", "template_parameter", "ordinal")

PARENT_COLUMN = "PARENT_CODELIST_SUBMVAL__TERM_SUBMVAL__TYPE"
PARENT_TYPES = ("type", "subtype", "specialization")


@dataclass(frozen=True)
class Codelist:
    row: Row
    submission_value: str
    name: str
    catalogue: str
    paired_with: str
    is_ordinal: bool


@dataclass(frozen=True)
class TermRow:
    row: Row
    codelists: tuple[str, ...]
    use_existing: tuple[str, str] | None

    @property
    def submission_value(self) -> str:
        return self.row.get("TERM_SUBMVAL")

    @property
    def name(self) -> str:
        return self.row.get("SPONSOR_NAME")

    @property
    def is_cdisc(self) -> bool:
        # The importer looks up a row with a CONCEPT_ID as an existing CDISC term,
        # even when USE_EXISTING_CL_TERM is also filled in.
        return bool(self.row.get("CONCEPT_ID"))

    @property
    def is_new_sponsor_term(self) -> bool:
        return not self.is_cdisc and self.use_existing is None


@dataclass(frozen=True)
class Membership:
    """A term row's entry in one of its codelists."""

    term: TermRow
    codelist: str

    @property
    def submission_value(self) -> str:
        return self.term.submission_value


class Report:
    def __init__(self) -> None:
        self.findings: list[Finding] = []

    def add(self, rule_id: str, row: Row, message: str) -> None:
        self.findings.append(finding(rule_id, row.path, row.line, message))


def is_definitions_file(csv_file: CsvFile) -> bool:
    return DEFINITION_COLUMNS <= set(csv_file.header)


def is_terms_file(csv_file: CsvFile) -> bool:
    return TERM_COLUMNS <= set(csv_file.header)


def check_codelists_and_terms(files: Iterable[CsvFile]) -> list[Finding]:
    files = list(files)
    definitions = [f for f in files if is_definitions_file(f)]
    terms = [f for f in files if is_terms_file(f)]
    report = Report()
    codelists = check_definitions(definitions, report)
    check_terms(terms, codelists, report)
    return report.findings


# ---------------------------------------------------------------------------
# Codelist definitions
# ---------------------------------------------------------------------------


def check_definitions(files: list[CsvFile], report: Report) -> dict[str, Codelist]:
    codelists: dict[str, Codelist] = {}
    by_name: dict[str, Codelist] = {}
    for csv_file in files:
        for row in csv_file.rows:
            codelist = _check_definition_row(row, report)
            if codelist is None:
                continue
            if codelist.submission_value in codelists:
                first = codelists[codelist.submission_value]
                report.add(
                    "CL-DUPLICATE-SUBMVAL",
                    row,
                    f"Codelist submission value '{codelist.submission_value}' is already defined at {first.row.location}. The API rejects the second codelist.",
                )
                continue
            if codelist.name in by_name:
                first = by_name[codelist.name]
                report.add(
                    "CL-DUPLICATE-NAME",
                    row,
                    f"Codelist name '{codelist.name}' is already used by '{first.submission_value}' at {first.row.location}. The API rejects the second codelist.",
                )
                continue
            codelists[codelist.submission_value] = codelist
            by_name[codelist.name] = codelist

    for codelist in codelists.values():
        partner = codelist.paired_with
        if partner and partner not in codelists:
            report.add(
                "CL-PAIR-UNKNOWN",
                codelist.row,
                f"Paired codes codelist '{partner}' is not in the sponsor codelist definitions. Unless it already exists in the database, '{codelist.submission_value}' stays unpaired.",
            )
    return codelists


def _check_definition_row(row: Row, report: Report) -> Codelist | None:
    missing = [column for column in REQUIRED_DEFINITION_COLUMNS if not row.get(column)]
    if missing:
        report.add(
            "CL-REQUIRED",
            row,
            f"Empty {', '.join(missing)}. The API rejects a codelist without it.",
        )
        return None
    for column in TBD_DEFINITION_COLUMNS:
        if not row.get(column):
            report.add(
                "CL-TBD", row, f"Empty {column}. The importer sends 'TBD' instead."
            )
    flags = {}
    for column in BOOLEAN_DEFINITION_COLUMNS:
        try:
            flags[column] = map_boolean(row.get(column), raise_exception=True)
        except ValueError:
            flags[column] = False
            report.add(
                "CL-BOOLEAN",
                row,
                f"{column} '{row.get(column)}' is not Y or N. The importer uses N.",
            )
    return Codelist(
        row=row,
        submission_value=row.get("submission_value"),
        name=row.get("new_codelist_name"),
        catalogue=row.get("catalogue"),
        paired_with=row.get("codes_submission_value"),
        is_ordinal=flags["ordinal"],
    )


# ---------------------------------------------------------------------------
# Codelist terms
# ---------------------------------------------------------------------------


def check_terms(
    files: list[CsvFile], codelists: dict[str, Codelist], report: Report
) -> None:
    terms = []
    for csv_file in files:
        for row in csv_file.rows:
            term = _check_term_row(row, codelists, report)
            if term is not None:
                terms.append(term)

    _report_unknown_codelists(terms, codelists, report)
    memberships = [
        Membership(term, codelist)
        for term in terms
        for codelist in term.codelists
        if codelist and term.submission_value
    ]
    resolver = _OriginResolver(terms)
    _check_existing_term_references(terms, codelists, resolver, report)
    _check_duplicates_in_codelists(memberships, resolver, report)
    _check_shared_submission_values(memberships, codelists, resolver, report)


def _check_term_row(
    row: Row, codelists: dict[str, Codelist], report: Report
) -> TermRow | None:
    """Check one row on its own. Returns None for rows the importer skips or stops on."""
    codelist_submvals = row.get("CODELIST_SUBMVAL").split("|")
    usable = True

    for submval in codelist_submvals:
        if submval != submval.strip():
            report.add(
                "TM-CODELIST-SPACES",
                row,
                f"Codelist '{submval}' has spaces around it. The importer looks it up with the spaces and does not find it.",
            )

    ordinal_values = [value.strip() for value in row.get("ORDINAL").split("|")]
    if len(ordinal_values) not in (1, len(codelist_submvals)):
        report.add(
            "TM-ORDINAL-COUNT",
            row,
            f"ORDINAL has {len(ordinal_values)} values for {len(codelist_submvals)} codelists. Give one value, or one per codelist. The importer skips this row.",
        )
        return None
    for index, submval in enumerate(codelist_submvals):
        value = ordinal_values[index if len(ordinal_values) > 1 else 0]
        if not value:
            continue
        try:
            float(value)
        except ValueError:
            report.add(
                "TM-ORDINAL-NUMBER",
                row,
                f"ORDINAL '{value}' is not a number. The importer stops with an error on this file.",
            )
            usable = False
            continue
        if submval in codelists and not codelists[submval].is_ordinal:
            report.add(
                "TM-ORDINAL-NOT-ORDINAL",
                row,
                f"Codelist '{submval}' is not ordinal, so the API rejects the ORDINAL value '{value}'.",
            )

    for parent in row.get(PARENT_COLUMN).split("|"):
        if not parent.strip():
            continue
        parts = parent.split(":")
        if len(parts) != 3:
            report.add(
                "TM-PARENT-FORMAT",
                row,
                f"Parent '{parent}' is not CODELIST:TERM:TYPE. The importer stops with an error on this file.",
            )
            usable = False
        elif parts[2].strip().lower() not in PARENT_TYPES:
            report.add(
                "TM-PARENT-TYPE",
                row,
                f"Parent type '{parts[2].strip()}' is not one of {', '.join(PARENT_TYPES)}. The importer skips this parent.",
            )

    use_existing = None
    reference = row.get("USE_EXISTING_CL_TERM")
    if reference:
        parts = reference.split(":")
        if len(parts) != 2:
            report.add(
                "TM-USE-EXISTING-FORMAT",
                row,
                f"USE_EXISTING_CL_TERM '{reference}' is not CODELIST:TERM. The importer stops with an error on this file.",
            )
            usable = False
        elif all(parts):
            use_existing = (parts[0], parts[1])
        else:
            report.add(
                "TM-USE-EXISTING-EMPTY",
                row,
                f"USE_EXISTING_CL_TERM '{reference}' has an empty part. The importer ignores it and creates a new term.",
            )

    if not row.get("CONCEPT_ID") and not row.get("DEFINITION"):
        report.add(
            "TM-SKIPPED",
            row,
            "Row has neither CONCEPT_ID nor DEFINITION. The importer skips it.",
        )
        return None

    term = TermRow(row, tuple(codelist_submvals), use_existing)
    if not term.submission_value:
        report.add(
            "TM-REQUIRED-SUBMVAL",
            row,
            "Empty TERM_SUBMVAL. The API rejects adding a term to a codelist without a submission value.",
        )
    if term.is_new_sponsor_term:
        _check_new_term_names(term, report)
    _check_order(row, report)
    return term if usable else None


def _check_new_term_names(term: TermRow, report: Report) -> None:
    name = term.name
    sentence_case = term.row.get("SPONSOR_NAME_SENTENCE_CASE")
    if not name:
        report.add(
            "TM-REQUIRED-NAME",
            term.row,
            "Empty SPONSOR_NAME. The API rejects creating a term without a name.",
        )
    elif sentence_case and sentence_case.lower() != name.lower():
        report.add(
            "TM-SENTENCE-CASE",
            term.row,
            f"SPONSOR_NAME_SENTENCE_CASE '{sentence_case}' is not SPONSOR_NAME '{name}' in another letter case. "
            "The API accepts it when the term is created, but rejects every later edit of the term's names, including the importer's update on a re-run.",
        )


def _check_order(row: Row, report: Report) -> None:
    order = row.get("ORDER")
    if not order:
        return
    try:
        value = int(order)
    except ValueError:
        report.add(
            "TM-ORDER-NOT-INTEGER",
            row,
            f"ORDER '{order}' is not a whole number. The importer adds the term without an order, so it sorts last.",
        )
        return
    if value <= 0:
        report.add(
            "TM-ORDER-NOT-POSITIVE",
            row,
            f"ORDER {value} is not above 0. The API rejects adding the term to the codelist.",
        )


def _report_unknown_codelists(
    terms: list[TermRow], codelists: dict[str, Codelist], report: Report
) -> None:
    unknown: dict[tuple, list[TermRow]] = defaultdict(list)
    for term in terms:
        for submval in term.codelists:
            if submval not in codelists:
                unknown[(term.row.path, submval)].append(term)
    for (_, submval), rows in unknown.items():
        first = rows[0].row
        if not submval:
            report.add(
                "TM-CODELIST-EMPTY",
                first,
                f"{len(rows)} row(s) have an empty codelist in CODELIST_SUBMVAL. The importer skips those entries.",
            )
        else:
            report.add(
                "TM-CODELIST-NOT-SPONSOR",
                first,
                f"{len(rows)} row(s) add terms to codelist '{submval}', which is not in the sponsor codelist definitions. "
                "It must already exist in the database (for example from CDISC CT), or the importer skips these rows.",
            )


class _OriginResolver:
    """Follow USE_EXISTING_CL_TERM references to the row that creates or names the term."""

    def __init__(self, terms: list[TermRow]) -> None:
        self.by_codelist_and_submval: dict[tuple[str, str], TermRow] = {}
        for term in terms:
            for submval in term.codelists:
                self.by_codelist_and_submval.setdefault(
                    (submval, term.submission_value), term
                )

    def referenced(self, term: TermRow) -> TermRow | None:
        if term.use_existing is None:
            return None
        return self.by_codelist_and_submval.get(term.use_existing)

    def origin(self, term: TermRow) -> TermRow | None:
        """The row that defines the term, or None when it lies outside the CSV files."""
        seen = set()
        while not term.is_cdisc and term.use_existing is not None:
            if id(term) in seen:
                return None
            seen.add(id(term))
            referenced = self.referenced(term)
            if referenced is None:
                return None
            term = referenced
        return term

    def identity(self, term: TermRow) -> tuple | None:
        """What the importer would treat as the same Sponsor term, or None for CDISC and unresolved terms."""
        origin = self.origin(term)
        if origin is None or origin.is_cdisc:
            return None
        # A new Sponsor term reuses any Sponsor term with the same name and definition.
        return (origin.name, origin.row.get("DEFINITION"))


def _check_existing_term_references(
    terms: list[TermRow],
    codelists: dict[str, Codelist],
    resolver: _OriginResolver,
    report: Report,
) -> None:
    for term in terms:
        if term.is_cdisc or term.use_existing is None:
            continue
        codelist, submval = term.use_existing
        if codelist not in codelists:
            continue  # A CDISC codelist; its terms are not in these files.
        referenced = resolver.referenced(term)
        if referenced is None:
            report.add(
                "TM-USE-EXISTING-UNKNOWN",
                term.row,
                f"No row adds a term with submission value '{submval}' to codelist '{codelist}'. The importer skips this row.",
            )
        elif referenced.row.path == term.row.path:
            report.add(
                "TM-USE-EXISTING-SAME-FILE",
                term.row,
                f"USE_EXISTING_CL_TERM refers to {referenced.row.location} in the same file. "
                "The importer processes the rows of a file concurrently, so the referenced term may not exist yet and the row can be skipped.",
            )


def _check_duplicates_in_codelists(
    memberships: list[Membership], resolver: _OriginResolver, report: Report
) -> None:
    by_codelist: dict[str, list[Membership]] = defaultdict(list)
    for membership in memberships:
        by_codelist[membership.codelist].append(membership)

    for codelist, entries in by_codelist.items():
        by_submval: dict[str, Membership] = {}
        by_name: dict[str, Membership] = {}
        for entry in entries:
            key = entry.submission_value.lower()
            if key in by_submval:
                first = by_submval[key]
                report.add(
                    "TM-DUPLICATE-SUBMVAL",
                    entry.term.row,
                    f"Codelist '{codelist}' already gets submission value '{first.submission_value}' at {first.term.row.location}. "
                    "The API allows a submission value once per codelist, and the importer matches submission values case-insensitively.",
                )
                continue
            by_submval[key] = entry

            origin = resolver.origin(entry.term)
            name = origin.name if origin is not None and not origin.is_cdisc else ""
            if not name:
                continue
            if name in by_name:
                first = by_name[name]
                report.add(
                    "TM-DUPLICATE-NAME",
                    entry.term.row,
                    f"Codelist '{codelist}' already gets a term named '{name}' at {first.term.row.location}. The API allows a term name once per codelist.",
                )
                continue
            by_name[name] = entry


def _check_shared_submission_values(
    memberships: list[Membership],
    codelists: dict[str, Codelist],
    resolver: _OriginResolver,
    report: Report,
) -> None:
    """A Sponsor term keeps one submission value, except in a paired codelist or a codelist in another catalogue."""
    by_identity: dict[tuple, list[Membership]] = defaultdict(list)
    for membership in memberships:
        identity = resolver.identity(membership.term)
        if identity is not None:
            by_identity[identity].append(membership)

    relying_on_pairing: dict[tuple[str, str], list[Membership]] = defaultdict(list)
    for (name, _), entries in by_identity.items():
        if len({entry.submission_value for entry in entries}) < 2:
            continue
        for index, later in enumerate(entries):
            for earlier in entries[:index]:
                if (
                    earlier.submission_value == later.submission_value
                    or earlier.codelist == later.codelist
                ):
                    continue
                pair = _paired(earlier.codelist, later.codelist, codelists)
                if pair is not None:
                    relying_on_pairing[pair].append(later)
                    continue
                first = codelists.get(earlier.codelist)
                second = codelists.get(later.codelist)
                how = (
                    "through USE_EXISTING_CL_TERM"
                    if later.term.use_existing
                    else "because it has the same name and definition"
                )
                conflict = (
                    f"Term '{name}' gets submission value '{later.submission_value}' in codelist '{later.codelist}', "
                    f"but '{earlier.submission_value}' in codelist '{earlier.codelist}' at {earlier.term.row.location} (the importer reuses the term {how})."
                )
                if first is None or second is None:
                    report.add(
                        "TM-SHARED-SUBMVAL-UNVERIFIED",
                        later.term.row,
                        f"{conflict} One of the codelists is not in the sponsor codelist definitions, so its catalogue and pairing cannot be checked. "
                        "The API rejects the second submission value unless the codelists are paired or in different catalogues.",
                    )
                    break
                if first.catalogue != second.catalogue:
                    continue
                report.add(
                    "TM-SHARED-SUBMVAL",
                    later.term.row,
                    f"{conflict} Both codelists are in catalogue '{first.catalogue}' and are not paired, so the API rejects whichever is added second. "
                    "Reuse one submission value, or pair the codelists.",
                )
                break

    for (names_codelist, codes_codelist), entries in relying_on_pairing.items():
        report.add(
            "TM-RELIES-ON-PAIRING",
            entries[0].term.row,
            f"{len(entries)} term(s) in '{names_codelist}' reuse a term from '{codes_codelist}' with a different submission value. "
            f"The API allows this only because the codelists are paired, so '{names_codelist}' must be paired with '{codes_codelist}' in the database before these terms are imported.",
        )


def _paired(
    first: str, second: str, codelists: dict[str, Codelist]
) -> tuple[str, str] | None:
    """(names codelist, codes codelist) when the two codelists are paired, else None."""
    for names, codes in ((first, second), (second, first)):
        if names in codelists and codelists[names].paired_with == codes:
            return names, codes
    return None
