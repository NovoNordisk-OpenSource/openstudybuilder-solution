# pylint: disable=unused-argument
# pylint: disable=redefined-outer-name
"""Tests for Consumer API GET /v1/papillons/trial-summary.

Covers FS-ConsumerApi-Papillons-TrialSummary-Get-010 (fs-papillons.md): version
selection, parity with the main SDTM TS listing plus TSSEQ, null flavour only in
TSVALNF, unknown study 404 and no released version empty.

Data: `study_root` is locked as version 1 (trial phase = null flavour NA, two
registry identifiers so REGID repeats, 150 planned subjects), unlocked, changed
(200 planned subjects) and locked as version 2. Datetimes: `before_releases`
(before lock 1), `first_release_locked` (after lock 1, before unlock 1),
`between_locks` (after unlock 1, before lock 2), `after_last_lock` (after lock 2).
`study_never_released` has a draft version 0.1 and no released version.
"""

import time
from collections import Counter, defaultdict
from datetime import UTC, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient

from clinical_mdr_api.main import app as mdr_app
from clinical_mdr_api.models.controlled_terminologies.ct_term_name import (
    CTTermNameTSParameterInput,
)
from clinical_mdr_api.services.controlled_terminologies.ct_term_name import (
    CTTermNameService,
)
from clinical_mdr_api.tests.integration.utils.data_library import (
    STARTUP_CT_CATALOGUE_CYPHER,
    STARTUP_STUDY_LIST_CYPHER,
    create_reason_for_lock_unlock_terms,
    fix_study_preferred_time_unit,
)
from clinical_mdr_api.tests.integration.utils.method_library import (
    create_codelist,
    create_ct_term,
    create_study_epoch_codelists_ret_cat_and_lib,
    generate_study_root,
    get_catalogue_name_library_name,
)
from clinical_mdr_api.tests.integration.utils.utils import TestUtils
from common.config import settings
from consumer_api.consumer_api import app
from consumer_api.tests.utils import assert_response_status_code, set_db

BASE_URL = "/v1/papillons/trial-summary"
STUDY_UID = "study_root"
NEVER_RELEASED_STUDY_UID = "study_never_released"
TSSEQ = "TSSEQ"

before_releases: str
first_release_locked: str
between_locks: str
after_last_lock: str
reason_for_lock_term_uid: str
reason_for_unlock_term_uid: str


@pytest.fixture(scope="module")
def api_client(test_data):
    """Consumer API client, using the database set in the `test_data` fixture."""
    yield TestClient(app)


@pytest.fixture(scope="module")
def mdr_client(test_data):
    """Main API client, used to set up the study and to compare with its TS listing."""
    yield TestClient(mdr_app)


def _ts_term(uid: str, code: str, name: str, code_cl: Any, name_cl: Any, cat, lib):
    return create_ct_term(
        name=name,
        uid=uid,
        preferred_term=name,
        definition=name,
        catalogue_name=cat,
        library_name=lib,
        codelists=[
            {"uid": code_cl.codelist_uid, "order": 1, "submission_value": code},
            {"uid": name_cl.codelist_uid, "order": 1, "submission_value": name},
        ],
    )


def _seed_ts_ct(catalogue_name: str, library_name: str) -> None:
    """TS parameter CT, a subset of test_sdtm_listings_ts.py::test_data."""
    code_codelist = create_codelist(
        name="Trial Summary Parameter Test Code",
        uid="C66738",
        catalogue=catalogue_name,
        library=library_name,
    )
    name_codelist = create_codelist(
        name="Trial Summary Parameter Test Name",
        uid="C67152",
        catalogue=catalogue_name,
        library=library_name,
        paired_code_codelist_uid="C66738",
    )
    for uid, code, name in (
        ("C99079", "SHORTTL", "Study Short Title"),
        ("C98783", "REGID", "Registry Identifier"),
        ("C98770", "PHASE", "Trial Phase"),
        ("C49695", "PLANSUB", "Planned Number of Subjects"),
    ):
        _ts_term(
            uid, code, name, code_codelist, name_codelist, catalogue_name, library_name
        )

    data_type_codelist = create_codelist(
        name="Data Type",
        uid="CTCodelist_DataType",
        catalogue=settings.ddf_ct_catalogue_name,
        library=library_name,
        submission_value=settings.data_type_cl_submval,
    )
    for i, (dt_uid, dt_name) in enumerate(
        (("DT_CTTERM", "CTterm"), ("DT_INTEGER", "Integer"), ("DT_TEXT", "Text"))
    ):
        create_ct_term(
            name=dt_name,
            uid=dt_uid,
            preferred_term=dt_name,
            definition=f"Data type: {dt_name}",
            catalogue_name=catalogue_name,
            library_name=library_name,
            codelists=[
                {
                    "uid": data_type_codelist.codelist_uid,
                    "order": i + 1,
                    "submission_value": dt_name,
                },
            ],
        )

    null_flavor_codelist = create_codelist(
        name="Null Flavor",
        uid="CTCodelist_NullFlavor",
        catalogue=catalogue_name,
        library=library_name,
        submission_value=settings.null_flavor_cl_submval,
    )
    create_ct_term(
        name="Not Applicable",
        uid="NullFlavor_NA",
        preferred_term="Not Applicable",
        definition="Null flavor: Not Applicable.",
        catalogue_name=catalogue_name,
        library_name=library_name,
        codelists=[
            {
                "uid": null_flavor_codelist.codelist_uid,
                "order": 1,
                "submission_value": "NA",
            },
        ],
    )

    ts_service = CTTermNameService()
    for term_uid, ts_input in (
        (
            "C99079",
            CTTermNameTSParameterInput(
                osb_field_name="study_short_title", semantic_data_type_uid="DT_TEXT"
            ),
        ),
        (
            "C98770",
            CTTermNameTSParameterInput(
                osb_field_name="trial_phase_code",
                response_codelist_uid="C66737",
                semantic_data_type_uid="DT_CTTERM",
            ),
        ),
        (
            "C49695",
            CTTermNameTSParameterInput(
                osb_field_name="number_of_expected_subjects",
                semantic_data_type_uid="DT_INTEGER",
            ),
        ),
    ):
        ts_service.patch_trial_summary_parameter(term_uid, ts_input)
        ts_service.approve(term_uid)


def _patch_study(client: TestClient, current_metadata: dict[str, Any]) -> None:
    response = client.patch(
        f"/studies/{STUDY_UID}", json={"current_metadata": current_metadata}
    )
    assert_response_status_code(response, 200)


def _lock(client: TestClient, description: str) -> None:
    response = client.post(
        f"/studies/{STUDY_UID}/locks",
        json={
            "change_description": description,
            "reason_for_change_uid": reason_for_lock_term_uid,
        },
    )
    assert_response_status_code(response, 201)


def _unlock(client: TestClient) -> None:
    response = client.post(
        f"/studies/{STUDY_UID}/unlocks",
        json={
            "change_description": "Unlock",
            "reason_for_change_uid": reason_for_unlock_term_uid,
        },
    )
    assert_response_status_code(response, 201)


def _now_between_seconds() -> str:
    """Current UTC time (second precision), with a second of margin on each side."""
    time.sleep(1.1)
    value = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    time.sleep(1.1)
    return value


@pytest.fixture(scope="module")
def test_data():
    """Two released versions of study_root plus a study that was never released."""
    global before_releases, first_release_locked, between_locks, after_last_lock
    global reason_for_lock_term_uid, reason_for_unlock_term_uid
    db = set_db("consumer-api-v1-papillons-trial-summary")
    db.cypher_query(STARTUP_STUDY_LIST_CYPHER)
    db.cypher_query(STARTUP_CT_CATALOGUE_CYPHER)
    TestUtils.create_library(name="UCUM", is_editable=True)
    study = generate_study_root()
    lock_unlock_data = create_reason_for_lock_unlock_terms()
    reason_for_lock_term_uid = lock_unlock_data["reason_for_lock_terms"][0].term_uid
    reason_for_unlock_term_uid = lock_unlock_data["reason_for_unlock_terms"][0].term_uid
    create_study_epoch_codelists_ret_cat_and_lib()
    _catalogue_name, library_name = get_catalogue_name_library_name()

    TestUtils.create_library(name=settings.cdisc_library_name, is_editable=True)
    TestUtils.create_ct_catalogue(
        library=settings.cdisc_library_name,
        catalogue_name=settings.sdtm_ct_catalogue_name,
    )
    TestUtils.create_ct_catalogue(
        library=settings.cdisc_library_name,
        catalogue_name=settings.ddf_ct_catalogue_name,
    )
    TestUtils.create_ct_codelists_using_cypher()
    TestUtils.create_study_fields_ct_data()
    TestUtils.set_study_standard_version(study_uid=study.uid)
    fix_study_preferred_time_unit(study_uid=study.uid)
    _seed_ts_ct("SDTM CT", library_name)

    client = TestClient(mdr_app)
    _patch_study(
        client,
        {
            "study_description": {
                "study_title": "Trial summary study",
                "study_short_title": "TS v1",
            },
            "identification_metadata": {
                "registry_identifiers": {
                    "ct_gov_id": "NCT12345678",
                    "eudract_id": "2021-000001-12",
                }
            },
            "high_level_study_design": {
                "trial_phase_code": None,
                "trial_phase_null_value_code": {"term_uid": "NullFlavor_NA"},
            },
            "study_population": {"number_of_expected_subjects": 150},
        },
    )
    before_releases = _now_between_seconds()
    _lock(client, "Lock 1")
    first_release_locked = _now_between_seconds()
    _unlock(client)
    between_locks = _now_between_seconds()
    _patch_study(
        client,
        {
            "study_description": {"study_short_title": "TS v2"},
            "study_population": {"number_of_expected_subjects": 200},
        },
    )
    _lock(client, "Lock 2")
    after_last_lock = _now_between_seconds()

    db.cypher_query(
        """
        MERGE (sr:StudyRoot {uid: $uid})-[:LATEST]->(sv:StudyValue {study_id_prefix: "nr_id", study_number: "1"})
        MERGE (sr)-[hv:HAS_VERSION]->(sv)
        MERGE (sr)-[ld:LATEST_DRAFT]->(sv)
        SET hv.status = "DRAFT", hv.version = "0.1", hv.start_date = datetime(), hv.author_id = "unknown-user"
        SET ld = properties(hv)
        """,
        {"uid": NEVER_RELEASED_STUDY_UID},
    )


def _get(api_client: TestClient, **params) -> Any:
    return api_client.get(BASE_URL, params={"study_uid": STUDY_UID, **params})


def _items(response) -> list[dict[str, Any]]:
    assert_response_status_code(response, 200)
    return response.json()["items"]


def _row(items: list[dict[str, Any]], tsparmcd: str) -> dict[str, Any]:
    rows = [r for r in items if r["TSPARMCD"] == tsparmcd]
    assert len(rows) == 1, f"expected one {tsparmcd} row, got {rows}"
    return rows[0]


def _multiset(rows: list[dict[str, Any]]) -> Counter:
    return Counter(
        tuple(sorted((k, str(v)) for k, v in r.items() if k != TSSEQ)) for r in rows
    )


def test_trial_summary_defaults_to_latest_released_version(api_client):
    """No selector gives the latest released version (2)."""
    response = _get(api_client)
    items = _items(response)
    assert response.json()["study_version"]["version_number"] == "2"
    assert _row(items, "PLANSUB")["TSVAL"] == "200"
    assert _row(items, "SHORTTL")["TSVAL"] == "TS v2"


def test_trial_summary_selects_released_version_by_study_value_version(api_client):
    """`study_value_version` selects that released version."""
    response = _get(api_client, study_value_version="1")
    items = _items(response)
    assert response.json()["study_version"]["version_number"] == "1"
    assert _row(items, "PLANSUB")["TSVAL"] == "150"
    assert _row(items, "SHORTTL")["TSVAL"] == "TS v1"


def test_trial_summary_selects_released_version_by_datetime(api_client):
    """Datetime selects the latest released version at or before it."""
    response = _get(api_client, datetime=between_locks)
    items = _items(response)
    assert response.json()["study_version"]["version_number"] == "1"
    assert _row(items, "PLANSUB")["TSVAL"] == "150"


def test_trial_summary_datetime_after_latest_lock_selects_latest_release(api_client):
    """A datetime after the latest lock selects that (still locked) release."""
    response = _get(api_client, datetime=after_last_lock)
    items = _items(response)
    assert response.json()["study_version"]["version_number"] == "2"
    assert _row(items, "PLANSUB")["TSVAL"] == "200"


def test_trial_summary_datetime_while_first_release_locked_selects_it(api_client):
    """A datetime between lock 1 and unlock 1 selects version 1."""
    response = _get(api_client, datetime=first_release_locked)
    items = _items(response)
    assert response.json()["study_version"]["version_number"] == "1"
    assert _row(items, "PLANSUB")["TSVAL"] == "150"


def test_trial_summary_datetime_before_any_release_is_empty(api_client):
    """A datetime before the first release gives an empty list."""
    response = _get(api_client, datetime=before_releases)
    assert _items(response) == []
    assert response.json()["study_version"] is None


def test_trial_summary_malformed_datetime_400(api_client):
    """A malformed datetime is refused with 400."""
    response = _get(api_client, datetime="not-a-datetime")
    assert_response_status_code(response, 400)
    assert "not-a-datetime" in response.json()["message"]


def test_trial_summary_nonexistent_study_value_version_is_404(api_client):
    """A study_value_version that does not exist is 404."""
    response = _get(api_client, study_value_version="7")
    assert_response_status_code(response, 404)
    assert response.json()["message"] == "Study version 7 does not exist."


def test_trial_summary_unreleased_study_value_version_is_404(api_client):
    """A study_value_version that exists but was never released (draft 0.1) is 404."""
    response = api_client.get(
        BASE_URL,
        params={"study_uid": NEVER_RELEASED_STUDY_UID, "study_value_version": "0.1"},
    )
    assert_response_status_code(response, 404)
    assert response.json()["message"] == "Study version 0.1 does not exist."


def test_trial_summary_refuses_version_and_datetime_together_400(api_client):
    """Giving both study_value_version and datetime is refused with 400."""
    response = _get(api_client, study_value_version="1", datetime=between_locks)
    assert_response_status_code(response, 400)
    assert (
        response.json()["message"]
        == "Please specify either version or datetime, not both."
    )


@pytest.mark.parametrize("version", ["1", "2"])
def test_trial_summary_rows_match_main_ts_listing_plus_tsseq(
    api_client, mdr_client, version
):
    """Rows equal the main API's SDTM TS listing for the same version."""
    main = mdr_client.get(
        f"/listings/studies/{STUDY_UID}/sdtm/ts",
        params={"study_value_version": version, "page_size": 0},
    )
    assert_response_status_code(main, 200)
    main_rows = main.json()["items"]
    assert main_rows, "the main TS listing must not be empty"

    items = _items(_get(api_client, study_value_version=version))
    assert all(TSSEQ in r for r in items)
    assert _multiset(items) == _multiset(main_rows)


def test_trial_summary_tsseq_numbered_within_each_tsparmcd(api_client):
    """TSSEQ is 1, 2, ... within each TSPARMCD; REGID has two rows."""
    items = _items(_get(api_client, study_value_version="1"))
    seqs: dict[str, list[int]] = defaultdict(list)
    for r in items:
        seqs[r["TSPARMCD"]].append(r[TSSEQ])
    assert len(seqs["REGID"]) == 2
    for tsparmcd, values in seqs.items():
        assert sorted(values) == list(range(1, len(values) + 1)), tsparmcd


def test_trial_summary_pagination_slices_the_rows(api_client):
    """`page_size`/`page_number` slice the rows; a page past the end is empty."""
    all_items = _items(_get(api_client, study_value_version="1", page_size=1000))
    assert len(all_items) > 2

    paged: list[dict[str, Any]] = []
    for page_number in range(1, len(all_items) + 1):
        page = _items(
            _get(
                api_client,
                study_value_version="1",
                page_size=1,
                page_number=page_number,
            )
        )
        assert len(page) == 1
        paged.extend(page)
    assert paged == all_items

    past_end = _get(
        api_client,
        study_value_version="1",
        page_size=1,
        page_number=len(all_items) + 1,
    )
    assert _items(past_end) == []
    assert past_end.json()["study_version"]["version_number"] == "1"


def test_trial_summary_null_flavour_only_in_tsvalnf(api_client):
    """A null flavour is reported in TSVALNF only."""
    phase = _row(_items(_get(api_client, study_value_version="1")), "PHASE")
    assert phase["TSVALNF"] == "NA"
    assert phase["TSVAL"] in (None, "")
    assert phase["TSVALCD"] in (None, "")
    assert phase["TSVCDREF"] in (None, "")


def test_trial_summary_unknown_study_is_404(api_client):
    """An unknown study is 404 with a message naming the study."""
    response = api_client.get(BASE_URL, params={"study_uid": "unknown_study_uid"})
    assert_response_status_code(response, 404)
    assert "unknown_study_uid" in response.json().get("message", "")


def test_trial_summary_study_without_released_version_is_empty(api_client):
    """A study with no released version returns an empty list."""
    response = api_client.get(BASE_URL, params={"study_uid": NEVER_RELEASED_STUDY_UID})
    assert _items(response) == []
    assert response.json()["study_version"] is None
