"""Filesystem-only tests for the SBOM builder and its CI reporting."""

import json
import logging
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from _tools import build_sbom

# A project depending on a PyPI package and on a local editable package, which
# itself depends on another PyPI package.
UV_LOCK = """
version = 1

[[package]]
name = "component"
version = "0.1.0"
source = { virtual = "." }
dependencies = [
    { name = "osb-auth" },
    { name = "pyyaml" },
]

[[package]]
name = "osb-auth"
version = "0.1.0"
source = { editable = "../osb_auth" }
dependencies = [
    { name = "httpx2" },
]

[[package]]
name = "httpx2"
version = "2.16.0"
source = { registry = "https://pypi.org/simple" }

[[package]]
name = "pyyaml"
version = "6.0.3"
source = { registry = "https://pypi.org/simple" }
"""


class TestReadUvLock(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.lock = Path(temporary.name) / "uv.lock"
        self.lock.write_text(UV_LOCK, encoding="utf8")

    def names(self):
        return sorted(name for name, _, _ in build_sbom.read_uv_lock(str(self.lock)))

    def test_local_package_is_not_listed(self):
        self.assertNotIn("osb-auth", self.names())

    def test_dependencies_of_local_package_are_listed(self):
        self.assertEqual(self.names(), ["httpx2", "pyyaml"])

    def test_editable_project_root(self):
        self.lock.write_text(
            UV_LOCK.replace('source = { virtual = "." }', 'source = { editable = "." }'),
            encoding="utf8",
        )
        self.assertEqual(self.names(), ["httpx2", "pyyaml"])

    def test_missing_or_ambiguous_project_root(self):
        for source, count in (
            ('source = { editable = "../component" }', 0),
            ('source = { editable = "." }\n\n[[package]]\nname = "other"\nversion = "1"\nsource = { virtual = "." }', 2),
        ):
            with self.subTest(count=count):
                self.lock.write_text(
                    UV_LOCK.replace('source = { virtual = "." }', source),
                    encoding="utf8",
                )
                with self.assertRaisesRegex(ValueError, f"found {count}"):
                    self.names()

    def test_local_source_kinds(self):
        for source in (
            {"editable": "../x"},
            {"directory": "../x"},
            {"path": "../x.whl"},
            {"virtual": "."},
        ):
            self.assertTrue(build_sbom.is_local_uv_package({"source": source}))
        for source in (
            {"registry": "https://pypi.org/simple"},
            {"git": "https://example.invalid/x.git"},
            {"url": "https://example.invalid/x.whl"},
        ):
            self.assertFalse(build_sbom.is_local_uv_package({"source": source}))


class TestLicenseReporting(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.addCleanup(setattr, build_sbom, "_EXIT_CODE", build_sbom._EXIT_CODE)

    def run_builder(
        self,
        fallbacks,
        *,
        github=True,
        metadata=None,
        component="component",
        collect=False,
    ):
        project = self.root / component
        modules = project / "node_modules"
        licenses = project / "doc" / "licenses"
        licenses.mkdir(parents=True)
        packages = {}
        for name in fallbacks:
            module = modules / name
            module.mkdir(parents=True)
            (module / "package.json").write_text(
                json.dumps({"license": "MIT"} if metadata is None else metadata),
                encoding="utf8",
            )
            packages[f"node_modules/{name}"] = {"version": "1.0"}
            if filename := fallbacks[name]:
                (licenses / filename).write_text("License text", encoding="utf8")
        (project / "package-lock.json").write_text(
            json.dumps({"packages": packages}), encoding="utf8"
        )
        summary = self.root / "summary.md"
        summary.write_text("Existing step summary\n", encoding="utf8")
        output = project / "sbom.md"
        env = {
            key: value for key, value in os.environ.items() if key != "SBOM_REPORT_PATH"
        }
        env.update(
            GITHUB_ACTIONS="true" if github else "false",
            GITHUB_WORKSPACE=str(self.root),
            GITHUB_STEP_SUMMARY=str(summary),
        )
        if collect:
            env["SBOM_REPORT_PATH"] = str(self.root / "reports.jsonl")
        result = subprocess.run(
            [
                sys.executable,
                build_sbom.__file__,
                ".",
                "--npm",
                "--fallback-dir",
                "doc/licenses",
                "--output",
                str(output),
            ],
            capture_output=True,
            text=True,
            env=env,
            cwd=project,
            check=False,
        )
        return (
            result,
            output.read_text(encoding="utf8"),
            summary.read_text(encoding="utf8"),
        )

    def test_fallback_findings_preserve_and_combine_exit_bits(self):
        (self.root / "stale-0.9.md").write_text("License text", encoding="utf8")
        build_sbom._EXIT_CODE = 4
        with self.assertLogs(build_sbom.log, level="WARNING"):
            build_sbom.fallback_license_paths("stale", "1.0", str(self.root))
            self.assertEqual(build_sbom._EXIT_CODE, 5)
            build_sbom.fallback_license_paths("missing", "1.0", str(self.root))
        self.assertEqual(build_sbom._EXIT_CODE, 7)

    def test_cli_reports_warning_and_error_and_fails(self):
        result, output, summary = self.run_builder(
            {"stale": "stale-0.9.md", "missing": None}
        )
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertIn("::warning title=SBOM::Fallback license", result.stderr)
        self.assertIn("::error title=SBOM::Missing fallback license", result.stderr)
        self.assertIn("MIT (missing)", output)
        self.assertIn("License text", output)
        self.assertTrue(summary.startswith("Existing step summary\n"))
        self.assertIn("| Component SBOM | Warnings | Errors | Error Code |", summary)
        self.assertIn("| component | 1 | 1 | 3 |", summary)
        self.assertLess(summary.index("| component |"), summary.index("### component"))
        self.assertIn("stale", summary)
        self.assertIn("missing", summary)

    def test_warning_alone_blocks_ci(self):
        result, _, summary = self.run_builder({"stale": "stale-0.9.md"})
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("| component | 1 | 0 | 1 |", summary)

    def test_findings_include_component_and_scoped_package_paths(self):
        for component in ("frontend", "documentation_portal", "system_tests/ui-tests"):
            with self.subTest(component=component):
                result, _, summary = self.run_builder(
                    {"imurmurhash": "imurmurhash-0.1.3.md", "@scope/missing": None},
                    component=component,
                )
                self.assertEqual(result.returncode, 3, result.stderr)
                for message in (
                    f"needs to be updated at: {component}/doc/licenses/imurmurhash-1.0",
                    f"needs to be created at: {component}/doc/licenses/@scope/missing-1.0",
                ):
                    self.assertIn(message, result.stderr)
                    self.assertIn(message, summary)

    def test_local_findings_use_repository_root_without_github_workspace(self):
        repository = Path(build_sbom.__file__).resolve().parents[1]
        env = {
            key: value for key, value in os.environ.items() if key != "GITHUB_WORKSPACE"
        }
        with (
            patch.dict(os.environ, env, clear=True),
            self.assertLogs(build_sbom.log, level="ERROR") as captured,
        ):
            paths = build_sbom.fallback_license_paths(
                "sbom-test-missing-license",
                "1.0",
                str(repository / "frontend/doc/licenses"),
            )
        self.assertEqual(paths, [])
        self.assertIn(
            "needs to be created at: frontend/doc/licenses/sbom-test-missing-license-1.0",
            captured.output[0],
        )

    def test_versioned_fallback_passes_without_annotations(self):
        result, output, summary = self.run_builder({"current": "current-1.0.md"})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("::warning", result.stderr)
        self.assertNotIn("::error", result.stderr)
        self.assertIn("License text", output)
        self.assertIn("| component | 0 | 0 | 0 |", summary)
        self.assertNotIn("### component", summary)

    def test_local_logging_is_preserved_but_warning_fails(self):
        result, _, summary = self.run_builder({"stale": "stale-0.9.md"}, github=False)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("WARNING:__main__:Fallback license", result.stderr)
        self.assertNotIn("::warning", result.stderr)
        self.assertEqual(summary, "Existing step summary\n")

    def test_invalid_package_metadata_warning_fails(self):
        result, _, summary = self.run_builder(
            {"current": "current-1.0.md"}, metadata=[]
        )
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("Package JSON file is expected to contain a dictionary", summary)
        self.assertIn("| component | 1 | 0 | 1 |", summary)

    def test_collects_across_steps_and_publishes_one_complete_summary(self):
        fallbacks = {f"missing-{index}": None for index in range(11)}
        fallbacks.update(
            {f"stale-{index}": f"stale-{index}-0.9.md" for index in range(16)}
        )
        first, _, summary = self.run_builder(
            fallbacks, component="frontend", collect=True
        )
        self.assertEqual(first.returncode, 3, first.stderr)
        self.assertEqual(summary, "Existing step summary\n")
        second, _, summary = self.run_builder(
            {"current": "current-1.0.md"}, component="api", collect=True
        )
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual(summary, "Existing step summary\n")
        published = subprocess.run(
            [
                sys.executable,
                build_sbom.__file__,
                "--github-summary-from",
                str(self.root / "reports.jsonl"),
                "--components",
                "api",
                "frontend",
                "documentation_portal",
            ],
            env=dict(os.environ, GITHUB_STEP_SUMMARY=str(self.root / "summary.md")),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(published.returncode, 0, published.stderr)
        summary = (self.root / "summary.md").read_text(encoding="utf8")
        self.assertEqual(summary.count("## SBOM summary"), 1)
        self.assertIn("| api | 0 | 0 | 0 |", summary)
        self.assertIn("| frontend | 16 | 11 | 3 |", summary)
        self.assertIn("| documentation_portal | Not run | Not run | Not run |", summary)
        self.assertLess(summary.index("| api |"), summary.index("| frontend |"))
        self.assertLess(
            summary.index("| documentation_portal |"), summary.index("### frontend")
        )
        self.assertEqual(summary.count("ERROR: Missing fallback license"), 11)
        self.assertEqual(summary.count("WARNING: Fallback license"), 16)
        self.assertNotIn("### api", summary)

    def test_summary_groups_findings_and_escapes_package_text(self):
        summary = build_sbom.build_github_summary(
            [
                build_sbom.SBOMReport("api", 1, 0, 1, ["WARNING: <first>"]),
                build_sbom.SBOMReport("frontend", 0, 1, 2, ["ERROR: <second>"]),
            ],
            ["api", "frontend", "db"],
        )
        self.assertLess(summary.index("| db |"), summary.index("### api"))
        self.assertLess(
            summary.index("### api"), summary.index("WARNING: &lt;first&gt;")
        )
        self.assertLess(
            summary.index("WARNING: &lt;first&gt;"), summary.index("### frontend")
        )
        self.assertIn("ERROR: &lt;second&gt;", summary)
        self.assertNotIn("<first>", summary)

    def test_annotation_escapes_multiline_messages(self):
        handler = build_sbom.GitHubActionsHandler()
        self.addCleanup(handler.close)
        record = logging.LogRecord(
            "sbom", logging.WARNING, __file__, 1, "100%\r\n::error::text", (), None
        )
        self.assertEqual(
            handler.format(record),
            "::warning title=SBOM::100%25%0D%0A::error::text",
        )


if __name__ == "__main__":
    unittest.main()
