#!/usr/bin/env python3
"""PreToolUse hook for Bash: block destructive commands (exit 2 feeds stderr back to the agent)."""

import json
import re
import sys

RULES = [
    (
        r"\bgit\s+push\b[^;&|]*(--force(?!-with-lease)\b|\s-f\b|\s\+\S)",
        "force-push is blocked; use --force-with-lease only with explicit user approval",
    ),
    (
        r"\brm\s+(-\w*[rR]\w*\s+(-\w+\s+)*|--recursive\s+)(/|~|\$HOME|\.|\*)(\s|$)",
        "recursive delete of root/home/cwd is blocked",
    ),
    (r"\bgit\s+reset\s+--hard\b", "git reset --hard discards work; ask the user first"),
    (
        r"(>|>>|\btee\b[^|;&]*|\bsed\s+-i\S*[^|;&]*)\s*\S*\.env(\.local|\.production)?(\s|$)",
        "writing to .env files is blocked; edit them manually",
    ),
]

command = (json.load(sys.stdin).get("tool_input") or {}).get("command") or ""
for pattern, message in RULES:
    if re.search(pattern, command):
        print(f"Blocked: {message}.", file=sys.stderr)
        sys.exit(2)
