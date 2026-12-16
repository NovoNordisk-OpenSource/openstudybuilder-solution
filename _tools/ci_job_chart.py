# /// script
# requires-python = ">=3.12"
# dependencies = ["matplotlib>=3.9"]
# ///
"""Bar chart of when each CI job in a GitHub Actions run finishes.

Plots one run, or a baseline run and a new run side by side, so the effect of a CI
change on every job is visible at a glance. Each bar is the wait since the first
selected job started (lighter, drawn only when longer than 30s) followed by the
job itself (darker). Jobs are sorted by finish time, latest first.

Usage:
    uv run _tools/ci_job_chart.py RUN_ID [--compare BASELINE_RUN_ID] [-o OUT.png]
        [--landscape] [--label TEXT] [--baseline-label TEXT] [--prefix 'api / ']
        [--repo rnd/osb-public]

Job data comes from `gh run view`, against GH_HOST (default novonordisk.ghe.com).
"""

import argparse
import json
import os
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_HOST = "novonordisk.ghe.com"
DEFAULT_REPO = "rnd/osb-public"
DEFAULT_PREFIX = "api / "
RUN_FIELDS = "attempt,startedAt,updatedAt,createdAt,headBranch,jobs"
WAIT_THRESHOLD = 30  # seconds; jobs without `needs` start within a second or two
ACRONYMS = {"api"}  # job-group names shown upper case in titles

SURFACE = "#fcfcfb"
TEXT_PRIMARY = "#0b0b0b"
TEXT_SECONDARY = "#52514e"
GRID = "#e4e3df"
BASELINE_COLOR = "#2a78d6"  # categorical slot 1
BASELINE_WAIT = "#a9c9ef"  # lighter tint of slot 1
NEW_COLOR = "#eb6834"  # categorical slot 2
NEW_WAIT = "#f6bea7"  # lighter tint of slot 2


@dataclass(frozen=True)
class Job:
    """One job: seconds waited since the first selected job started, and its own length."""

    wait: int
    seconds: int
    conclusion: str

    @property
    def finish(self) -> int:
        return self.wait + self.seconds


@dataclass(frozen=True)
class Series:
    """One run as plotted: its jobs by name plus the text shown for it."""

    label: str
    description: str
    jobs: dict[str, Job]
    color: str
    wait_color: str


def parse_time(value: str | None) -> datetime | None:
    """GitHub timestamp, or None when the job never started or finished."""
    if not value or value.startswith("0001-"):
        return None
    return datetime.fromisoformat(value)


def job_rows(run: dict, prefix: str) -> dict[str, Job]:
    """Started, finished, non-skipped jobs whose name starts with `prefix`, prefix stripped."""
    selected = []
    for job in run["jobs"]:
        name = job["name"]
        if not name.startswith(prefix) or job.get("conclusion") == "skipped":
            continue
        started, completed = parse_time(job.get("startedAt")), parse_time(
            job.get("completedAt")
        )
        if started is None or completed is None:
            continue
        selected.append(
            (name.removeprefix(prefix), started, completed, job["conclusion"])
        )
    if not selected:
        return {}
    t0 = min(started for _, started, _, _ in selected)
    return {
        name: Job(
            wait=int((started - t0).total_seconds()),
            seconds=int((completed - started).total_seconds()),
            conclusion=conclusion,
        )
        for name, started, completed, conclusion in selected
    }


def job_order(series: list[dict[str, Job]]) -> list[str]:
    """Every job name in any series, latest finish first (the later finish across series)."""
    names = set().union(*series)
    return sorted(
        names,
        key=lambda name: (-max(s[name].finish for s in series if name in s), name),
    )


def format_duration(seconds: int) -> str:
    minutes, secs = divmod(int(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f"{hours}h{minutes:02d}m{secs:02d}s"
    return f"{minutes}m{secs:02d}s"


def describe(run_id: str, run: dict) -> str:
    """Run ID, branch, date and wall clock, plus a warning mark for re-runs."""
    started, updated = parse_time(run.get("startedAt")), parse_time(
        run.get("updatedAt")
    )
    date = started.date().isoformat() if started else "?"
    wall = (
        format_duration((updated - started).total_seconds())
        if started and updated
        else "?"
    )
    text = f"run {run_id} on {run.get('headBranch', '?')}, {date}, {wall} wall clock"
    if run.get("attempt", 1) > 1:
        text += f" (attempt {run['attempt']}, job times are mixed across attempts)"
    return text


def rerun_warning(run_id: str, run: dict) -> str | None:
    attempt = run.get("attempt", 1)
    if attempt <= 1:
        return None
    return (
        f"warning: run {run_id} is attempt {attempt}. Jobs that were not re-run keep the "
        "first attempt's times, so waits and spans are wrong. Prefer a run with attempt 1."
    )


def build_series(
    new: tuple[str, dict, str],
    baseline: tuple[str, dict, str] | None,
    prefix: str,
) -> list[Series]:
    """Series to plot, baseline first. Each input is (run ID, gh run JSON, label)."""
    if baseline is None:
        run_id, run, label = new
        return [
            Series(
                label,
                describe(run_id, run),
                job_rows(run, prefix),
                BASELINE_COLOR,
                BASELINE_WAIT,
            )
        ]
    return [
        Series(label, describe(run_id, run), job_rows(run, prefix), color, wait_color)
        for (run_id, run, label), color, wait_color in (
            (baseline, BASELINE_COLOR, BASELINE_WAIT),
            (new, NEW_COLOR, NEW_WAIT),
        )
    ]


def scope_name(prefix: str) -> str:
    """Readable name for the job group plus a trailing space, e.g. 'api / ' -> 'API '.

    Empty when every job is selected, so it reads "CI: ..." and "the first job".
    """
    name = prefix.strip(" /")
    if not name:
        return ""
    return (name.upper() if name in ACRONYMS else name) + " "


def default_output(run_id: str, baseline_id: str | None, landscape: bool) -> Path:
    stem = run_id
    if baseline_id:
        stem += f"-vs-{baseline_id}"
    if landscape:
        stem += "-landscape"
    return REPO_ROOT / ".ignore" / "ci-job-charts" / f"{stem}.png"


def fetch_run(run_id: str, repo: str) -> dict:
    env = {**os.environ}
    env.setdefault("GH_HOST", DEFAULT_HOST)
    result = subprocess.run(
        ["gh", "run", "view", run_id, "-R", repo, "--json", RUN_FIELDS],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        sys.exit(f"gh run view {run_id} failed: {result.stderr.strip()}")
    return json.loads(result.stdout)


def plot(series: list[Series], prefix: str, landscape: bool, out: Path) -> None:
    # Imported here so the data functions load without matplotlib: the _tools tests run
    # in the api environment, which does not have it. `uv run` provides it for the CLI.
    import matplotlib as mpl  # pylint: disable=import-outside-toplevel

    mpl.use("Agg")
    # pylint: disable-next=import-outside-toplevel
    import matplotlib.pyplot as plt

    # pylint: disable-next=import-outside-toplevel
    from matplotlib.ticker import FuncFormatter, MultipleLocator

    jobs = job_order([s.jobs for s in series])
    if not landscape:
        jobs.reverse()  # barh draws index 0 at the bottom; latest goes on top
    scope = scope_name(prefix)
    paired = len(series) > 1
    bar = 0.36 if paired else 0.6
    gap = 0.04  # surface gap between the pair

    if landscape:
        fig, ax = plt.subplots(figsize=(16, 8), dpi=150)
    else:
        fig, ax = plt.subplots(figsize=(10, 0.32 * len(jobs) + 1.6), dpi=150)
    fig.patch.set_facecolor(SURFACE)
    ax.set_facecolor(SURFACE)

    def draw(pos, length, start, color):
        """One bar segment; pos is on the category axis, length and start in minutes."""
        style = {"color": color, "edgecolor": SURFACE, "linewidth": 1}
        if landscape:
            ax.bar(pos, length, bottom=start, width=bar, **style)
        else:
            ax.barh(pos, length, left=start, height=bar, **style)

    def label(pos, minutes, text):
        """Text just past the end of a bar."""
        style = {"fontsize": 7, "color": TEXT_SECONDARY}
        if landscape:
            ax.text(
                pos, minutes + 0.3, text, rotation=90, ha="center", va="bottom", **style
            )
        else:
            ax.text(minutes + 0.3, pos, text, va="center", **style)

    # Baseline left of (landscape) or above (portrait) the new bar.
    offsets = (-1, 1) if paired else (0,)
    if not landscape:
        offsets = tuple(-o for o in offsets)
    for i, name in enumerate(jobs):
        for s, offset in zip(series, offsets):
            job = s.jobs.get(name)
            if job is None:
                continue
            pos = i + offset * (bar + gap) / 2
            if job.wait > WAIT_THRESHOLD:
                draw(pos, job.wait / 60, 0, s.wait_color)
            draw(pos, job.seconds / 60, job.wait / 60, s.color)
            if job.conclusion != "success":
                label(pos, job.finish / 60, job.conclusion)

    axis_label = f"Minutes since the first {scope}job started"
    cat_name, val_name = ("x", "y") if landscape else ("y", "x")
    if landscape:
        ax.set_xticks(
            range(len(jobs)),
            labels=jobs,
            fontsize=8,
            color=TEXT_PRIMARY,
            rotation=55,
            ha="right",
            rotation_mode="anchor",
        )
        ax.set_xlim(-0.7, len(jobs) - 0.3)
        ax.set_ylabel(axis_label, fontsize=8, color=TEXT_SECONDARY)
        val_axis = ax.yaxis
    else:
        ax.set_yticks(range(len(jobs)), labels=jobs, fontsize=8, color=TEXT_PRIMARY)
        ax.set_ylim(-0.7, len(jobs) - 0.3)
        ax.set_xlabel(axis_label, fontsize=8, color=TEXT_SECONDARY)
        val_axis = ax.xaxis
    ax.tick_params(axis=cat_name, length=0)
    ax.tick_params(axis=val_name, colors=TEXT_SECONDARY, labelsize=8, length=0)
    val_axis.set_major_locator(MultipleLocator(5))
    val_axis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0f}m"))
    ax.grid(axis=val_name, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)

    title = f"{scope}CI: when each job finishes, " + " vs ".join(
        s.label for s in series
    )
    fig.suptitle(
        title, x=0.01, ha="left", fontsize=12, color=TEXT_PRIMARY, fontweight="bold"
    )
    subtitle = "\n".join(
        (
            f"{s.label}: {s.description}"
            if paired
            else s.description[0].upper() + s.description[1:]
        )
        for s in series
    )
    ax.set_title(subtitle, loc="left", fontsize=8, color=TEXT_SECONDARY, pad=30)

    handles = [
        plt.Rectangle((0, 0), 1, 1, color=s.color, label=s.label) for s in series
    ]
    handles += [
        plt.Rectangle(
            (0, 0),
            1,
            1,
            color=s.wait_color,
            label=(
                f"Waiting for prep jobs, {s.label}"
                if paired
                else "Waiting for prep jobs"
            ),
        )
        for s in series
    ]
    ax.legend(
        handles=handles,
        loc="lower left",
        bbox_to_anchor=(0, 1.0),
        ncol=len(handles),
        frameon=False,
        fontsize=8,
        labelcolor=TEXT_PRIMARY,
        handlelength=1,
        handleheight=1,
    )
    fig.tight_layout()
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, facecolor=SURFACE)
    plt.close(fig)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n", maxsplit=1)[0])
    parser.add_argument(
        "run_id", metavar="RUN_ID", help="run to plot (the new run in a comparison)"
    )
    parser.add_argument(
        "--compare", metavar="BASELINE_RUN_ID", help="baseline run to plot beside it"
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="PNG path (default under .ignore/ci-job-charts/)",
    )
    parser.add_argument(
        "--landscape",
        action="store_true",
        help="wide 16x8 in chart with jobs along the x axis, for slides (default: portrait)",
    )
    parser.add_argument("--label", help="legend label for RUN_ID (default 'Run <id>')")
    parser.add_argument(
        "--baseline-label", help="legend label for the baseline (default 'Run <id>')"
    )
    parser.add_argument(
        "--prefix",
        default=DEFAULT_PREFIX,
        help=f"only jobs whose name starts with this, prefix stripped (default {DEFAULT_PREFIX!r}; '' for all)",
    )
    parser.add_argument(
        "--repo", default=DEFAULT_REPO, help=f"OWNER/REPO (default {DEFAULT_REPO})"
    )
    opts = parser.parse_args(argv)

    new_run = fetch_run(opts.run_id, opts.repo)
    new = (opts.run_id, new_run, opts.label or f"Run {opts.run_id}")
    baseline = None
    if opts.compare:
        baseline_run = fetch_run(opts.compare, opts.repo)
        baseline = (
            opts.compare,
            baseline_run,
            opts.baseline_label or f"Run {opts.compare}",
        )

    for run_id, run, _ in filter(None, (baseline, new)):
        warning = rerun_warning(run_id, run)
        if warning:
            print(warning, file=sys.stderr)

    series = build_series(new, baseline, opts.prefix)
    for s in series:
        if not s.jobs:
            sys.exit(f"{s.label}: no finished jobs match prefix {opts.prefix!r}")
    out = opts.output or default_output(opts.run_id, opts.compare, opts.landscape)
    plot(series, opts.prefix, opts.landscape, out)
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
