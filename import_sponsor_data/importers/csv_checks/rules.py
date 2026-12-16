"""The rules the CSV checks apply, each with a pointer to the code that enforces it.

A rule states a business rule (or an importer behaviour) that a CSV row can break.
`enforced_in` names the code that rejects, skips or silently changes such a row:
an API check for business rules, the importer for how it reads the files.
Each pointer carries a `marker`, a fragment of that code, and a test checks that
the fragment is still in the file, so a pointer cannot go stale unnoticed.

Paths are relative to the root of the monorepo.
"""

from dataclasses import dataclass
from enum import IntEnum
from pathlib import Path

API = "api/clinical_mdr_api"
IMPORTER = "import_sponsor_data/importers"


class Level(IntEnum):
    INFO = 1
    WARNING = 2
    ERROR = 3


@dataclass(frozen=True)
class Finding:
    level: Level
    rule: str
    path: Path
    line: int | None
    message: str

    def format(self) -> str:
        location = f"{self.path}:{self.line}" if self.line else str(self.path)
        return f"{location}: {self.level.name} [{self.rule}] {self.message}"


def finding(rule_id: str, path: Path, line: int | None, message: str) -> Finding:
    """A finding for a registered rule, at the rule's level."""
    return Finding(RULES_BY_ID[rule_id].level, rule_id, path, line, message)


@dataclass(frozen=True)
class Pointer:
    path: str
    symbol: str
    marker: str

    def format(self) -> str:
        return f"{self.path} ({self.symbol})"


@dataclass(frozen=True)
class Rule:
    id: str
    level: Level
    rule: str
    enforced_in: tuple[Pointer, ...]
    tests: tuple[Pointer, ...] = ()


# API code
CODELIST_CREATE_INPUT = Pointer(
    f"{API}/models/controlled_terminologies/ct_codelist.py",
    "CTCodelistCreateInput",
    "class CTCodelistCreateInput",
)
CODELIST_CATALOGUE_EXISTS = Pointer(
    f"{API}/domains/controlled_terminologies/ct_codelist_attributes.py",
    "CTCodelistAttributesVO.from_input_values",
    "Catalogue with Name '{catalogue_name}' doesn't exist.",
)
CODELIST_SUBMVAL_UNIQUE = Pointer(
    f"{API}/domains/controlled_terminologies/ct_codelist_attributes.py",
    "CTCodelistAttributesVO.from_input_values",
    "codelist_exists_by_submission_value_callback(submission_value)",
)
CODELIST_ATTRIBUTES_NAME_UNIQUE = Pointer(
    f"{API}/domains/controlled_terminologies/ct_codelist_attributes.py",
    "CTCodelistAttributesVO.from_input_values",
    "name and codelist_exists_by_name_callback(name)",
)
CODELIST_NAME_UNIQUE = Pointer(
    f"{API}/domains/controlled_terminologies/ct_codelist_name.py",
    "CTCodelistNameVO.from_input_values",
    "name and codelist_exists_by_name_callback(name)",
)
CODELIST_TERM_INPUT_SUBMVAL = Pointer(
    f"{API}/models/controlled_terminologies/ct_codelist.py",
    "CTCodelistTermInput.submission_value",
    "submission_value: Annotated[str, Field(min_length=1)]",
)
CODELIST_TERM_INPUT_ORDER = Pointer(
    f"{API}/models/controlled_terminologies/ct_codelist.py",
    "CTCodelistTermInput.order",
    "Field(gt=0, lt=settings.max_int_neo4j)",
)
TERM_CREATE_INPUT_NAME = Pointer(
    f"{API}/models/controlled_terminologies/ct_term.py",
    "CTTermCreateInput.sponsor_preferred_name",
    "sponsor_preferred_name: Annotated[str, Field(min_length=1)]",
)
TERM_SENTENCE_CASE = Pointer(
    f"{API}/domains/controlled_terminologies/ct_term_name.py",
    "CTTermNameVO.validate",
    "isn't an independent case version of",
)
ADD_TERM_ORDINAL = Pointer(
    f"{API}/services/controlled_terminologies/ct_codelist.py",
    "CTCodelistService.add_term",
    "is not ordinal, therefore term ordinal value should be None",
)
ADD_TERM_SHARED_SUBMVAL = Pointer(
    f"{API}/services/controlled_terminologies/ct_codelist.py",
    "CTCodelistService.add_term",
    "except for a paired codelist or ",
)
ADD_TERM_DUPLICATE_SUBMVAL = Pointer(
    f"{API}/domain_repositories/controlled_terminologies/ct_codelist_generic_repository.py",
    "CTCodelistGenericRepository.add_term",
    "already has a Term with submission value",
)
ADD_TERM_DUPLICATE_NAME = Pointer(
    f"{API}/domain_repositories/controlled_terminologies/ct_codelist_generic_repository.py",
    "CTCodelistGenericRepository.add_term",
    "already has a Term with name",
)

# API tests
SHARING_TERMS_TESTS = Pointer(
    f"{API}/tests/integration/api/controlled_terminologies/test_codelists_sharing_terms.py",
    "test_codelists_sharing_terms",
    "except for a paired codelist or a different catalogue",
)
DUPLICATE_SUBMVAL_TESTS = Pointer(
    f"{API}/tests/integration/api/controlled_terminologies/test_codelists_sharing_terms.py",
    "test_codelists_sharing_terms",
    "already has a Term with submission value",
)
SENTENCE_CASE_TESTS = Pointer(
    f"{API}/tests/integration/api/old/test_ct_term_name_negative.py",
    "test_ct_term_name_negative",
    "isn't an independent case version of",
)

# Importer code
IMPORTER_OPEN_FILE = Pointer(
    f"{IMPORTER}/utils/importer.py", "open_file", 'errors="ignore"'
)
IMPORTER_TERM_CODELISTS = Pointer(
    f"{IMPORTER}/utils/importer.py",
    "BaseImporter.import_codelist_terms",
    'row["CODELIST_SUBMVAL"].split("|")',
)
IMPORTER_CODELIST_NOT_FOUND = Pointer(
    f"{IMPORTER}/utils/importer.py",
    "BaseImporter.import_codelist_terms",
    "Codelist submission value '%s' not found, skipping.",
)
IMPORTER_ORDINAL_COUNT = Pointer(
    f"{IMPORTER}/utils/importer.py",
    "BaseImporter.import_codelist_terms",
    "ORDINAL must have one value or one per codelist",
)
IMPORTER_ORDINAL_FLOAT = Pointer(
    f"{IMPORTER}/utils/importer.py",
    "BaseImporter.import_codelist_terms",
    "float(ordinal_value)",
)
IMPORTER_PARENT_SPLIT = Pointer(
    f"{IMPORTER}/utils/importer.py",
    "BaseImporter.import_codelist_terms",
    'parent_term.split(":")',
)
IMPORTER_PARENT_TYPE = Pointer(
    f"{IMPORTER}/utils/importer.py",
    "BaseImporter.process_simple_term_migration",
    "Unknown relationship type",
)
IMPORTER_USE_EXISTING_SPLIT = Pointer(
    f"{IMPORTER}/utils/importer.py",
    "BaseImporter.import_codelist_terms",
    "use_existing_cl_term.split(",
)
IMPORTER_USE_EXISTING_BOTH_PARTS = Pointer(
    f"{IMPORTER}/utils/importer.py",
    "BaseImporter.process_simple_term_migration",
    'and data["term"]["existing_term_submval"]',
)
IMPORTER_USE_EXISTING_NOT_FOUND = Pointer(
    f"{IMPORTER}/utils/importer.py",
    "BaseImporter.process_simple_term_migration",
    "Could not find term with submission value",
)
IMPORTER_ROWS_CONCURRENT = Pointer(
    f"{IMPORTER}/utils/importer.py",
    "BaseImporter.import_codelist_terms",
    "process_simple_term_migration(data=data, session=session)",
)
IMPORTER_ROW_SKIPPED = Pointer(
    f"{IMPORTER}/utils/importer.py",
    "BaseImporter.import_codelist_terms",
    "Row does not have a concept id or definition",
)
IMPORTER_ORDER_INT = Pointer(
    f"{IMPORTER}/utils/importer.py",
    "BaseImporter.process_simple_term_migration",
    'int(codelist.get("order", 0))',
)
IMPORTER_CODELIST_TBD = Pointer(
    f"{IMPORTER}/run_import_standardcodelistterms1.py",
    "StandardCodelistTerms1.handle_codelist_definitions",
    'or "TBD"',
)
IMPORTER_CODELIST_BOOLEAN = Pointer(
    f"{IMPORTER}/run_import_standardcodelistterms1.py",
    "StandardCodelistTerms1.handle_codelist_definitions",
    "Defaulting to False",
)
IMPORTER_CODELIST_PAIRING = Pointer(
    f"{IMPORTER}/run_import_standardcodelistterms1.py",
    "StandardCodelistTerms1.pair_codelists",
    'f"/ct/codelists/{names_uid}/paired"',
)


RULES = (
    # Files
    Rule(
        "CSV-ENCODING",
        Level.WARNING,
        "Files are UTF-8. The importer drops bytes it cannot decode.",
        (IMPORTER_OPEN_FILE,),
    ),
    Rule(
        "CSV-CHARACTERS",
        Level.ERROR,
        "Files have no invisible or garbled characters: control characters other than tab and line breaks, "
        "byte order marks, zero-width and direction marks, spaces other than the plain space, line separators, "
        "private-use or unassigned code points, or U+FFFD. The importer keeps them, so they break exact matching "
        "of names and submission values, and a byte order mark hides the first column name.",
        (IMPORTER_OPEN_FILE, IMPORTER_TERM_CODELISTS),
    ),
    # Codelist definitions
    Rule(
        "CL-REQUIRED",
        Level.ERROR,
        "A codelist has a library, an existing catalogue, a name and a submission value.",
        (CODELIST_CREATE_INPUT, CODELIST_CATALOGUE_EXISTS),
    ),
    Rule(
        "CL-TBD",
        Level.WARNING,
        "A codelist has a preferred term and a definition. The importer sends 'TBD' for an empty one.",
        (IMPORTER_CODELIST_TBD,),
    ),
    Rule(
        "CL-BOOLEAN",
        Level.WARNING,
        "extensible, template_parameter and ordinal are Y or N. The importer uses N for anything else.",
        (IMPORTER_CODELIST_BOOLEAN,),
    ),
    Rule(
        "CL-DUPLICATE-SUBMVAL",
        Level.ERROR,
        "Codelist submission values are unique across all libraries.",
        (CODELIST_SUBMVAL_UNIQUE,),
    ),
    Rule(
        "CL-DUPLICATE-NAME",
        Level.ERROR,
        "Codelist names are unique across all libraries. The importer uses new_codelist_name as both the attributes name and the sponsor preferred name.",
        (CODELIST_ATTRIBUTES_NAME_UNIQUE, CODELIST_NAME_UNIQUE),
    ),
    Rule(
        "CL-PAIR-UNKNOWN",
        Level.WARNING,
        "A paired codes codelist exists by the time the importer pairs the codelists, otherwise the names codelist stays unpaired.",
        (IMPORTER_CODELIST_PAIRING,),
    ),
    # Codelist terms, one row at a time
    Rule(
        "TM-CODELIST-SPACES",
        Level.ERROR,
        "Codelists in CODELIST_SUBMVAL are separated by '|' with no spaces around them.",
        (IMPORTER_TERM_CODELISTS,),
    ),
    Rule(
        "TM-CODELIST-EMPTY",
        Level.WARNING,
        "CODELIST_SUBMVAL has no empty entries. The importer skips them.",
        (IMPORTER_CODELIST_NOT_FOUND,),
    ),
    Rule(
        "TM-CODELIST-NOT-SPONSOR",
        Level.INFO,
        "A codelist that is not in the sponsor codelist definitions must already exist in the database, otherwise the importer skips the row for it.",
        (IMPORTER_CODELIST_NOT_FOUND,),
    ),
    Rule(
        "TM-ORDINAL-COUNT",
        Level.ERROR,
        "ORDINAL has one value, or one per codelist in CODELIST_SUBMVAL. The importer skips the row otherwise.",
        (IMPORTER_ORDINAL_COUNT,),
    ),
    Rule(
        "TM-ORDINAL-NUMBER",
        Level.ERROR,
        "ORDINAL values are numbers. The importer stops with an error on the file otherwise.",
        (IMPORTER_ORDINAL_FLOAT,),
    ),
    Rule(
        "TM-ORDINAL-NOT-ORDINAL",
        Level.ERROR,
        "Only a term in an ordinal codelist has an ORDINAL value.",
        (ADD_TERM_ORDINAL,),
    ),
    Rule(
        "TM-PARENT-FORMAT",
        Level.ERROR,
        "Each parent is CODELIST:TERM:TYPE. The importer stops with an error on the file otherwise.",
        (IMPORTER_PARENT_SPLIT,),
    ),
    Rule(
        "TM-PARENT-TYPE",
        Level.WARNING,
        "A parent's type is type, subtype or specialization. The importer skips other parents.",
        (IMPORTER_PARENT_TYPE,),
    ),
    Rule(
        "TM-USE-EXISTING-FORMAT",
        Level.ERROR,
        "USE_EXISTING_CL_TERM is CODELIST:TERM. The importer stops with an error on the file otherwise.",
        (IMPORTER_USE_EXISTING_SPLIT,),
    ),
    Rule(
        "TM-USE-EXISTING-EMPTY",
        Level.WARNING,
        "Both parts of USE_EXISTING_CL_TERM are filled in. The importer creates a new term otherwise.",
        (IMPORTER_USE_EXISTING_BOTH_PARTS,),
    ),
    Rule(
        "TM-SKIPPED",
        Level.WARNING,
        "A term row has a CONCEPT_ID or a DEFINITION. The importer skips it otherwise.",
        (IMPORTER_ROW_SKIPPED,),
    ),
    Rule(
        "TM-REQUIRED-SUBMVAL",
        Level.ERROR,
        "A term added to a codelist has a submission value.",
        (CODELIST_TERM_INPUT_SUBMVAL,),
    ),
    Rule(
        "TM-REQUIRED-NAME",
        Level.ERROR,
        "A new Sponsor term has a name.",
        (TERM_CREATE_INPUT_NAME,),
    ),
    Rule(
        "TM-SENTENCE-CASE",
        Level.ERROR,
        "A term's sentence-case name is its name in another letter case. The API does not check this on create, but rejects every later edit of the names.",
        (TERM_SENTENCE_CASE,),
        (SENTENCE_CASE_TESTS,),
    ),
    Rule(
        "TM-ORDER-NOT-INTEGER",
        Level.WARNING,
        "ORDER is a whole number. The importer adds the term without an order otherwise, so it sorts last.",
        (IMPORTER_ORDER_INT,),
    ),
    Rule(
        "TM-ORDER-NOT-POSITIVE",
        Level.ERROR,
        "ORDER is above 0.",
        (CODELIST_TERM_INPUT_ORDER,),
    ),
    # Codelist terms, across rows and files
    Rule(
        "TM-USE-EXISTING-UNKNOWN",
        Level.ERROR,
        "USE_EXISTING_CL_TERM refers to a term in a sponsor codelist that some row adds. The importer skips the row otherwise.",
        (IMPORTER_USE_EXISTING_NOT_FOUND,),
    ),
    Rule(
        "TM-USE-EXISTING-SAME-FILE",
        Level.WARNING,
        "USE_EXISTING_CL_TERM refers to a row in another file. The importer processes the rows of one file concurrently, so the referenced term may not exist yet.",
        (IMPORTER_ROWS_CONCURRENT,),
    ),
    Rule(
        "TM-DUPLICATE-SUBMVAL",
        Level.ERROR,
        "A submission value is used once per codelist. The importer also matches submission values case-insensitively.",
        (ADD_TERM_DUPLICATE_SUBMVAL,),
        (DUPLICATE_SUBMVAL_TESTS,),
    ),
    Rule(
        "TM-DUPLICATE-NAME",
        Level.ERROR,
        "A term name is used once per codelist.",
        (ADD_TERM_DUPLICATE_NAME,),
    ),
    Rule(
        "TM-SHARED-SUBMVAL",
        Level.ERROR,
        "A Sponsor term in several codelists keeps one submission value, except in a paired codelist or in a codelist of another catalogue.",
        (ADD_TERM_SHARED_SUBMVAL,),
        (SHARING_TERMS_TESTS,),
    ),
    Rule(
        "TM-SHARED-SUBMVAL-UNVERIFIED",
        Level.WARNING,
        "As TM-SHARED-SUBMVAL, for a codelist outside the sponsor codelist definitions, whose catalogue and pairing cannot be checked from the files.",
        (ADD_TERM_SHARED_SUBMVAL,),
        (SHARING_TERMS_TESTS,),
    ),
    Rule(
        "TM-RELIES-ON-PAIRING",
        Level.INFO,
        "A term that has another submission value in a paired codelist is accepted only when the pairing exists in the database before the term is added.",
        (ADD_TERM_SHARED_SUBMVAL, IMPORTER_CODELIST_PAIRING),
        (SHARING_TERMS_TESTS,),
    ),
)

RULES_BY_ID = {rule.id: rule for rule in RULES}


def format_rules() -> str:
    lines = []
    for rule in RULES:
        lines.append(f"{rule.id} ({rule.level.name.lower()})")
        lines.append(f"    {rule.rule}")
        for pointer in rule.enforced_in:
            lines.append(f"    enforced in: {pointer.format()}")
        for pointer in rule.tests:
            lines.append(f"    tested in:   {pointer.format()}")
    return "\n".join(lines)
