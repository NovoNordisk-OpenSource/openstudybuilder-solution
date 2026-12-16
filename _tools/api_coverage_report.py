"""Combine API pytest shard data and emit a GitHub Actions Markdown summary.

Run from api/ so coverage reads the shared configuration in pyproject.toml.
"""

import argparse
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from html import escape
from pathlib import Path, PurePosixPath

from coverage import Coverage, CoverageData
from coverage.exceptions import CoverageException
from coverage.files import GlobMatcher, prep_patterns

# Minimum aggregate line and branch coverage (%) across whole API source files touched by a PR. 
# Used in the summary even when CI enforcement is disabled.
PR_COVERAGE_TARGET = 80
COVERAGE_COUNTS = (
    "covered_lines",
    "num_statements",
    "covered_branches",
    "num_branches",
)


def _write_html_report(data_file: str, output_directory: Path) -> None:
    coverage = Coverage(data_file=data_file)
    coverage.load()
    coverage.html_report(directory=str(output_directory))


def _write_json_report(data_file: str, output_directory: Path) -> None:
    coverage = Coverage(data_file=data_file)
    coverage.load()
    coverage.json_report(outfile=str(output_directory / "coverage.json"))


def _overall_counts(totals: dict[str, int]) -> tuple[int, int]:
    return (
        totals["covered_lines"] + totals["covered_branches"],
        totals["num_statements"] + totals["num_branches"],
    )


def _coverage_table(totals: dict[str, int]) -> list[str]:
    lines = [
        "| Measure | Covered / total | Coverage |",
        "| --- | ---: | ---: |",
    ]
    for label, covered, total in (
        ("**Overall (lines + branches)**", *_overall_counts(totals)),
        ("Lines", totals["covered_lines"], totals["num_statements"]),
        ("Branches", totals["covered_branches"], totals["num_branches"]),
    ):
        percentage = f"{100 * covered / total:.2f}%" if total else "n/a"
        lines.append(f"| {label} | {covered} / {total} | {percentage} |")
    return lines


def _changed_source_paths(changed_files: Path, coverage: Coverage) -> set[str]:
    sources = coverage.get_option("run:source")
    if not sources:
        raise ValueError("Expected API coverage source directories.")
    source_dirs = tuple(PurePosixPath(source) for source in sources)
    omit = GlobMatcher(
        prep_patterns(coverage.get_option("run:omit") or [])
        + prep_patterns(coverage.get_option("report:omit") or [])
    )
    paths = set()
    for entry in changed_files.read_bytes().split(b"\0"):
        path = PurePosixPath(os.fsdecode(entry))
        if path.suffix != ".py" or not path.is_relative_to("api"):
            continue
        relative = path.relative_to("api")
        if any(
            relative.is_relative_to(source) for source in source_dirs
        ) and not omit.match(str(Path.cwd() / relative)):
            paths.add(relative.as_posix())
    return paths


def _pr_coverage_summary(
    changed_paths: set[str], file_summaries: dict[str, dict[str, int]], partial: bool
) -> tuple[list[str], str]:
    lines = ["", "## Coverage of API files touched by this PR", ""]
    missing = changed_paths - file_summaries.keys()
    if missing:
        paths = ", ".join(
            f"<code>{escape(json.dumps(path)[1:-1])}</code>"
            for path in sorted(missing)[:10]
        )
        lines.append(
            f"**Coverage unavailable:** {len(missing)} of {len(changed_paths)} "
            f"touched source files are missing from the combined report. "
            f"Missing paths (up to 10): {paths}."
        )
        return lines, "partial" if partial else "indeterminate"

    totals = {
        count: sum(file_summaries[path][count] for path in changed_paths)
        for count in COVERAGE_COUNTS
    }
    if changed_paths:
        lines += [
            f"Whole-file coverage for **{len(changed_paths)}** touched API source files.",
            "",
            *_coverage_table(totals),
            "",
        ]

    covered, total = _overall_counts(totals)
    if not total:
        lines.append("**Not applicable:** No in-scope executable lines or branches.")
        return lines, "not-applicable"
    if partial:
        lines.append("**Target not evaluated:** Coverage is partial.")
        return lines, "partial"

    meets_target = 100 * covered >= PR_COVERAGE_TARGET * total
    if meets_target:
        lines.append(f"**{PR_COVERAGE_TARGET}% target: met.**")
        return lines, "pass"

    lines.append(f":red_circle: **{PR_COVERAGE_TARGET}% target: NOT MET.**")
    return lines, "below-target"


def generate_report(
    data_directory: Path,
    output_directory: Path,
    test_results: list[str],
    changed_files: Path | None = None,
) -> tuple[str, str | None]:
    if not test_results or any(
        result not in {"success", "failure", "cancelled", "skipped"}
        for result in test_results
    ):
        raise ValueError("Expected API test job results from GitHub Actions.")

    data_files = sorted(
        path for path in data_directory.rglob("coverage-data-*") if path.is_file()
    )
    if not data_files:
        raise ValueError(f"No raw coverage data found under {data_directory}.")

    for path in data_files:
        data = CoverageData(basename=str(path))
        data.read()
        if not data:
            raise ValueError(f"No measured coverage data in {path}.")

    coverage = Coverage()
    coverage.combine(
        data_paths=[str(path) for path in data_files], strict=True, keep=True
    )
    coverage.save()
    output_directory.mkdir(parents=True, exist_ok=True)
    data_file = coverage.get_data().data_filename()
    with ProcessPoolExecutor(max_workers=2) as executor:
        html = executor.submit(_write_html_report, data_file, output_directory)
        json_report = executor.submit(_write_json_report, data_file, output_directory)
        html.result()
        json_report.result()
    report = json.loads(
        (output_directory / "coverage.json").read_text(encoding="utf-8")
    )

    partial = any(result != "success" for result in test_results)
    lines = [
        "## API test coverage (all files)",
        "",
        f"Combined raw coverage data from **{len(data_files)} pytest shards**.",
        "",
    ]
    if partial:
        lines += [
            (
                "**Partial report:** One or more test jobs failed, were cancelled, or "
                "were skipped. Coverage includes only the data available from those runs."
            ),
            "",
        ]

    lines += [
        *_coverage_table(report["totals"]),
        "",
        (
            "Includes main, Consumer, Extensions, Standards Import, and shared API code, "
            "including unexecuted source files. Schemathesis runs are not instrumented "
            "for Python coverage."
        ),
        "",
    ]
    pr_result = None
    if changed_files is not None:
        pr_lines, pr_result = _pr_coverage_summary(
            _changed_source_paths(changed_files, coverage),
            {path: data["summary"] for path, data in report["files"].items()},
            partial,
        )
        lines += [*pr_lines, ""]
    return "\n".join(lines), pr_result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--test-results", required=True)
    parser.add_argument("--changed-files", type=Path, help="NUL-delimited git paths.")
    parser.add_argument("--github-output", type=Path)
    args = parser.parse_args()
    try:
        summary, pr_result = generate_report(
            args.data_dir,
            args.output_dir,
            json.loads(args.test_results),
            args.changed_files,
        )
        if args.github_output is not None and pr_result is not None:
            with args.github_output.open("a", encoding="utf-8") as output:
                output.write(f"pr-coverage-result={pr_result}\n")
    except (CoverageException, OSError, ValueError) as error:
        sys.stdout.write("## API test coverage\n\n**Coverage report unavailable.**\n")
        parser.exit(1, f"error: {error}\n")
    sys.stdout.write(summary + "\n")


if __name__ == "__main__":
    main()
