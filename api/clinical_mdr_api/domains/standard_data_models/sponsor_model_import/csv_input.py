import csv
import io
from dataclasses import dataclass, field
from typing import Literal

MAX_COLUMNS = 200
Severity = Literal["error", "warning"]
SEVERITY_ERROR: Severity = "error"
SEVERITY_WARNING: Severity = "warning"


@dataclass(frozen=True)
class ImportIssue:
    code: str
    severity: Severity
    message: str
    entity: str | None = None
    row: int | None = None
    column: str | None = None

    @property
    def is_error(self) -> bool:
        return self.severity == SEVERITY_ERROR


def error_issue(
    code: str,
    message: str,
    entity: str | None = None,
    row: int | None = None,
    column: str | None = None,
) -> ImportIssue:
    return ImportIssue(code, SEVERITY_ERROR, message, entity, row, column)


def warning_issue(
    code: str,
    message: str,
    entity: str | None = None,
    row: int | None = None,
    column: str | None = None,
) -> ImportIssue:
    return ImportIssue(code, SEVERITY_WARNING, message, entity, row, column)


@dataclass(frozen=True)
class ParsedCsv:
    headers: list[str]
    rows: list[list[str]]
    # 1-based line number of each row in the file (the header is line 1).
    row_numbers: list[int] = field(default_factory=list)

    def column_values(self, header: str) -> list[str]:
        position = self.headers.index(header)
        return [row[position] for row in self.rows]


def parse_csv(
    content: bytes, *, entity: str, file_label: str, max_bytes: int
) -> tuple[ParsedCsv | None, list[ImportIssue]]:
    """
    Decode and shape-check an uploaded CSV (UTF-8 with optional BOM, comma delimited).

    Returns ``(None, issues)`` when the file cannot be used at all. Completely empty
    rows (blank lines, rows of only commas as Excel appends) are skipped.
    """
    if len(content) > max_bytes:
        return None, [
            error_issue(
                "file_too_large",
                f"{file_label} is larger than the allowed {max_bytes} bytes.",
                entity,
            )
        ]
    if not content.strip():
        return None, [error_issue("file_empty", f"{file_label} is empty.", entity)]
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        return None, [
            error_issue(
                "file_encoding",
                f"{file_label} is not valid UTF-8 (byte {exc.start}).",
                entity,
            )
        ]

    reader = csv.reader(io.StringIO(text, newline=""), delimiter=",")
    issues: list[ImportIssue] = []
    try:
        headers = next(reader)
    except csv.Error as exc:
        return None, [error_issue("file_malformed", f"{file_label}: {exc}.", entity)]
    except StopIteration:
        return None, [error_issue("file_empty", f"{file_label} is empty.", entity)]

    if len(headers) > MAX_COLUMNS:
        return None, [
            error_issue(
                "too_many_columns",
                f"{file_label} has {len(headers)} columns; the maximum is "
                f"{MAX_COLUMNS}.",
                entity,
            )
        ]
    for position, header in enumerate(headers, start=1):
        if not header.strip():
            issues.append(
                error_issue(
                    "empty_header",
                    f"{file_label}: column {position} has an empty header.",
                    entity,
                    row=1,
                )
            )
    seen: set[str] = set()
    for header in headers:
        if header in seen:
            issues.append(
                error_issue(
                    "duplicate_header",
                    f"{file_label}: column '{header}' appears more than once.",
                    entity,
                    row=1,
                    column=header,
                )
            )
        seen.add(header)

    rows: list[list[str]] = []
    row_numbers: list[int] = []
    try:
        for row in reader:
            if not any(cell.strip() for cell in row):
                continue
            line_number = reader.line_num
            if len(row) != len(headers):
                issues.append(
                    error_issue(
                        "row_shape",
                        f"{file_label}: row has {len(row)} cells, expected "
                        f"{len(headers)}.",
                        entity,
                        row=line_number,
                    )
                )
                continue
            rows.append(row)
            row_numbers.append(line_number)
    except csv.Error as exc:
        issues.append(
            error_issue(
                "file_malformed",
                f"{file_label}: {exc} (line {reader.line_num}).",
                entity,
                row=reader.line_num,
            )
        )

    if not rows and not any(issue.is_error for issue in issues):
        issues.append(
            error_issue(
                "file_no_data", f"{file_label} has a header but no data rows.", entity
            )
        )
    return ParsedCsv(headers=headers, rows=rows, row_numbers=row_numbers), issues
