"""
Tests for /standards/sponsor-models/imports endpoints.

The tests run in order and share one database: the first import publishes a schema
version, the later ones build on it.
"""

import json
import logging
import time
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from neomodel import db

from clinical_mdr_api.main import app
from clinical_mdr_api.models.standard_data_models.data_model_ig import DataModelIG
from clinical_mdr_api.models.standard_data_models.sponsor_model_import import (
    SponsorModelImportInfo,
)
from clinical_mdr_api.models.standard_data_models.sponsor_model_schema import (
    SponsorModelSchemaCreateInput,
)
from clinical_mdr_api.services.standard_data_models.sponsor_model_dataset_variable import (
    SponsorModelDatasetVariableService,
)
from clinical_mdr_api.services.standard_data_models.sponsor_model_import import (
    SponsorModelImportService,
)
from clinical_mdr_api.services.standard_data_models.sponsor_model_schema import (
    SponsorModelSchemaService,
)
from clinical_mdr_api.tests.integration.utils.api import (
    inject_and_clear_db,
    inject_base_data,
)
from clinical_mdr_api.tests.integration.utils.utils import CT_CODELIST_UIDS, TestUtils
from clinical_mdr_api.tests.utils.checks import assert_response_status_code
from common.exceptions import AlreadyExistsException

log = logging.getLogger(__name__)

FIXTURES = (
    Path(__file__).parents[3]
    / "unit/domain/standard_data_models/sponsor_model_import/fixtures"
)
BASE_URL = "/standards/sponsor-models"
DOMAIN_CODELIST_UID = CT_CODELIST_UIDS.domain
IG_VERSION = "3.3"
CT_CODELIST_SUBMISSION_VALUE = "TESTNY"

data_model_ig: DataModelIG
yes_no_codelist_uid: str

DATASET_HEADER = (
    "basic_std,Table,Label,Class,Structure,Keys,comment,enrich_build_order,Date"
)
VARIABLE_HEADER = (
    "basic_std,table,column,label,order,xmlcodelist,xmlcodelist_multi,term,"
    "xmlcodelistvalues,role"
)
DATASET_ROWS = [
    "Y,AE,Adverse Events,EVENTS,One per event,STUDYID USUBJID,AE comment,10,2018-11-20",
    "Y,DM,Demographics,SPECIAL PURPOSE,One per subject,STUDYID USUBJID,DM comment,20,2018-11-21",
    ",ZZ,Sponsor Domain Z,FINDINGS,One per z,STUDYID,ZZ comment,30,2020-01-01",
]
VARIABLE_ROWS = [
    "Y,AE,STUDYID,Study Identifier,1,,,,,Identifier",
    f"Y,AE,AETERM,Reported Term,2,{CT_CODELIST_SUBMISSION_VALUE},,,Y|U,Topic",
    "Y,DM,USUBJID,Unique Subject,1,,,,,Identifier",
    "Y,DM,SEX,Sex,2,,,,,Qualifier",
    ",ZZ,ZZTERM,Z Term,1,NOSUCHLIST,,,,Topic",
]


@pytest.fixture(scope="module")
def api_client(test_data):
    yield TestClient(app)


@pytest.fixture(scope="module")
def test_data():
    inject_and_clear_db("sponsor-model-imports.api")
    inject_base_data()

    global data_model_ig
    global yes_no_codelist_uid

    data_model = TestUtils.create_data_model(name="DataModelForImport")
    data_model_ig = TestUtils.create_data_model_ig(
        name="IGForImport",
        version_number=IG_VERSION,
        implemented_data_model=data_model.uid,
    )
    TestUtils.create_data_model_catalogue(name=data_model_ig.uid)
    codelist = TestUtils.create_ct_codelist(
        name="Test yes no",
        submission_value=CT_CODELIST_SUBMISSION_VALUE,
        extensible=True,
        approve=True,
    )
    yes_no_codelist_uid = codelist.codelist_uid
    for submission_value in ("Y", "UNKNOWN"):
        TestUtils.create_ct_term(
            codelist_uid=yes_no_codelist_uid, submission_value=submission_value
        )
    yield


def _csv(header: str, rows: list[str]) -> bytes:
    return ("\n".join([header, *rows]) + "\n").encode("utf-8")


def _info(version: str, **extra) -> dict[str, Any]:
    return {
        "ig_uid": data_model_ig.uid,
        "ig_version_number": IG_VERSION,
        "sponsor_model_version_number": version,
        **extra,
    }


def _model_name(version: str) -> str:
    return f"{data_model_ig.uid.lower()}_mastermodel_{IG_VERSION}_NN{int(version):02}"


def _post(
    api_client,
    path: str,
    version: str,
    datasets: bytes | None = None,
    variables: bytes | None = None,
    new_fields: list[dict[str, Any]] | None = None,
    fingerprint: str | None = None,
    info: dict[str, Any] | None = None,
):
    data = {"model_info": json.dumps(info or _info(version))}
    if new_fields is not None:
        data["new_fields"] = json.dumps(new_fields)
    if fingerprint is not None:
        data["analysis_fingerprint"] = fingerprint
    return api_client.post(
        f"{BASE_URL}/imports{path}",
        data=data,
        files={
            "datasets_file": (
                "datasets.csv",
                _csv(DATASET_HEADER, DATASET_ROWS) if datasets is None else datasets,
                "text/csv",
            ),
            "variables_file": (
                "variables.csv",
                (
                    _csv(VARIABLE_HEADER, VARIABLE_ROWS)
                    if variables is None
                    else variables
                ),
                "text/csv",
            ),
        },
    )


def _analyze(api_client, version: str, **kwargs) -> dict[str, Any]:
    response = _post(api_client, "/analysis", version, **kwargs)
    assert_response_status_code(response, 200)
    return response.json()


def _import(api_client, version: str, **kwargs) -> dict[str, Any]:
    """Start an import and return the finished job."""
    analysis = _analyze(
        api_client,
        version,
        **{k: v for k, v in kwargs.items() if k != "fingerprint"},
    )
    response = _post(
        api_client,
        "",
        version,
        fingerprint=kwargs.get("fingerprint") or analysis["analysis_fingerprint"],
        **{k: v for k, v in kwargs.items() if k != "fingerprint"},
    )
    assert_response_status_code(response, 202)
    return _wait_for_job(api_client, response.json()["uid"])


def _wait_for_job(api_client, job_uid: str) -> dict[str, Any]:
    deadline = time.monotonic() + 300
    while True:
        response = api_client.get(f"/jobs/{job_uid}")
        assert_response_status_code(response, 200)
        job = response.json()
        if job["status"] != "RUNNING":
            return job
        assert time.monotonic() < deadline, "Import job did not finish in time"
        time.sleep(0.2)


def _publish_schema(api_client, version: int) -> None:
    response = api_client.post(
        f"{BASE_URL}/schema",
        json={
            "schema_version": version,
            "schema": (FIXTURES / f"sponsor.v{version}.yaml").read_text(),
        },
    )
    assert response.status_code in (200, 201), response.text


def _models(api_client) -> list[dict[str, Any]]:
    response = api_client.get(f"{BASE_URL}/models", params={"page_size": 0})
    assert_response_status_code(response, 200)
    return response.json()["items"]


def _datasets(api_client, model_name: str) -> list[dict[str, Any]]:
    response = api_client.get(
        f"{BASE_URL}/datasets",
        params={"sponsor_model_name": model_name, "page_size": 0},
    )
    assert_response_status_code(response, 200)
    return response.json()["items"]


def _variables(api_client, version: str) -> list[dict[str, Any]]:
    response = api_client.get(
        f"{BASE_URL}/dataset-variables",
        params={
            "sponsor_model_name": _model_name(version),
            "sponsor_model_version": str(int(version)),
            "page_size": 0,
        },
    )
    assert_response_status_code(response, 200)
    return response.json()["items"]


def _domain_term_values(api_client) -> list[str]:
    response = api_client.get(
        f"/ct/codelists/{DOMAIN_CODELIST_UID}/terms", params={"page_size": 0}
    )
    assert_response_status_code(response, 200)
    return [item["submission_value"] for item in response.json()["items"]]


def _schema_exists(api_client, version: int) -> bool:
    response = api_client.get(f"{BASE_URL}/schema/{version}")
    return response.status_code == 200


DATE_FIELD = {
    "entity": "dataset",
    "source_field": "Date",
    "api_field": "date",
    "type": "string",
}


def test_analysis_needs_a_published_schema(api_client):
    analysis = _analyze(api_client, "1")

    assert analysis["can_commit"] is False
    assert [e["code"] for e in analysis["errors"]] == ["no_schema"]


def test_analysis_reports_the_undeclared_column_and_the_first_version(api_client):
    _publish_schema(api_client, 1)
    _publish_schema(api_client, 2)

    analysis = _analyze(api_client, "1")

    assert analysis["errors"] == []
    assert analysis["sponsor_model_name"] == _model_name("1")
    assert analysis["latest_schema_version"] == 2
    assert [(c["entity"], c["header"]) for c in analysis["undeclared_columns"]] == [
        ("dataset", "Date")
    ]
    assert analysis["undeclared_columns"][0]["default_api_field"] == "date"
    assert analysis["uncovered_columns"] == analysis["undeclared_columns"]
    assert analysis["can_commit"] is False
    assert analysis["analysis_fingerprint"]
    assert analysis["dataset_count"] == 3
    assert analysis["variable_count"] == 5
    assert analysis["domain_terms_to_create"] == 1
    assert analysis["diff"]["previous_model_name"] is None
    assert analysis["diff"]["datasets"]["new_count"] == 3
    assert analysis["diff"]["dataset_variables"]["new_count"] == 5
    unresolved = [
        w for w in analysis["warnings"] if w["code"] == "unresolved_ct_reference"
    ]
    assert len(unresolved) == 1
    assert "NOSUCHLIST" in unresolved[0]["message"]
    assert unresolved[0]["row"] == 6


def test_analysis_with_definition_publishes_next_schema_version(api_client):
    analysis = _analyze(api_client, "1", new_fields=[DATE_FIELD])

    assert analysis["uncovered_columns"] == []
    assert analysis["can_commit"] is True
    assert analysis["creates_new_schema_version"] is True
    assert analysis["target_schema_version"] == 3


def test_import_first_version_publishes_schema_and_creates_everything(api_client):
    job = _import(api_client, "1", new_fields=[DATE_FIELD])

    assert job["status"] == "COMPLETED", job["response"]
    result = job["response"]
    assert result["sponsor_model_name"] == _model_name("1")
    assert result["schema_version"] == 3
    assert result["created_schema_version"] is True
    assert (result["dataset_count"], result["variable_count"]) == (3, 5)
    assert result["domain_terms_created"] == 1
    assert result["warning_count"] == 1

    model = next(m for m in _models(api_client) if m["name"] == _model_name("1"))
    assert model["schema_version"] == 3
    assert model["status"] == "Final"

    schema = api_client.get(f"{BASE_URL}/schema/3").json()["schema"]
    assert schema["schema_version"] == 3
    extensible = schema["entities"]["dataset"]["extensible"]
    assert extensible[-1]["api_field"] == "date"
    assert extensible[-1]["source_field"] == "Date"

    datasets = {d["uid"]: d for d in _datasets(api_client, _model_name("1"))}
    assert set(datasets) == {"AE", "DM", "ZZ"}
    assert datasets["AE"]["date"] == "2018-11-20"
    assert datasets["AE"]["enrich_build_order"] == 10
    assert datasets["AE"]["keys"] and set(datasets["AE"]["keys"]) == {
        "STUDYID",
        "USUBJID",
    }
    assert datasets["ZZ"]["is_basic_std"] is False

    variables = {
        (v["dataset"]["uid"], v["uid"]): v for v in _variables(api_client, "1")
    }
    assert len(variables) == 5
    aeterm = variables[("AE", "AETERM")]
    assert [c["submission_value"] for c in aeterm["referenced_codelists"]] == [
        CT_CODELIST_SUBMISSION_VALUE
    ]
    assert sorted(t["submission_value"] for t in aeterm["referenced_terms"]) == [
        "UNKNOWN",
        "Y",
    ]
    assert variables[("AE", "STUDYID")]["dataset"]["ordinal"] == 1
    assert variables[("ZZ", "ZZTERM")]["referenced_codelists"] == []

    assert "ZZ" in _domain_term_values(api_client)


def test_published_schema_yaml_can_be_downloaded_with_its_comments(api_client):
    response = api_client.get(f"{BASE_URL}/schema/3/yaml")

    assert_response_status_code(response, 200)
    assert response.headers["content-type"].startswith("application/yaml")
    assert 'filename="sponsor.v3.yaml"' in response.headers["content-disposition"]
    text = response.text
    assert text.startswith("# Sponsor library field schema - version 3.")
    assert "# Changes from v2 -> v3" in text
    assert "# Changes from v1 (SDTMIG 3.2) -> v2 (SDTMIG 3.3):" in text
    assert_response_status_code(api_client.get(f"{BASE_URL}/schema/99/yaml"), 404)


def test_second_version_with_the_same_files_changes_nothing(api_client):
    analysis = _analyze(api_client, "2")

    assert analysis["errors"] == []
    assert analysis["undeclared_columns"] == []
    assert analysis["latest_schema_version"] == 3
    assert analysis["target_schema_version"] == 3
    assert analysis["creates_new_schema_version"] is False
    assert analysis["domain_terms_to_create"] == 0
    assert analysis["domain_terms_existing"] == 1
    diff = analysis["diff"]
    assert diff["previous_model_name"] == _model_name("1")
    assert diff["previous_version_number"] == 1
    for entity in ("datasets", "dataset_variables"):
        counts = {
            key: diff[entity][f"{key}_count"]
            for key in ("new", "changed", "removed", "reordered")
        }
        assert counts == {"new": 0, "changed": 0, "removed": 0, "reordered": 0}, (
            entity,
            diff[entity]["changed_items"],
        )
    assert diff["datasets"]["unchanged_count"] == 3
    assert diff["dataset_variables"]["unchanged_count"] == 5


def test_second_version_is_imported_without_a_new_schema_version(api_client):
    job = _import(api_client, "2")

    assert job["status"] == "COMPLETED", job["response"]
    assert job["response"]["schema_version"] == 3
    assert job["response"]["created_schema_version"] is False
    assert job["response"]["domain_terms_created"] == 0
    assert not _schema_exists(api_client, 4)
    model = next(m for m in _models(api_client) if m["name"] == _model_name("2"))
    assert model["schema_version"] == 3
    assert len(_datasets(api_client, _model_name("2"))) == 3
    assert len(_variables(api_client, "2")) == 5
    assert _domain_term_values(api_client).count("ZZ") == 1


def test_diff_counts_new_changed_removed_and_reordered(api_client):
    datasets = [
        DATASET_ROWS[0].replace("AE comment", "AE comment CHANGED"),
        DATASET_ROWS[1],
        DATASET_ROWS[2],
        "Y,LB,Laboratory,FINDINGS,One per test,STUDYID,LB comment,40,2020-02-02",
    ]
    variables = [
        VARIABLE_ROWS[0].replace(",1,", ",5,", 1),
        VARIABLE_ROWS[1],
        VARIABLE_ROWS[3].replace("Qualifier", "Result Qualifier"),
        VARIABLE_ROWS[4],
        "Y,LB,LBTEST,Test,1,,,,,Topic",
    ]

    analysis = _analyze(
        api_client,
        "3",
        datasets=_csv(DATASET_HEADER, datasets),
        variables=_csv(VARIABLE_HEADER, variables),
    )

    assert analysis["errors"] == []
    diff = analysis["diff"]
    assert diff["previous_model_name"] == _model_name("2")
    ds = diff["datasets"]
    assert (ds["new_count"], ds["changed_count"], ds["unchanged_count"]) == (1, 1, 2)
    assert ds["new_items"][0]["key"] == ["LB"]
    assert ds["changed_items"][0]["changes"] == [
        {"field": "comment", "old": "AE comment", "new": "AE comment CHANGED"}
    ]
    vs = diff["dataset_variables"]
    assert (vs["new_count"], vs["removed_count"]) == (1, 1)
    assert vs["new_items"][0]["key"] == ["LB", "LBTEST"]
    assert vs["removed_items"][0]["key"] == ["DM", "USUBJID"]
    assert [i["key"] for i in vs["changed_items"]] == [["DM", "SEX"]]
    assert vs["changed_items"][0]["changes"][0]["field"] == "role"
    assert [i["key"] for i in vs["reordered_items"]] == [["AE", "STUDYID"]]


def test_existing_model_name_blocks_the_import(api_client):
    analysis = _analyze(api_client, "1", new_fields=[DATE_FIELD])
    assert analysis["model_exists"] is True
    assert analysis["can_commit"] is False
    assert "model_exists" in {e["code"] for e in analysis["errors"]}

    response = _post(
        api_client, "", "1", new_fields=[DATE_FIELD], fingerprint="whatever"
    )
    assert_response_status_code(response, 400)


def test_stale_fingerprint_is_refused(api_client):
    response = _post(api_client, "", "7", fingerprint="not-the-analysis")

    assert_response_status_code(response, 409)
    assert "stale" in response.json()["message"]


def test_import_is_refused_when_a_column_has_no_definition(api_client):
    datasets = _csv(DATASET_HEADER + ",Extra", [r + ",x" for r in DATASET_ROWS])
    analysis = _analyze(api_client, "7", datasets=datasets)
    assert analysis["can_commit"] is False

    response = _post(
        api_client,
        "",
        "7",
        datasets=datasets,
        fingerprint=analysis["analysis_fingerprint"],
    )

    assert_response_status_code(response, 400)
    assert "Extra" in response.json()["message"]


@pytest.mark.parametrize(
    ("datasets", "variables", "code"),
    [
        (_csv(DATASET_HEADER, [*DATASET_ROWS, DATASET_ROWS[0]]), None, "duplicate_key"),
        (
            None,
            _csv(VARIABLE_HEADER, [*VARIABLE_ROWS, "Y,XX,V,L,1,,,,,"]),
            "unknown_dataset",
        ),
        (b"", None, "file_empty"),
        (_csv(DATASET_HEADER, []), None, "file_no_data"),
        (
            _csv("Table,Label", ["AE,Adverse"]),
            None,
            "missing_required_column",
        ),
    ],
)
def test_blocking_errors(api_client, datasets, variables, code):
    analysis = _analyze(api_client, "8", datasets=datasets, variables=variables)

    assert analysis["can_commit"] is False
    assert code in {e["code"] for e in analysis["errors"]}


def test_unknown_implementation_guide_version_is_a_blocking_error(api_client):
    analysis = _analyze(api_client, "8", info=_info("8", ig_version_number="9.9"))

    assert "ig_version_not_found" in {e["code"] for e in analysis["errors"]}


@pytest.mark.parametrize(
    "info",
    [
        {"ig_version_number": "3.3", "sponsor_model_version_number": "x"},
        {"ig_version_number": "3.3", "sponsor_model_version_number": "1", "other": 1},
        {"sponsor_model_version_number": "1"},
        {"ig_version_number": "3.3\nx", "sponsor_model_version_number": "1"},
    ],
)
def test_malformed_model_info_is_refused(api_client, info):
    response = _post(api_client, "/analysis", "1", info=info)

    assert_response_status_code(response, 400)
    assert response.json()["message"].startswith("Invalid model_info")


def test_oversized_upload_is_refused(api_client, monkeypatch):
    monkeypatch.setattr(
        "common.config.settings.sponsor_model_import_max_file_bytes", 50
    )

    response = _post(api_client, "/analysis", "1")

    assert_response_status_code(response, 400)
    assert "larger than" in response.json()["message"]


def test_new_field_definitions_are_validated(api_client):
    datasets = _csv(DATASET_HEADER + ",Remark", [r + ",x" for r in DATASET_ROWS])
    bad = {**DATE_FIELD, "source_field": "Remark", "api_field": "label"}

    analysis = _analyze(api_client, "5", datasets=datasets, new_fields=[bad])

    assert analysis["can_commit"] is False
    assert "new_field_name_taken" in {e["code"] for e in analysis["errors"]}


def test_failed_import_leaves_nothing_behind(api_client, monkeypatch):
    version = "9"
    name = _model_name(version)
    extra_field = {
        "entity": "dataset_variable",
        "source_field": "Extra",
        "api_field": "extra_note",
        "type": "string",
    }
    variables = _csv(VARIABLE_HEADER + ",Extra", [r + ",x" for r in VARIABLE_ROWS])
    datasets = _csv(
        DATASET_HEADER,
        [
            *DATASET_ROWS,
            ",QQ,Quark Domain,FINDINGS,One per q,STUDYID,QQ comment,50,2020-03-03",
        ],
    )
    # Warm the process-wide schema caches the way a real import would.
    original_create = SponsorModelDatasetVariableService.create
    calls = []

    def failing_create(self, item_input):
        calls.append(item_input.dataset_variable_uid)
        if len(calls) == 3:
            raise RuntimeError("simulated failure in the middle of the variables")
        return original_create(self, item_input)

    monkeypatch.setattr(SponsorModelDatasetVariableService, "create", failing_create)

    job = _import(
        api_client,
        version,
        datasets=datasets,
        variables=variables,
        new_fields=[extra_field],
    )

    assert job["status"] == "FAILED"
    assert len(calls) == 3
    assert name not in {m["name"] for m in _models(api_client)}
    assert not _schema_exists(api_client, 4)
    assert "QQ" not in _domain_term_values(api_client)
    assert (
        db.cypher_query(
            "MATCH (v:SponsorModelValue {name: $name}) RETURN count(v)", {"name": name}
        )[0][0][0]
        == 0
    )
    assert (
        db.cypher_query(
            "MATCH (v:SponsorModelDatasetInstance)<-[:HAS_DATASET]-(:SponsorModelValue {name: $name}) RETURN count(v)",
            {"name": name},
        )[0][0][0]
        == 0
    )

    # The rolled back schema version must not linger in the caches either: the
    # same import succeeds afterwards and really publishes version 4.
    monkeypatch.undo()
    retry = _import(
        api_client,
        version,
        datasets=datasets,
        variables=variables,
        new_fields=[extra_field],
    )
    assert retry["status"] == "COMPLETED", retry["response"]
    assert retry["response"]["schema_version"] == 4
    assert _schema_exists(api_client, 4)
    assert "QQ" in _domain_term_values(api_client)


def test_dataset_listing_a_key_twice_is_imported(api_client):
    # The real MS dataset lists MSTPTREF twice in its Keys; that used to create two
    # variable roots with the same uid and make every later lookup fail.
    datasets = _csv(
        DATASET_HEADER,
        [
            "Y,KD,Key Dataset,FINDINGS,One per key,KEYA KEYB KEYA,KD comment,10,2020-01-01"
        ],
    )
    variables = _csv(
        VARIABLE_HEADER,
        [
            "Y,KD,KEYA,Key A,1,,,,,Identifier",
            "Y,KD,KEYB,Key B,2,,,,,Identifier",
        ],
    )

    analysis = _analyze(api_client, "20", datasets=datasets, variables=variables)
    assert [w["code"] for w in analysis["warnings"]] == ["repeated_key"]

    job = _import(api_client, "20", datasets=datasets, variables=variables)

    assert job["status"] == "COMPLETED", job["response"]
    stored = _datasets(api_client, _model_name("20"))[0]
    assert stored["keys"] == ["KEYA", "KEYB"]
    assert len(_variables(api_client, "20")) == 2


def test_an_ignored_column_is_not_imported_and_stays_ignored_next_time(api_client):
    datasets = _csv(DATASET_HEADER + ",Scratch", [r + ",tmp" for r in DATASET_ROWS])
    ignore = {"entity": "dataset", "source_field": "Scratch", "ignore": True}

    before = _analyze(api_client, "30", datasets=datasets)
    assert [c["header"] for c in before["uncovered_columns"]] == ["Scratch"]
    assert before["can_commit"] is False

    analysis = _analyze(api_client, "30", datasets=datasets, new_fields=[ignore])
    assert analysis["errors"] == [] and analysis["can_commit"] is True
    assert analysis["creates_new_schema_version"] is True
    assert analysis["ignored_columns"] == [{"entity": "dataset", "header": "Scratch"}]

    job = _import(api_client, "30", datasets=datasets, new_fields=[ignore])

    assert job["status"] == "COMPLETED", job["response"]
    version = job["response"]["schema_version"]
    text = api_client.get(f"{BASE_URL}/schema/{version}/yaml").text
    assert "ignored:" in text and '"Scratch"' in text
    assert "ignore (Scratch)" in text
    stored = _datasets(api_client, _model_name("30"))[0]
    assert "scratch" not in stored
    assert stored["comment"]

    again = _analyze(api_client, "31", datasets=datasets)
    assert again["undeclared_columns"] == []
    assert again["creates_new_schema_version"] is False
    assert again["ignored_columns"] == [{"entity": "dataset", "header": "Scratch"}]
    assert again["can_commit"] is True


def test_job_refuses_when_the_latest_schema_changed_after_the_analysis(
    api_client, test_data
):
    service = SponsorModelImportService()
    info = SponsorModelImportInfo(
        ig_uid=data_model_ig.uid,
        ig_version_number=IG_VERSION,
        sponsor_model_version_number="12",
    )
    analysis = service._analyze(
        info,
        _csv(DATASET_HEADER, DATASET_ROWS),
        _csv(VARIABLE_HEADER, VARIABLE_ROWS),
        [],
        include_diff=False,
    )
    assert analysis.errors == []
    plan = service._build_plan(analysis)

    latest = analysis.latest_schema_version
    SponsorModelSchemaService().publish(
        SponsorModelSchemaCreateInput(
            schema_version=latest + 1,
            schema=(FIXTURES / "sponsor.v2.yaml")
            .read_text()
            .replace("version 2", f"version {latest + 1}")
            .replace("schema_version: 2", f"schema_version: {latest + 1}"),
        )
    )

    with pytest.raises(AlreadyExistsException, match="schema changed"):
        with db.transaction:
            service._write_plan(plan)
    assert _model_name("12") not in {m["name"] for m in _models(api_client)}
