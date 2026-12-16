#!/usr/bin/env python3
"""Start mcp-neo4j-cypher against the same database the API uses.

Reads NEO4J_DSN (bolt://user:password@host:port/database) from the environment or
api/.env, parsed the way common/database.py parses it: the database name is the DSN
path (default "neo4j"), the user defaults to "neo4j". NEO4J_DATABASE is deprecated in
the API and is ignored here too.

`--dry-run` prints the resolved connection (password shown only as set/empty) and exits.
"""

import os
import pathlib
import shutil
import sys
from urllib.parse import unquote, urlsplit

ROOT = pathlib.Path(__file__).resolve().parents[1]
SERVER = "mcp-neo4j-cypher@0.6.0"
SCHEMES = ("bolt", "neo4j", "bolt+s", "neo4j+s", "bolt+ssc", "neo4j+ssc")
DSN_VARIABLE = "NEO4J_DSN"
DOTENV = ROOT / "api" / ".env"


def read_dotenv(path):
    values = {}
    if not path.is_file():
        return values
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip().removeprefix("export ").strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        values[key] = value
    return values


def find_dsn():
    dotenv = read_dotenv(DOTENV)
    for origin, source in (("environment", os.environ), ("api/.env", dotenv)):
        if source.get(DSN_VARIABLE):
            return DSN_VARIABLE, origin, source[DSN_VARIABLE]
    hint = (
        "api/.env exists but does not set NEO4J_DSN."
        if DOTENV.is_file()
        else "api/.env is missing: copy api/.env.example to api/.env and fill it in."
    )
    sys.exit(f"neo4j MCP: NEO4J_DSN is not set. {hint} (Or export NEO4J_DSN.)")


name, origin, dsn = find_dsn()
if "<" in dsn or ">" in dsn:
    sys.exit(
        f"neo4j MCP: {name} from {origin} still contains a placeholder "
        "(e.g. <your-neo4j-password>). Replace it with the real value."
    )

parts = urlsplit(dsn)
if parts.scheme not in SCHEMES:
    sys.exit(f"neo4j MCP: unsupported scheme in {name}: {parts.scheme!r}")
uri = f"{parts.scheme}://{parts.hostname or 'localhost'}:{parts.port or 7687}"
username = unquote(parts.username) if parts.username else "neo4j"
database = parts.path.lstrip("/") or "neo4j"
has_password = bool(parts.password)

if "--dry-run" in sys.argv:
    print(f"api/.env: {'found' if DOTENV.is_file() else 'missing'}")
    print(f"source={name} ({origin})")
    print(f"NEO4J_URI={uri}")
    print(f"NEO4J_USERNAME={username}")
    print(f"NEO4J_DATABASE={database}")
    print(f"NEO4J_PASSWORD={'(set)' if has_password else '(empty)'}")
    sys.exit(0)

if not shutil.which("uvx"):
    sys.exit(
        "neo4j MCP: 'uvx' was not found on PATH. Install uv "
        "(https://docs.astral.sh/uv/getting-started/installation/)."
    )

os.execvpe(
    "uvx",
    ["uvx", SERVER, "--transport", "stdio", "--read-only"],
    {
        **os.environ,
        "NEO4J_URI": uri,
        "NEO4J_USERNAME": username,
        "NEO4J_PASSWORD": unquote(parts.password) if parts.password else "",
        "NEO4J_DATABASE": database,
    },
)
