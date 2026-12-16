"""Validate the sharded test matrices without importing or collecting test modules."""

import re
import shlex
import sys
import tomllib
from dataclasses import dataclass
from fnmatch import fnmatchcase
from pathlib import Path

import yaml


@dataclass(frozen=True)
class ShardedSuite:
    """Test roots one sharded job must cover, relative to `api/`."""

    roots: tuple[str, ...]
    # Test files under these run in a separate step; no shard may select them.
    separate: tuple[str, ...] = ()


# Workflow job name -> the suite its matrix partitions.
SUITES = {
    "test-integration": ShardedSuite(roots=("clinical_mdr_api/tests/integration",)),
    "test-consumer-api": ShardedSuite(
        roots=("consumer_api/tests", "common/tests/unit"),
        separate=("consumer_api/tests/auth",),
    ),
}


def resolve_selector(value: str, api_root: Path, roots: list[Path]) -> Path:
    if (
        not value
        or value.startswith(("-", "~"))
        or "::" in value
        or any(character in value for character in "*?[]${}`;|&<>()\\\n\r")
    ):
        raise ValueError(f"Unsupported selector: {value!r}")
    path = (api_root / value).resolve()
    if not any(path.is_relative_to(root) for root in roots):
        raise ValueError(f"Selector is outside the test roots: {value}")
    if not path.exists():
        raise ValueError(f"Selector does not exist: {value}")
    if not path.is_file() and not path.is_dir():
        raise ValueError(f"Selector is not a file or directory: {value}")
    return path


def validate_shards(repo_root: Path, job: str = "test-integration") -> dict[str, int]:
    suite = SUITES[job]
    api_root = repo_root.resolve() / "api"
    roots = [api_root / root for root in suite.roots]
    separate = [api_root / path for path in suite.separate]
    workflow_path = repo_root / ".github/workflows/api-build.yml"
    workflow = yaml.safe_load(workflow_path.read_text(encoding="utf-8"))
    try:
        matrix = workflow["jobs"][job]["strategy"]["matrix"]
    except (KeyError, TypeError) as error:
        raise ValueError(f"Missing static {job} matrix") from error
    if (
        not isinstance(matrix, dict)
        or set(matrix) != {"include"}
        or not isinstance(matrix["include"], list)
        or not matrix["include"]
    ):
        raise ValueError(f"The {job} matrix must contain only a nonempty include list")

    config = tomllib.loads((api_root / "pyproject.toml").read_text(encoding="utf-8"))
    patterns = (
        config.get("tool", {})
        .get("pytest", {})
        .get("ini_options", {})
        .get("python_files", ["test_*.py", "*_test.py"])
    )
    if isinstance(patterns, str):
        patterns = patterns.split()
    if not isinstance(patterns, list) or not all(
        isinstance(pattern, str) and pattern for pattern in patterns
    ):
        raise ValueError("python_files must contain filename patterns")
    discovered = sorted(
        path
        for root in roots
        for path in root.rglob("*.py")
        if path.name != "conftest.py"
        and any(fnmatchcase(path.name, pattern) for pattern in patterns)
    )
    files = [
        path
        for path in discovered
        if not any(path.is_relative_to(directory) for directory in separate)
    ]
    if not files:
        raise ValueError(f"No {job} test files were discovered")

    owners: dict[Path, list[str]] = {path: [] for path in discovered}
    counts: dict[str, int] = {}
    errors = []
    for entry in matrix["include"]:
        if not isinstance(entry, dict) or set(entry) != {"shard", "paths"}:
            raise ValueError(f"Malformed shard entry: {entry!r}")
        name = entry["shard"]
        if not isinstance(name, str) or not re.fullmatch(
            r"[A-Za-z0-9][A-Za-z0-9_-]*", name
        ):
            raise ValueError(f"Invalid shard name: {name!r}")
        if name in counts:
            raise ValueError(f"Duplicate shard name: {name}")
        if not isinstance(entry["paths"], str):
            raise ValueError(f"{name}: paths must be a string")
        includes = []
        excludes = []
        for argument in shlex.split(entry["paths"]):
            if argument.startswith("--ignore="):
                excludes.append(
                    resolve_selector(argument.split("=", 1)[1], api_root, roots)
                )
            else:
                includes.append(resolve_selector(argument, api_root, roots))
        if not includes:
            raise ValueError(f"{name}: no include paths")
        for index, selection in enumerate(includes):
            for previous in includes[:index]:
                if selection.is_relative_to(previous) or previous.is_relative_to(
                    selection
                ):
                    raise ValueError(
                        f"{name}: overlapping include paths: "
                        f"{previous.relative_to(api_root)}, {selection.relative_to(api_root)}"
                    )
        counts[name] = 0
        for path in discovered:
            if any(
                path.is_relative_to(selection) for selection in includes
            ) and not any(path.is_relative_to(selection) for selection in excludes):
                owners[path].append(name)
                if path in files:
                    counts[name] += 1
        if not counts[name]:
            errors.append(f"{name}: selects no test files")

    for path, names in owners.items():
        relative = path.relative_to(api_root).as_posix()
        if path not in files:
            if names:
                errors.append(f"Runs separately: {relative}: {', '.join(names)}")
        elif not names:
            errors.append(f"Unassigned: {relative}")
        elif len(names) != 1:
            errors.append(f"Multiple owners: {relative}: {', '.join(names)}")
    if errors:
        raise ValueError("\n".join(errors))
    return counts


def main() -> int:
    repo_root = Path(__file__).resolve().parents[1]
    for job in SUITES:
        try:
            counts = validate_shards(repo_root, job)
        except (OSError, ValueError, yaml.YAMLError) as error:
            print(f"{job} shard validation failed:\n{error}", file=sys.stderr)
            return 1
        for name, count in counts.items():
            print(f"{job} {name}: {count} test files")
        print(
            f"PASS {job}: {sum(counts.values())} test files in {len(counts)} shards, "
            "exactly once"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
