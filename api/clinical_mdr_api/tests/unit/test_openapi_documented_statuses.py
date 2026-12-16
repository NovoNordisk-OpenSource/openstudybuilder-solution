"""The generated spec must declare every status the routes actually return.

Reads the committed `openapi.json` rather than building the app, so the test
needs no database and no running API.
"""

import json
from pathlib import Path

import pytest

OPENAPI_PATH = Path(__file__).parents[3] / "openapi.json"
OPENAPI = json.loads(OPENAPI_PATH.read_text(encoding="utf-8"))

SYNTAX_TYPES_WITH_PRE_INSTANCES = [
    "activity-instruction",
    "criteria",
    "endpoint",
    "footnote",
    "objective",
]
SYNTAX_TYPES = [*SYNTAX_TYPES_WITH_PRE_INSTANCES, "timeframe"]


def _template_uid_param(syntax_type: str) -> str:
    return "{" + syntax_type.replace("-", "_") + "_template_uid}"


# Routes that raise AlreadyExistsException on a uniqueness conflict.
ROUTES_DECLARING_409 = [
    ("/activity-instance-classes", "post"),
    ("/concepts/activities/activity-groups", "post"),
    ("/concepts/activities/activity-sub-groups", "post"),
    ("/ct/paired-codelists", "post"),
    # Edit rejects a compound name already in use.
    ("/concepts/compounds/{compound_uid}", "patch"),
    # Template edit rejects a name already used in the library.
    *(
        (f"/{syntax_type}-templates/{_template_uid_param(syntax_type)}", "patch")
        for syntax_type in SYNTAX_TYPES
    ),
    # Pre-instance create rejects a name that already exists.
    *(
        (
            f"/{syntax_type}-templates/{_template_uid_param(syntax_type)}/pre-instances",
            "post",
        )
        for syntax_type in SYNTAX_TYPES_WITH_PRE_INSTANCES
    ),
]


@pytest.mark.parametrize("path,method", ROUTES_DECLARING_409)
def test_conflict_status_is_documented(path: str, method: str):
    responses = OPENAPI["paths"][path][method]["responses"]
    assert (
        "409" in responses
    ), f"{method.upper()} {path} returns 409 but does not document it"


# Routes that raise NotFoundException.
ROUTES_DECLARING_404 = [
    # Removing a term the codelist does not have.
    ("/ct/codelists/{codelist_uid}/terms/{term_uid}", "delete"),
]


@pytest.mark.parametrize("path,method", ROUTES_DECLARING_404)
def test_not_found_status_is_documented(path: str, method: str):
    responses = OPENAPI["paths"][path][method]["responses"]
    assert (
        "404" in responses
    ), f"{method.upper()} {path} returns 404 but does not document it"
