#!/usr/bin/env python3
"""Format files with each component's own formatter.

Agent-agnostic: used by pre-commit (file paths as arguments) and by the Claude
Code PostToolUse hook (tool-call JSON on stdin when no arguments are given).
Hook inputs can be structured file edits or raw apply_patch payloads.

- api/**/*.py  -> isort + black (via `uv run --no-sync`, needs `uv sync --group dev`)
- frontend/**  -> prettier (only if frontend/node_modules exists)

Best-effort: a missing tool or a formatter failure never blocks.
"""

import json
import os
import subprocess
import sys

from block_generated_files import edited_paths

FRONTEND_EXT = (".vue", ".js", ".ts", ".scss", ".css", ".json")
ROOT = (
    os.environ.get("CLAUDE_PROJECT_DIR")
    or subprocess.run(
        ["git", "rev-parse", "--show-toplevel"],
        capture_output=True,
        text=True,
        check=False,
    ).stdout.strip()
    or os.getcwd()
)


def run(cmd: list[str], cwd: str) -> None:
    try:
        subprocess.run(cmd, cwd=cwd, capture_output=True, timeout=120, check=False)
    except (OSError, subprocess.TimeoutExpired):
        pass


def format_files(paths: list[str]) -> None:
    api, frontend = [], []
    for path in paths:
        path = os.path.abspath(path)
        if not os.path.isfile(path):
            continue
        parts = os.path.relpath(path, ROOT).split(os.sep)
        if parts[0] == "api" and path.endswith(".py"):
            api.append(path)
        elif parts[0] == "frontend" and path.endswith(FRONTEND_EXT):
            frontend.append(path)

    if api:
        cwd = os.path.join(ROOT, "api")
        run(["uv", "run", "--no-sync", "isort", *api], cwd)
        run(["uv", "run", "--no-sync", "black", "-q", *api], cwd)
    if frontend and os.path.isdir(os.path.join(ROOT, "frontend", "node_modules")):
        run(
            ["npx", "--no-install", "prettier", "--write", *frontend],
            os.path.join(ROOT, "frontend"),
        )


if __name__ == "__main__":
    if len(sys.argv) > 1:
        format_files(sys.argv[1:])
    else:
        format_files(edited_paths(json.load(sys.stdin).get("tool_input")))
