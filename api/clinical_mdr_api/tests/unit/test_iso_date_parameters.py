"""Every date and date-time path or query parameter must reject non-ISO input.

Pydantic reads numeric strings as Unix time: `0.5` became 1970-01-01T00:00:00.5Z
and `20240101` became 1970-08-23. The parameters are found through each app's
OpenAPI schema, so a new parameter without the ISO 8601 marker fails here.
"""

import re

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from clinical_mdr_api.main import app as main_app
from consumer_api.consumer_api import app as consumer_app

NOT_ISO = {"date": "0", "date-time": "0.5"}


def _date_parameters(app: FastAPI):
    for path, operations in app.openapi()["paths"].items():
        for method, operation in operations.items():
            for parameter in operation.get("parameters", []):
                schema = parameter.get("schema", {})
                formats = {schema.get("format")} | {
                    option.get("format") for option in schema.get("anyOf", [])
                }
                for fmt in formats & NOT_ISO.keys():
                    yield app, method, path, parameter["in"], parameter["name"], fmt


PARAMETERS = [*_date_parameters(main_app), *_date_parameters(consumer_app)]


@pytest.mark.parametrize(
    "app, method, path, location, name, fmt",
    PARAMETERS,
    ids=[f"{p[1].upper()} {p[2]} {p[4]}" for p in PARAMETERS],
)
def test_date_parameter_rejects_unix_time(app, method, path, location, name, fmt):
    value = NOT_ISO[fmt]
    url = re.sub(r"\{(\w+)\}", lambda m: value if m.group(1) == name else "1", path)
    params = {name: value} if location == "query" else None

    response = TestClient(app).request(method, url, params=params)

    assert response.status_code == 400, response.text
    fields = [detail["field"] for detail in response.json()["details"]]
    assert [location, name] in fields
