#!/usr/bin/env python3
"""Reject generated-file edits from structured inputs or raw apply_patch payloads.

Exit 2 feeds stderr back to the agent.
"""

import json
import os
import sys


def edited_paths(tool_input: object) -> list[str]:
    """Read every source and destination path without interpreting patch content."""
    if tool_input is None:
        return []
    if isinstance(tool_input, dict):
        path = tool_input.get("file_path") or ""
        if not isinstance(path, str):
            raise TypeError("file_path must be a string")
        return [path] if path else []
    if not isinstance(tool_input, str):
        raise TypeError("tool_input must be a dictionary or an apply_patch string")
    lines = tool_input.strip().splitlines()
    if not lines or lines[0] != "*** Begin Patch" or lines[-1] != "*** End Patch":
        raise ValueError(
            "Unsupported string tool_input: expected an apply_patch payload"
        )
    prefixes = (
        "*** Add File: ",
        "*** Update File: ",
        "*** Delete File: ",
        "*** Move to: ",
    )
    paths = [
        line[len(prefix) :].strip()
        for line in lines
        for prefix in prefixes
        if line.startswith(prefix)
    ]
    if not paths or any((not path for path in paths)):
        raise ValueError("apply_patch payload must contain nonempty file paths")
    return paths


if __name__ == "__main__":
    data = json.load(sys.stdin)
    for path in edited_paths(data.get("tool_input")):
        name = os.path.basename(path)
        if name == "openapi.json":
            print(
                "openapi.json is generated - never hand-edit. From api/ run: `uv run poe openapi` (main) or `uv run poe extensions-openapi` (extensions).",
                file=sys.stderr,
            )
            sys.exit(2)
        if name in ("uv.lock", "package-lock.json"):
            print(
                f"{name} is generated - change the manifest and run `uv lock`/`npm install` instead.",
                file=sys.stderr,
            )
            sys.exit(2)
