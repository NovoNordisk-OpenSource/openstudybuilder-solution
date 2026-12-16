"""Shared fixture data for the study visit service integration tests.

The visit tests are split across several files so that pytest-xdist
(`--dist loadfile`) can run them on different workers. Each file subclasses
`StudyVisitTestCase` and sets its own `database_name`, because `setUp` clears
that database and two files sharing one name would clear each other's data.
"""

import unittest
from collections.abc import Iterable

from neomodel import db

from clinical_mdr_api.models.study_selections.study_visit import (
    StudyVisit,
    StudyVisitLite,
)
from clinical_mdr_api.services.studies.study_visit import StudyVisitService
from clinical_mdr_api.tests.integration.utils.api import inject_and_clear_db
from clinical_mdr_api.tests.integration.utils.data_library import (
    STARTUP_CT_CATALOGUE_CYPHER,
    STARTUP_STUDY_LIST_CYPHER,
    create_reason_for_lock_unlock_terms,
    fix_study_preferred_time_unit,
)
from clinical_mdr_api.tests.integration.utils.method_library import (
    create_library_data,
    create_study_epoch,
    create_study_visit_codelists,
    generate_study_root,
    get_unit_uid_by_name,
)
from clinical_mdr_api.tests.integration.utils.utils import TestUtils
from common.config import settings


class StudyVisitTestCase(unittest.TestCase):
    """A study with three epochs and the visit codelists, rebuilt for every test."""

    database_name: str

    def setUp(self):
        inject_and_clear_db(self.database_name)
        db.cypher_query(STARTUP_STUDY_LIST_CYPHER)
        db.cypher_query(STARTUP_CT_CATALOGUE_CYPHER)

        create_library_data()
        lock_unlock_data = create_reason_for_lock_unlock_terms()
        self.reason_for_lock_term_uid = lock_unlock_data["reason_for_lock_terms"][
            0
        ].term_uid
        self.reason_for_unlock_term_uid = lock_unlock_data["reason_for_unlock_terms"][
            0
        ].term_uid
        self.study = generate_study_root()
        TestUtils.create_ct_catalogue(catalogue_name=settings.sdtm_ct_catalogue_name)
        TestUtils.create_ct_catalogue(catalogue_name=settings.osb_ct_catalogue_name)
        TestUtils.set_study_standard_version(
            study_uid=self.study.uid, create_codelists_and_terms_for_package=False
        )
        create_study_visit_codelists()

        self.epoch1 = create_study_epoch("EpochSubType_0001")
        self.epoch2 = create_study_epoch("EpochSubType_0002")
        self.epoch3 = create_study_epoch("EpochSubType_0003")
        self.day_uid = get_unit_uid_by_name("day")
        self.flowchart_group_codelist = TestUtils.create_ct_codelist(
            sponsor_preferred_name="Flowchart Group",
            extensible=True,
            approve=True,
            catalogue_name="catalogue",
            library_name="Sponsor",
            submission_value="FLWCRTGRP",
        )
        self.flowchart_group = TestUtils.create_ct_term(
            sponsor_preferred_name="Subject Information",
            codelist_uid=self.flowchart_group_codelist.codelist_uid,
            catalogue_name="catalogue",
            library_name="Sponsor",
        )
        fix_study_preferred_time_unit(self.study.uid)


def assert_get_all_visits_lite_compares(
    full_visits: Iterable[StudyVisit],
    study_uid: str,
    study_value_version: str | None = None,
):
    expected_items: list[StudyVisitLite] = [
        StudyVisitLite(**v.model_dump()) for v in full_visits
    ]

    lite = StudyVisitService.get_all_visits(
        study_uid, study_value_version=study_value_version, lite=True
    )
    assert lite.items == expected_items
