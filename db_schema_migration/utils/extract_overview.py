import importlib
import inspect
import sys
from dataclasses import dataclass

# The class-based CorrectionBatch framework moved to the standalone
# db_change_framework package (see ../db_change_framework/README.md). It is not a
# dependency of this repo, so import it only if it happens to be installed —
# otherwise this generator still works for the legacy module-function
# corrections and the schema migrations that remain here.
try:
    from db_change_framework.tasks.base import CorrectionBatch
except ImportError:
    CorrectionBatch = None


@dataclass(frozen=True)
class _Kind:
    package: str  # e.g. "data_corrections" / "migrations"
    heading: str  # e.g. "Data corrections" / "Schema migrations"
    entry: str  # e.g. "Correction" / "Migration"
    output_template: str  # output filename template, takes {suffix}


_KINDS = {
    "correction_": _Kind(
        package="data_corrections",
        heading="Data corrections",
        entry="Correction",
        output_template="data_corrections/corrections_overview_{suffix}.md",
    ),
    "migration_": _Kind(
        package="migrations",
        heading="Schema migrations",
        entry="Migration",
        output_template="migrations/migration_overview_{suffix}.md",
    ),
}


def _resolve_kind(module_name: str) -> tuple[_Kind, str]:
    for prefix, kind in _KINDS.items():
        if module_name.startswith(prefix):
            return kind, module_name.removeprefix(prefix)
    # Non-numeric batch names (e.g. the framework's ``example_batch``) live
    # under data_corrections but carry no ``correction_``/``migration_``
    # prefix. Treat them as a data-corrections batch and use the full module
    # name as the overview suffix → ``corrections_overview_<name>.md``.
    return _KINDS["correction_"], module_name


def extract_overview(module_name: str) -> str:
    kind, _ = _resolve_kind(module_name)
    imported_module = importlib.import_module(f"{kind.package}.{module_name}")

    module_docstring = inspect.getdoc(imported_module)

    overview = f"## {kind.heading}: overview of {imported_module.__name__}\n\n"
    overview += f"{module_docstring}\n\n"

    batch_cls = _find_batch_class(imported_module)
    if batch_cls is not None:
        for idx, entry in enumerate(batch_cls.corrections, start=1):
            cls = type(entry)
            doc = (inspect.getdoc(cls) or "").replace("## ", "### ")
            overview += f"\n\n## {idx}. {kind.entry}: {cls.__name__}\n\n"
            overview += f"{doc}\n"
        return overview

    # Legacy path: pre-tasks modules define functions in-module.
    functions = inspect.getmembers(imported_module, inspect.isfunction)
    idx = 1
    for func_name, func in functions:
        if func.__module__ != imported_module.__name__ or func_name == "main":
            print(
                f"Skipping imported function: {func_name} from module: {func.__module__}"
            )
            continue
        func_docstring = inspect.getdoc(func)
        if not func_docstring:
            print(f"Function {func_name} has no docstring, skipping.")
            continue
        if func_docstring:
            func_docstring = func_docstring.replace("## ", "### ")
        overview += f"\n\n## {idx}. {kind.entry}: {func_name}\n\n"
        overview += f"{func_docstring}\n"
        idx += 1

    return overview


def _find_batch_class(module):
    if CorrectionBatch is None:
        return None
    for _, cls in inspect.getmembers(module, inspect.isclass):
        if cls is CorrectionBatch:
            continue
        if issubclass(cls, CorrectionBatch) and cls.__module__ == module.__name__:
            return cls
    return None


if __name__ == "__main__":
    module_name = sys.argv[1]
    kind, suffix = _resolve_kind(module_name)
    overview = extract_overview(module_name)
    output_path = kind.output_template.format(suffix=suffix)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(overview)
