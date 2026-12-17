#!/usr/bin/env python3
"""Run a command from inside a component directory (pre-commit runs hooks from the git root).

Usage: run_in.py <component> <command...>

Filenames pre-commit appends are root-relative; they are rewritten relative to
<component> before the command runs.
"""
import os
import subprocess
import sys


def main() -> int:
    component, args = sys.argv[1], sys.argv[2:]

    root = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=True
    ).stdout.strip()
    cwd = os.path.join(root, component)
    prefix = component + os.sep

    cmd = [a[len(prefix):] if a.startswith(prefix) and os.path.exists(os.path.join(root, a)) else a for a in args]
    return subprocess.run(cmd, cwd=cwd, check=False).returncode


if __name__ == "__main__":
    sys.exit(main())
