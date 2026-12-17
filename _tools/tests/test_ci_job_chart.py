"""Tests for the data side of the CI job chart; no gh calls and no matplotlib."""

import unittest
from pathlib import Path

from _tools import ci_job_chart as chart


def job(name, started, completed, conclusion="success"):
    return {
        "name": name,
        "startedAt": started,
        "completedAt": completed,
        "conclusion": conclusion,
    }


def run(jobs, attempt=1, branch="main"):
    return {
        "attempt": attempt,
        "headBranch": branch,
        "createdAt": "2026-11-17T15:21:10Z",
        "startedAt": "2026-11-17T15:21:10Z",
        "updatedAt": "2026-11-17T15:37:00Z",
        "jobs": jobs,
    }


RUN = run(
    [
        job("changes", "2026-11-17T15:20:00Z", "2026-11-17T15:21:00Z"),
        job("api / validate", "2026-11-17T15:22:00Z", "2026-11-17T15:25:30Z"),
        job("api / build-dev-image", "2026-11-17T15:22:05Z", "2026-11-17T15:25:00Z"),
        job(
            "api / test-unit (unit)",
            "2026-11-17T15:25:00Z",
            "2026-11-17T15:32:00Z",
            "failure",
        ),
        job(
            "api / audit",
            "2026-11-17T15:22:05Z",
            "2026-11-17T15:22:05Z",
            "skipped",
        ),
        job("api / test-unit (auth)", "2026-11-17T15:25:00Z", None, None),
        job(
            "api / test-unit (extensions)",
            "0001-01-01T00:00:00Z",
            "0001-01-01T00:00:00Z",
            None,
        ),
    ]
)


class TestJobRows(unittest.TestCase):
    def test_prefix_filtered_and_stripped(self):
        rows = chart.job_rows(RUN, "api / ")
        self.assertEqual(set(rows), {"validate", "build-dev-image", "test-unit (unit)"})

    def test_skipped_and_unfinished_jobs_left_out(self):
        rows = chart.job_rows(RUN, "api / ")
        for name in ("audit", "test-unit (auth)", "test-unit (extensions)"):
            self.assertNotIn(name, rows)

    def test_wait_is_relative_to_earliest_selected_start(self):
        # `changes` starts earlier but is outside the prefix, so it is not t0.
        rows = chart.job_rows(RUN, "api / ")
        self.assertEqual(rows["validate"], chart.Job(0, 210, "success"))
        self.assertEqual(rows["build-dev-image"].wait, 5)
        self.assertEqual(rows["test-unit (unit)"], chart.Job(180, 420, "failure"))
        self.assertEqual(rows["test-unit (unit)"].finish, 600)

    def test_empty_prefix_selects_every_job(self):
        rows = chart.job_rows(RUN, "")
        self.assertIn("changes", rows)
        self.assertIn("api / validate", rows)
        self.assertEqual(rows["changes"].wait, 0)
        self.assertEqual(rows["api / validate"].wait, 120)

    def test_no_matching_jobs(self):
        self.assertEqual(chart.job_rows(RUN, "frontend / "), {})


class TestJobOrder(unittest.TestCase):
    def test_single_series_latest_finish_first(self):
        rows = chart.job_rows(RUN, "api / ")
        self.assertEqual(
            chart.job_order([rows]),
            ["test-unit (unit)", "validate", "build-dev-image"],
        )

    def test_pair_sorted_by_later_finish_and_unions_names(self):
        baseline = {
            "a": chart.Job(0, 600, "success"),
            "only-baseline": chart.Job(0, 300, "success"),
        }
        new = {
            "a": chart.Job(0, 100, "success"),
            "b": chart.Job(0, 400, "success"),
            "only-new": chart.Job(0, 50, "success"),
        }
        self.assertEqual(
            chart.job_order([baseline, new]),
            ["a", "b", "only-baseline", "only-new"],
        )

    def test_ties_broken_by_name(self):
        rows = {name: chart.Job(0, 60, "success") for name in ("c", "a", "b")}
        self.assertEqual(chart.job_order([rows]), ["a", "b", "c"])


class TestSeries(unittest.TestCase):
    def test_single_run_uses_first_color(self):
        (series,) = chart.build_series(("1", RUN, "Run 1"), None, "api / ")
        self.assertEqual(series.label, "Run 1")
        self.assertEqual(series.color, chart.BASELINE_COLOR)
        self.assertEqual(len(series.jobs), 3)

    def test_pair_puts_baseline_first(self):
        series = chart.build_series(("2", RUN, "New"), ("1", run([]), "Base"), "api / ")
        self.assertEqual([s.label for s in series], ["Base", "New"])
        self.assertEqual(
            [s.color for s in series], [chart.BASELINE_COLOR, chart.NEW_COLOR]
        )
        self.assertEqual(series[0].jobs, {})
        self.assertIn("run 2 on main", series[1].description)


class TestText(unittest.TestCase):
    def test_describe(self):
        self.assertEqual(
            chart.describe("426265112", RUN),
            "run 426265112 on main, 2026-11-17, 15m50s wall clock",
        )

    def test_describe_marks_rerun(self):
        self.assertIn("attempt 2", chart.describe("1", run([], attempt=2)))

    def test_rerun_warning_only_after_first_attempt(self):
        self.assertIsNone(chart.rerun_warning("1", RUN))
        self.assertIn("attempt 2", chart.rerun_warning("1", run([], attempt=2)))

    def test_format_duration(self):
        self.assertEqual(chart.format_duration(59), "0m59s")
        self.assertEqual(chart.format_duration(2154), "35m54s")
        self.assertEqual(chart.format_duration(5710), "1h35m10s")

    def test_scope_name(self):
        self.assertEqual(chart.scope_name("api / "), "API ")
        self.assertEqual(chart.scope_name("verifications / "), "verifications ")
        self.assertEqual(chart.scope_name(""), "")

    def test_default_output(self):
        base = chart.REPO_ROOT / ".ignore" / "ci-job-charts"
        self.assertEqual(chart.default_output("2", None, False), base / "2.png")
        self.assertEqual(
            chart.default_output("2", "1", True), base / "2-vs-1-landscape.png"
        )
        self.assertIsInstance(chart.default_output("2", None, False), Path)


if __name__ == "__main__":
    unittest.main()
