"""Reading sponsor data CSV files for the checks."""

import csv
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from importers.csv_checks.rules import Finding, finding

BOM = chr(0xFEFF)  # byte order mark
REPLACEMENT_CHARACTER = chr(0xFFFD)  # what a failed decoding leaves behind
# Invisible or garbled characters, by Unicode category: control characters,
# format characters (byte order mark, zero-width and direction marks, soft
# hyphen), separators other than the plain space, private use and unassigned.
# Printable text such as curly quotes, dashes and accented letters is fine.
SUSPICIOUS_CATEGORIES = frozenset({"Cc", "Cf", "Zs", "Zl", "Zp", "Co", "Cn"})
ALLOWED_CHARACTERS = frozenset("\t\n\r ")


@dataclass(frozen=True)
class Row:
    """One CSV record, with values stripped the way the API strips its inputs."""

    path: Path
    line: int
    values: dict[str, str]

    def get(self, column: str) -> str:
        return self.values.get(column, "")

    @property
    def location(self) -> str:
        return f"{self.path}:{self.line}"


@dataclass(frozen=True)
class CsvFile:
    path: Path
    header: tuple[str, ...]
    rows: tuple[Row, ...]
    # Encoding and character problems, found while reading the file.
    read_findings: tuple[Finding, ...] = ()


def discover_csv_files(paths: list[Path]) -> list[Path]:
    found = []
    for path in paths:
        if path.is_dir():
            found.extend(sorted(path.rglob("*.csv")))
        else:
            found.append(path)
    return found


def is_suspicious(character: str) -> bool:
    if character in ALLOWED_CHARACTERS:
        return False
    return (
        character == REPLACEMENT_CHARACTER
        or unicodedata.category(character) in SUSPICIOUS_CATEGORIES
    )


def describe_character(character: str) -> str:
    name = unicodedata.name(character, "control character").lower()
    return f"U+{ord(character):04X} ({name})"


def find_suspicious_characters(path: Path, text: str) -> list[Finding]:
    """One finding per line that has invisible or garbled characters."""
    findings = []
    if text.startswith(BOM):
        findings.append(
            finding(
                "CSV-CHARACTERS",
                path,
                1,
                "File starts with a byte order mark (U+FEFF). The importer reads the first column name with the mark attached and cannot find that column.",
            )
        )
        text = text[len(BOM) :]
    # Split on newlines only, so the numbers match the lines an editor shows.
    for number, line in enumerate(text.split("\n"), start=1):
        found = [
            index for index, character in enumerate(line) if is_suspicious(character)
        ]
        if not found:
            continue
        characters = sorted({line[index] for index in found})
        first = found[0]
        context = line[max(0, first - 20) : first + 20]
        findings.append(
            finding(
                "CSV-CHARACTERS",
                path,
                number,
                f"Line contains {', '.join(describe_character(c) for c in characters)}, first at column {first + 1}, near {context!r}. "
                "These characters are invisible or garbled, and break exact matching of names and submission values.",
            )
        )
    return findings


def read_csv_file(path: Path) -> CsvFile:
    """Read a CSV the way the importer does (utf-8, errors ignored) and report encoding and character problems."""
    findings = []
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as error:
        text = raw.decode("utf-8", errors="ignore")
        findings.append(
            finding(
                "CSV-ENCODING",
                path,
                None,
                f"File is not valid UTF-8 ({error.reason} at byte {error.start}). The importer drops the bytes it cannot decode.",
            )
        )
    findings.extend(find_suspicious_characters(path, text))
    if text.startswith(BOM):
        text = text[len(BOM) :]

    reader = csv.reader(text.splitlines(keepends=True))
    header = tuple(column.strip() for column in next(reader, []))
    rows = []
    start_line = reader.line_num + 1
    for record in reader:
        if any(value.strip() for value in record):
            values = {column: value.strip() for column, value in zip(header, record)}
            rows.append(Row(path, start_line, values))
        start_line = reader.line_num + 1
    return CsvFile(path, header, tuple(rows), tuple(findings))
