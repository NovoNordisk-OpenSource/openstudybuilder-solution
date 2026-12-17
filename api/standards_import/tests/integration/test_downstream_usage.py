"""The downstream usage report, against a real MDR database.

The grouping logic has unit tests of its own; what needs a database is the Cypher that
finds the consumers, the studies they belong to, and the CT package each study is pinned
to — in the shapes the main API actually writes.
"""

import pytest

from standards_import.models.codelists import CTPackageImpact, UsageSeverity
from standards_import.services import downstream_usage_service
from standards_import.tests.integration.sponsor_data import (
    add_sponsor_codelist,
    add_sponsor_term,
    add_study,
    add_user,
    put_codelist_in_catalogue,
    use_term_in_a_selected_activity_instance,
    use_term_in_a_study_objective,
    use_term_in_an_activity_item,
)

TERM = "SPONSOR_1"
CODELIST = "C1"
CATALOGUE = "SDTM CT"


@pytest.fixture
def sponsor_term(databases):
    del databases
    add_sponsor_codelist(CODELIST, "Test Codelist", "TESTCL")
    add_sponsor_term(CODELIST, TERM, "Sponsor term", "SPONSORSV")
    put_codelist_in_catalogue(CODELIST, CATALOGUE)
    add_user("alice", "Alice Archer")


def usage():
    return downstream_usage_service.get_downstream_usage(TERM, [CODELIST])


def test_a_term_nothing_refers_to_has_no_usage(sponsor_term):
    del sponsor_term

    assert usage().total == 0


def test_a_study_objective_is_described_by_its_text_study_and_author(sponsor_term):
    del sponsor_term
    add_study("Study_1", "0001")
    use_term_in_a_study_objective("Study_1", CODELIST, TERM, "Prove it works")

    report = usage()

    [study] = report.studies
    assert study.study_id == "ABC-0001"
    assert study.status == "DRAFT"
    assert study.live is True
    [item] = study.items
    assert (item.kind, item.name) == ("Study objective", "Prove it works")
    assert item.used_as == "Objective level"
    assert [(v.status, v.version) for v in item.study_versions] == [("DRAFT", None)]
    assert item.codelist_ids == [CODELIST]
    assert item.last_changed_by == "Alice Archer"
    assert report.library == []


def test_a_study_with_a_sponsor_package_is_less_severe_than_one_without(
    sponsor_term,
):
    del sponsor_term
    add_study(
        "Study_old",
        "0002",
        package=("Sponsor SDTM CT 2026-01-05", "2026-01-05", CATALOGUE),
        extends="SDTM CT 2025-03-28",
    )
    add_study("Study_free", "0003")
    add_study("Study_locked", "0001", status="LOCKED")
    for study in ("Study_old", "Study_free", "Study_locked"):
        use_term_in_a_study_objective(study, CODELIST, TERM, f"Objective of {study}")

    report = usage()

    assert [(s.study_uid, s.severity, s.ct_impact) for s in report.studies] == [
        ("Study_free", UsageSeverity.LIVE_STUDY, CTPackageImpact.NO_SPONSOR_PACKAGE),
        (
            "Study_old",
            UsageSeverity.LIVE_STUDY_OLDER_CT_PACKAGE,
            CTPackageImpact.SPONSOR_PACKAGE,
        ),
        (
            "Study_locked",
            UsageSeverity.FROZEN_STUDY,
            CTPackageImpact.NO_SPONSOR_PACKAGE,
        ),
    ]
    older = report.studies[1]
    assert older.ct_package.name == "Sponsor SDTM CT 2026-01-05"
    assert older.ct_package.catalogue == CATALOGUE
    assert older.ct_package.cdisc_package == "SDTM CT 2025-03-28"


def test_a_sponsor_package_of_another_catalogue_says_nothing_about_the_change(
    sponsor_term,
):
    del sponsor_term
    add_study(
        "Study_1",
        "0001",
        package=("Sponsor ADAM CT 2020-01-01", "2020-01-01", "ADAM CT"),
    )
    use_term_in_a_study_objective("Study_1", CODELIST, TERM, "Prove it works")

    [study] = usage().studies

    assert study.ct_impact == CTPackageImpact.NO_SPONSOR_PACKAGE


def test_a_library_object_is_listed_under_the_library_and_not_under_a_study(
    sponsor_term,
):
    del sponsor_term
    use_term_in_an_activity_item(CODELIST, TERM)

    report = usage()

    assert report.studies == []
    assert report.library_count == 1
    assert report.library[0].kind == "Activity instance"


def test_an_activity_instance_a_study_selects_is_in_both_sections(sponsor_term):
    del sponsor_term
    add_study("Study_1", "0001")
    use_term_in_a_selected_activity_instance("Study_1", CODELIST, TERM, "Heart rate")

    report = usage()

    [library_item] = report.library
    assert (library_item.kind, library_item.name) == ("Activity instance", "Heart rate")
    assert (library_item.status, library_item.version) == ("Final", "2.0")
    assert library_item.uid == "ActivityInstance_000001"
    [study] = report.studies
    [study_item] = study.items
    assert (study_item.kind, study_item.name) == (
        "Study activity instance",
        "Heart rate",
    )
    assert study_item.used_as == "Activity item value"
