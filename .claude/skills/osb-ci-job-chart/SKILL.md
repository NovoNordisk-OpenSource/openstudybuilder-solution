---
name: osb-ci-job-chart
description: "Plots when each CI job finishes in a 'PR required checks' run, either one run alone or a baseline run beside a new one, using _tools/ci_job_chart.py. Use before and after a significant CI change (sharding, new or removed jobs, changed needs, runner or cache changes) to show its effect per job, e.g. for a PR description. Covers picking comparable runs and the traps that make a chart misleading."
---

# CI job chart

I'll chart the jobs of a CI run with [`_tools/ci_job_chart.py`](../../../_tools/ci_job_chart.py): one run, or a baseline run and a new run side by side. Each bar is the wait since the first selected job started (lighter, only drawn when over 30s) followed by the job itself (darker). Jobs are sorted by finish time, latest first, so the jobs that hold up the run are at the top (or left).

## Step 1: Pick the runs

All PR checks run in the "PR required checks" workflow (ID `11526597`, `pr-required-checks.yml`). It runs on pull requests, so list runs by PR branch:

```bash
GH_HOST=novonordisk.ghe.com gh run list -R rnd/osb-public --workflow 11526597 \
  --branch <branch> -L 10 --json databaseId,conclusion,attempt,createdAt,displayTitle
```

- **New run:** the latest run on the branch with the CI change.
- **Baseline:** a recent run from before the change, on another branch. It should be fully green (`conclusion: success`), attempt 1, and from a PR that touched the same component, otherwise its jobs were skipped by the path filter and there is nothing to compare. If the user names the runs, use those.
- Check `attempt` on both. See the traps below.

## Step 2: Render

From the repo root:

```bash
uv run _tools/ci_job_chart.py NEW_RUN_ID --compare BASELINE_RUN_ID \
  --baseline-label 'Nov 13' --label 'PR #421'
```

- Leave out `--compare` to plot a single run.
- `--landscape` gives a wide chart (fixed 16x8 in, jobs along the x axis), suited to slides and wide screens. The default portrait layout (jobs down the y axis) grows taller with the job count and stays readable when scaled down to a PR description or a narrow window. Render both when unsure.
- `--prefix` selects jobs by name prefix and strips it from the labels. The default `'api / '` covers the API jobs; use e.g. `'verifications / '` for another component, or `''` for every job in the run.
- `-o` sets the output. The default is `.ignore/ci-job-charts/<run>[-vs-<baseline>][-landscape].png` (gitignored).
- Labels default to `Run <id>`; short human labels (a date, a PR number) read better in the title and legend.
- `uv run` installs matplotlib for the script from its inline metadata. The api environment is not involved. `GH_HOST` defaults to `novonordisk.ghe.com`.

## Step 3: Look at the PNG

Open the PNG with Read before reporting anything. Check that labels are not clipped or overlapping, that the subtitle shows the expected run IDs, branches and wall clocks, and that the bars agree with what the run page shows (the longest job, the last finish). If something looks off, check the traps below before changing the layout.

## Traps

- **Re-runs.** When `attempt` is above 1, jobs that were not re-run keep the first attempt's times, so a job can appear to wait over an hour and the span is wrong. The script warns on stderr and marks the subtitle. Pick an attempt-1 run instead whenever one exists.
- **Renamed jobs do not pair up.** Bars pair by job name after the prefix is stripped. A shard that was split or renamed (`test-unit` becoming `test-unit (unit)` and `test-unit (auth)`) shows as separate single bars. That is correct, but say so when describing the chart, e.g. "test-unit was one job before, four now".
- **Skipped jobs are left out**, as are jobs that never started or never finished. A job missing from one side may simply have been skipped there.
- **Failed runs can end early.** Matrix fail-fast cancels sibling shards, so a failed run's span is shorter than a full run's. Non-success conclusions are written at the end of the bar; do not use such a run as a baseline.
- **Wait is relative to the first selected job**, not the run start. Jobs outside the prefix (`changes`, other components) do not move the zero point.
