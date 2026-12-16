---
name: osb-create-pr
description: "Creates a GitHub pull request for the current branch against origin/main, filling the repository's pull request template (.github/pull_request_template.md or .github/PULL_REQUEST_TEMPLATE/) when one exists. Drafts the title and body from the branch's commits and diff, asks for anything it cannot infer (e.g. the ADO work item ID), shows the draft, and only then pushes and opens the PR with gh. For a description only, without opening a PR, use /osb-summarize-pr."
---

# Create Pull Request

I'll open a pull request for the current branch, using the repository's PR template when there is one. Nothing is pushed or created until you approve the draft.

## Step 1 — Preflight

Run these from the repo root:

```bash
git branch --show-current
git fetch origin main --quiet && echo "fetch ok"
git status --short
git log --oneline origin/main..HEAD
git merge-base --is-ancestor origin/main HEAD && echo "up to date" || git rev-list --count HEAD..origin/main
gh pr view --json url,state 2>/dev/null
```

Stop and tell the user, without creating anything, when:

- the current branch is `main` or detached;
- the fetch failed (no `fetch ok`): `origin/main` may be stale, so the up-to-date check below proves nothing; report the error and ask whether to retry or continue on the local ref;
- `origin/main..HEAD` has no commits (nothing to propose);
- the branch is not up to date with `origin/main` (the `merge-base --is-ancestor` check failed): report how many commits it is behind and offer to merge `origin/main` into the branch. Merge only after the user agrees, stop and report on conflicts, and re-run the preflight afterwards;
- an open PR already exists for the branch (show its URL; offer to update its body instead).

If `git status --short` shows uncommitted changes, mention them and ask whether to continue without them; never commit on the user's behalf unless asked.

## Step 2 — Find the template

Check, in this order, and use the first that exists:

1. `.github/pull_request_template.md`

Use the `Read` tool to load it. If none exists, fall back to a plain body: a short summary, a bullet list of notable changes, and a "Testing" section.

## Step 3 — Understand the change

Read `git diff origin/main...HEAD --stat` and the commit messages; open individual diffs only where the summary is unclear. Group the change by top-level component (`api/`, `frontend/`, `db_schema_migration/`, …). For a branch spanning several components, `/osb-summarize-pr` produces a fuller per-component description you can reuse for the body.

## Step 4 — Fill the template

When a template exists you MUST keep its headings, comments, checklist items and ordering, replacing placeholder text with real content. Do not substitute a generic body, and do not delete checklist items.

For the current template:

- **First line (`# AB#12345`)** — replace `12345` with the ADO work item ID. Look for it in the branch name and commit messages (`AB#<digits>`). If it cannot be found, ask the user; never invent one. If the user has none, leave the line as `# AB#` and say so.
- **What & why** — one or two sentences on what changes and why, drawn from the commits and diff, followed by a bullet list of the changes (`- ` one per line, grouped by component when the branch spans several, each naming the file or area touched). Call out breaking changes to APIs, the data model or migrations here, and link related PRs if the user mentioned any.
- **Checklist** — tick (`- [x]`) only items you have verified:
  - ADO item: ticked once the ID is filled in;
  - `main` merged in with no conflicts: tick only when the Step 1 up-to-date check succeeded after a successful fetch; leave unticked if the user chose to continue on a stale or behind branch;
  - tests: tick only if you ran the relevant tests this session and they passed, and add the exact command and result to the body. Otherwise leave it unticked and say what was not run;
  - breaking changes: tick when the body states them or says there are none.
  Leave anything unverified unticked rather than guessing.

If the template carries a validation-evidence section, use the component's documented test commands (`uv run poe testunit`, `npm run lint`, …), run the relevant ones when feasible, and record each exact command with its result.

## Step 5 — Title

Present tense, imperative, under about 70 characters, matching the repo's commit style ("Add study epoch filter"). Prefix nothing unless the branch or commits already use a convention.

## Step 6 — Confirm

Show the user the title and full body, then ask (AskUserQuestion) how to proceed:

- **Create PR** — ready for review
- **Create as draft**
- **Edit first** — the user gives changes; revise and ask again

## Step 7 — Push and create

Only after approval:

```bash
git push -u origin HEAD
gh pr create --base main --title "<title>" --body-file <tmpfile> [--draft]
```

Write the body to a temporary file and pass `--body-file` so Markdown, backticks and the `#` first line survive shell quoting; delete the file afterwards. Never force-push. Print the PR URL when done.

## Rules

- Never push, create or edit a PR before the user approves the draft in Step 6.
- Never invent an ADO work item ID, test results, or ticked checklist items.
- Target `main` unless the user names another base.
- Do not add a co-author trailer or tool signature to the PR body.
