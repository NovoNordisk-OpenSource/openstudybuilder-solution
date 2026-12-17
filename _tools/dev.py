#!/usr/bin/env python3
"""Run the api and frontend dev servers together; Ctrl+C stops both.

Usage: uv run poe dev [--api-port N] [--fe-port N]
The frontend is pointed at the chosen API port via its --api-port flag.
"""

import argparse
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--api-port", type=int, help="API port (default 8000)")
    parser.add_argument("--fe-port", type=int, help="frontend port (Vite default)")
    opts = parser.parse_args()

    api_cmd = ["uv", "run", "--quiet", "poe", "dev"]
    fe_cmd = ["npm", "run", "dev", "--"]
    if opts.api_port:
        api_cmd += ["--port", str(opts.api_port)]
        fe_cmd += ["--api-port", str(opts.api_port)]
    if opts.fe_port:
        fe_cmd += ["--port", str(opts.fe_port)]

    procs = [
        subprocess.Popen(api_cmd, cwd=ROOT / "api"),
        subprocess.Popen(fe_cmd, cwd=ROOT / "frontend"),
    ]

    def stop(*_):
        for proc in procs:
            if proc.poll() is None:
                proc.terminate()

    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)

    # Stop everything as soon as one server exits.
    while all(proc.poll() is None for proc in procs):
        time.sleep(0.5)
    stop()
    for proc in procs:
        proc.wait()
    return max(abs(proc.returncode or 0) for proc in procs)


if __name__ == "__main__":
    sys.exit(main())
