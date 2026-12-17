"""Check sponsor data CSV files against the API's business rules before importing them.

Usage: python -m importers.csv_checks [PATH ...] [--level info|warning|error] [--rules]

PATH is a CSV file or a directory searched recursively; the default is datafiles/.
Pass the public and the private data directories together, so that rules spanning
both (duplicate codelists, shared terms) are checked across them.
"""

import argparse
import sys
from pathlib import Path

from importers.csv_checks.codelists import check_codelists_and_terms
from importers.csv_checks.core import discover_csv_files, read_csv_file
from importers.csv_checks.rules import Level, format_rules


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m importers.csv_checks", description=__doc__.splitlines()[0]
    )
    parser.add_argument(
        "paths",
        nargs="*",
        type=Path,
        default=[Path("datafiles")],
        help="CSV files or directories (default: datafiles)",
    )
    parser.add_argument(
        "--level",
        choices=[level.name.lower() for level in Level],
        default="warning",
        help="lowest level to print (default: warning)",
    )
    parser.add_argument(
        "--rules",
        action="store_true",
        help="list the rules and where each is enforced, then exit",
    )
    args = parser.parse_args(argv)
    if args.rules:
        print(format_rules())
        return 0

    missing = [path for path in args.paths if not path.exists()]
    if missing:
        parser.error(f"not found: {', '.join(map(str, missing))}")

    files = [read_csv_file(path) for path in discover_csv_files(args.paths)]
    # Encoding and character problems are reported for every file, the
    # codelist checks only look at codelist definitions and terms.
    findings = [finding for csv_file in files for finding in csv_file.read_findings]
    findings += check_codelists_and_terms(files)

    threshold = Level[args.level.upper()]
    findings.sort(
        key=lambda finding: (str(finding.path), finding.line or 0, finding.rule)
    )
    for finding in findings:
        if finding.level >= threshold:
            print(finding.format())

    counts = {
        level: sum(1 for finding in findings if finding.level == level)
        for level in Level
    }
    print(
        f"\nChecked {len(files)} CSV files: {counts[Level.ERROR]} errors, {counts[Level.WARNING]} warnings, {counts[Level.INFO]} info."
    )
    return 1 if counts[Level.ERROR] else 0


if __name__ == "__main__":
    sys.exit(main())
