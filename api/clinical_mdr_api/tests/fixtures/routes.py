import logging
from collections import defaultdict

import pytest
import starlette.routing
from fastapi.routing import iter_route_contexts

__all__ = ["main_app_all_route_paths"]

log = logging.getLogger(__name__)

# A Mapping type that returns a placeholder for missing keys
PARAMETER_DEFAULTS = defaultdict(
    lambda: "MISSING",
    codelist_uid="98765432101",
    catalogue_name="98765432102",
    study_number="98765432103",
    term_uid="98765432104",
    uid="98765432105",
    study_uid="98765432106",
    version="0.98765432107",
    field_name="uid",
    repeating="false",
    # /notifications/{serial_number:int} only routes digits.
    serial_number="98765432108",
)


@pytest.fixture(scope="session")
def main_app_all_route_paths(main_app) -> tuple[tuple[str, tuple[str, ...]], ...]:
    log.debug("Compiling a list of all route paths")

    paths = []
    # iter_route_contexts flattens included routers (FastAPI keeps them as
    # _IncludedRouter entries in app.routes) and gives each route its full path.
    for route in iter_route_contexts(main_app.routes):
        if isinstance(route.original_route, starlette.routing.Route):
            # path_format drops convertors such as {serial_number:int}.
            path = route.path_format.format_map(PARAMETER_DEFAULTS)
            paths.append((path, tuple(route.methods or [])))

    return tuple(paths)
