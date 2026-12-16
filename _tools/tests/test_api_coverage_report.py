"""Exercise CI coverage merging with real, overlapping branch coverage data."""

import json
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import chdir
from pathlib import Path

from coverage import Coverage, CoverageData
from coverage.exceptions import DataError, NoSource

from _tools import api_coverage_report

ROOT = Path(__file__).resolve().parents[2]


class TestApiCoverageReport(unittest.TestCase):
    def setUp(self):
        temporary = self.enterContext(tempfile.TemporaryDirectory())
        self.api = Path(temporary).resolve() / "api"
        self.api.mkdir()
        shutil.copyfile(ROOT / "api/pyproject.toml", self.api / "pyproject.toml")
        for package in (
            "clinical_mdr_api",
            "consumer_api",
            "common",
            "extensions",
            "standards_import",
        ):
            directory = self.api / package
            directory.mkdir()
            (directory / "__init__.py").write_text("", encoding="utf-8")
        (self.api / "clinical_mdr_api/feature.py").write_text(
            "def choose(enabled):\n"
            "    if enabled:\n"
            "        return 1\n"
            "    return 0\n",
            encoding="utf-8",
        )
        (self.api / "common/unused.py").write_text(
            "def untouched():\n    return 2\n", encoding="utf-8"
        )
        (self.api / "standards_import/parser.py").write_text(
            "VALUE = 1\n", encoding="utf-8"
        )
        self.data = self.api / "reports/coverage-data"
        self.output = self.api / "reports/coverage-combined"
        self.enterContext(chdir(self.api))

    def record_shard(self, name, enabled):
        path = self.data / name / f"coverage-data-{name}"
        path.parent.mkdir(parents=True)
        coverage = Coverage(data_file=str(path))
        coverage.start()
        try:
            namespace = runpy.run_path("clinical_mdr_api/feature.py")
            namespace["choose"](enabled)
            if not enabled:
                runpy.run_path("standards_import/parser.py")
        finally:
            coverage.stop()
        coverage.save()
        return path

    def changed_files(self, *paths):
        manifest = self.api / "changed-files"
        manifest.write_bytes(b"".join(path.encode("utf-8") + b"\0" for path in paths))
        return manifest

    def test_merges_overlapping_shards_and_counts_unexecuted_source(self):
        first = self.record_shard("unit", True)
        self.record_shard("integration", False)
        data = CoverageData(basename=str(first))
        data.read()
        self.assertIn("clinical_mdr_api/feature.py", data.measured_files())

        summary, pr_result = api_coverage_report.generate_report(
            self.data, self.output, ["success", "success", "success"]
        )

        report = json.loads((self.output / "coverage.json").read_text(encoding="utf-8"))
        self.assertEqual(report["totals"]["covered_lines"], 5)
        self.assertEqual(report["totals"]["num_statements"], 7)
        self.assertEqual(report["totals"]["covered_branches"], 2)
        self.assertEqual(report["totals"]["num_branches"], 2)
        self.assertEqual(
            report["files"]["standards_import/parser.py"]["summary"]["covered_lines"],
            1,
        )
        self.assertIn("**2 pytest shards**", summary)
        self.assertIn("| **Overall (lines + branches)** | 7 / 9 | 77.78% |", summary)
        self.assertIn("| Lines | 5 / 7 | 71.43% |", summary)
        self.assertNotIn("Partial report", summary)
        self.assertNotIn("touched by this PR", summary)
        self.assertIsNone(pr_result)
        self.assertTrue((self.output / "index.html").is_file())
        self.assertFalse((self.output / "coverage.xml").exists())

    def test_failed_cancelled_or_skipped_jobs_make_report_partial(self):
        self.record_shard("unit", True)
        for result in ("failure", "cancelled", "skipped"):
            with self.subTest(result=result):
                summary, _ = api_coverage_report.generate_report(
                    self.data, self.output, ["success", result, "success"]
                )
                self.assertIn("**Partial report:**", summary)

    def test_pr_summary_cli_aggregates_whole_files_and_excludes_other_paths(self):
        self.record_shard("unit", True)
        self.record_shard("integration", False)
        changed = self.changed_files(
            "api/clinical_mdr_api/feature.py",
            "api/common/unused.py",
            "api/common/tests/unit/test_feature.py",
            "api/sblint/lint.py",
        )
        github_output = self.api / "github-output"
        result = subprocess.run(
            [
                sys.executable,
                str(ROOT / "_tools/api_coverage_report.py"),
                "--data-dir",
                str(self.data),
                "--output-dir",
                str(self.output),
                "--test-results",
                '["success", "success", "success"]',
                "--changed-files",
                str(changed),
                "--github-output",
                str(github_output),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        overall, touched = result.stdout.split(
            "## Coverage of API files touched by this PR"
        )
        self.assertIn("| **Overall (lines + branches)** | 7 / 9 | 77.78% |", overall)
        self.assertIn("**2** touched API source files", touched)
        self.assertIn("| **Overall (lines + branches)** | 6 / 8 | 75.00% |", touched)
        self.assertIn("| Lines | 4 / 6 | 66.67% |", touched)
        self.assertIn("| Branches | 2 / 2 | 100.00% |", touched)
        self.assertEqual(
            github_output.read_text(encoding="utf-8"),
            "pr-coverage-result=below-target\n",
        )

    def test_pr_summary_does_not_evaluate_partial_coverage(self):
        self.record_shard("unit", True)
        summary, outcome = api_coverage_report.generate_report(
            self.data,
            self.output,
            ["success", "failure", "skipped"],
            self.changed_files("api/clinical_mdr_api/feature.py"),
        )
        self.assertIn("**Target not evaluated:** Coverage is partial.", summary)
        self.assertEqual(outcome, "partial")

    def test_pr_summary_reports_missing_source_instead_of_ignoring_it(self):
        self.record_shard("unit", True)
        path = "common/namespace/unmeasured.py"
        Path(path).parent.mkdir()
        Path(path).write_text("VALUE = 1\n", encoding="utf-8")
        summary, outcome = api_coverage_report.generate_report(
            self.data,
            self.output,
            ["success", "success", "success"],
            self.changed_files(f"api/{path}", "api/clinical_mdr_api/feature.py"),
        )
        self.assertIn("1 of 2 touched source files are missing", summary)
        self.assertIn(path, summary)
        self.assertEqual(outcome, "indeterminate")

    def test_pr_summary_is_not_applicable_without_executable_code(self):
        self.record_shard("unit", True)
        for paths in ((), ("api/common/__init__.py",)):
            with self.subTest(paths=paths):
                summary, outcome = api_coverage_report.generate_report(
                    self.data,
                    self.output,
                    ["success", "success", "success"],
                    self.changed_files(*paths),
                )
                self.assertIn("**Not applicable:** No in-scope executable", summary)
                self.assertEqual(outcome, "not-applicable")

    def test_pr_target_uses_exact_counts_before_rounding(self):
        for total, expected, target_line in (
            (20_000, "pass", "**80% target: met.**"),
            (20_001, "below-target", ":red_circle: **80% target: NOT MET.**"),
        ):
            with self.subTest(total=total):
                path = "common/example.py"
                lines, result = api_coverage_report._pr_coverage_summary(
                    {path},
                    {
                        path: {
                            "covered_lines": 12_000,
                            "num_statements": 15_000,
                            "covered_branches": 4_000,
                            "num_branches": total - 15_000,
                        }
                    },
                    partial=False,
                )
                self.assertIn(
                    f"| **Overall (lines + branches)** | 16000 / {total} | 80.00% |",
                    lines,
                )
                self.assertIn(target_line, lines)
                self.assertEqual(result, expected)

    def test_missing_data_fails_and_reports_unavailable_in_summary(self):
        result = subprocess.run(
            [
                sys.executable,
                str(ROOT / "_tools/api_coverage_report.py"),
                "--data-dir",
                str(self.data),
                "--output-dir",
                str(self.output),
                "--test-results",
                '["failure", "skipped", "skipped"]',
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("**Coverage report unavailable.**", result.stdout)
        self.assertIn("No raw coverage data", result.stderr)
        self.assertFalse((self.output / "index.html").exists())

    def test_corrupt_shard_is_not_silently_excluded(self):
        self.record_shard("unit", True)
        (self.data / "coverage-data-corrupt").write_text(
            "not a coverage database", encoding="utf-8"
        )
        with self.assertRaises(DataError):
            api_coverage_report.generate_report(
                self.data, self.output, ["success", "success", "success"]
            )

    def test_report_worker_errors_are_propagated(self):
        self.record_shard("unit", True)
        (self.api / "clinical_mdr_api/feature.py").unlink()
        with self.assertRaises(NoSource):
            api_coverage_report.generate_report(
                self.data, self.output, ["success", "success", "success"]
            )


if __name__ == "__main__":
    unittest.main()
