"""The sponsor impact assessment runs over what is settled and reports what it skipped."""

from datetime import datetime
from typing import Any

import pytest

from common.exceptions import ValidationException
from standards_import.models.codelists import DownstreamUsage
from standards_import.models.packages import EffectiveDateStatus
from standards_import.repositories import inconsistency_repository
from standards_import.services import sponsor_impact_service
from standards_import.services.assessment_scope import AssessmentScope

PACKAGE_DATE = "2026-03-27"


def finding(
    entity_type, concept_id, related_concept_id=None, type_="CONFLICTING_VALUES"
):
    return {
        "type": type_,
        "entity_type": entity_type,
        "concept_id": concept_id,
        "related_concept_id": related_concept_id,
    }


# --- scope shape ---------------------------------------------------------------


def test_a_finding_about_a_codelist_taints_the_whole_codelist():
    scope = AssessmentScope.from_findings([finding("CODELIST", "C1")])

    assert scope.skips_codelist("C1")
    assert scope.skips_membership("C1", "T9")
    assert not scope.skips_codelist("C2")


def test_a_finding_about_a_term_taints_it_in_every_codelist():
    scope = AssessmentScope.from_findings([finding("TERM", "T1")])

    assert scope.skips_term("T1")
    assert scope.skips_membership("C1", "T1")
    assert scope.skips_membership("C2", "T1")
    assert not scope.skips_membership("C1", "T2")


def test_a_pair_shaped_finding_taints_only_that_membership():
    """`concept_id` is the codelist there, so reading it as one would skip every term in
    it for the sake of a single disputed submission value."""

    scope = AssessmentScope.from_findings(
        [finding("CODELIST", "C1", "T1", "CONFLICTING_SUBMISSION_VALUES")]
    )

    assert scope.skips_membership("C1", "T1")
    assert not scope.skips_membership("C1", "T2")
    assert not scope.skips_membership("C2", "T1")
    assert not scope.skips_codelist("C1")
    assert not scope.skips_term("T1")


def test_an_empty_scope_skips_nothing_and_is_falsy():
    scope = AssessmentScope.from_findings([])

    assert not scope
    assert scope.count() == 0
    assert not scope.skips_membership("C1", "T1")


def test_retained_keys_name_memberships_as_codelist_and_term():
    scope = AssessmentScope.from_findings(
        [
            finding("CODELIST", "C1"),
            finding("TERM", "T1"),
            finding("CODELIST", "C2", "T2", "CONFLICTING_SUBMISSION_VALUES"),
        ]
    )

    assert scope.retained_keys() == {
        "codelists": ["C1"],
        "terms": ["T1"],
        "memberships": ["C2|T2"],
    }
    assert scope.count() == 3


# --- the guard ------------------------------------------------------------------


class Session:
    pass


@pytest.mark.parametrize("status", ["ANALYZED", "BLOCKED"])
def test_a_release_with_review_items_open_can_still_be_assessed(monkeypatch, status):
    """The open items are left out of the run; they are not a reason to refuse it."""

    def not_consulted(*_):
        raise AssertionError("the guard must not read the review queue any more")

    monkeypatch.setattr(
        inconsistency_repository, "count_by_type_and_status", not_consulted
    )
    monkeypatch.setattr(
        inconsistency_repository, "count_decisions_since_analysis", not_consulted
    )

    sponsor_impact_service.guard_assessable(Session(), {"status": status}, PACKAGE_DATE)


@pytest.mark.parametrize("status", ["FILES_STAGED", "IMPORTING", "IMPORTED"])
def test_a_release_that_is_not_analysed_or_already_imported_is_refused(status):
    with pytest.raises(ValidationException, match="analysed release"):
        sponsor_impact_service.guard_assessable(
            Session(), {"status": status}, PACKAGE_DATE
        )


@pytest.mark.parametrize("status", ["ANALYZING", "ASSESSING"])
def test_a_release_with_another_step_running_is_refused(status):
    with pytest.raises(ValidationException, match="already running"):
        sponsor_impact_service.guard_assessable(
            Session(), {"status": status}, PACKAGE_DATE
        )


def test_the_scope_is_read_from_open_and_unapplied_analysis_findings(monkeypatch):
    seen = {}

    def unsettled(_session, package_date, types):
        seen["args"] = (package_date, types)
        return [finding("CODELIST", "C1")]

    monkeypatch.setattr(inconsistency_repository, "get_unsettled_findings", unsettled)

    scope = sponsor_impact_service.get_scope(Session(), PACKAGE_DATE)

    assert scope.skips_codelist("C1")
    date, types = seen["args"]
    assert date == PACKAGE_DATE
    assert "SPONSOR_TERM_DUPLICATE" not in types
    assert "CONFLICTING_VALUES" in types


# --- collectors -----------------------------------------------------------------


def codelist_row(concept_id):
    return {
        "concept_id": concept_id,
        "attributes": {"name": f"Name {concept_id}", "submission_value": concept_id},
    }


def test_a_new_codelist_in_scope_is_not_compared(monkeypatch):
    monkeypatch.setattr(
        sponsor_impact_service.mdr_repository, "get_sponsor_codelists", list
    )
    seen = []
    monkeypatch.setattr(
        sponsor_impact_service.sponsor_matching,
        "find_matches",
        lambda _index, name, submission_value: seen.append(name) or [],
    )
    monkeypatch.setattr(
        sponsor_impact_service.sponsor_matching, "build_index", lambda _rows: None
    )
    delta: dict[str, Any] = {
        "codelists": {"new": [codelist_row("C1"), codelist_row("C2")]}
    }

    _, checked = sponsor_impact_service.collect_codelist_duplicates(
        PACKAGE_DATE, delta, AssessmentScope.from_findings([finding("CODELIST", "C1")])
    )

    assert seen == ["Name C2"]
    assert checked == 1


def test_a_removed_or_changed_membership_in_scope_is_not_checked_for_usage(
    monkeypatch,
):
    delta = {
        "memberships_added": [
            {"codelist_uid": "C1", "term_uid": "T1", "submission_value": "NEW"},
            {"codelist_uid": "C2", "term_uid": "T2", "submission_value": "NEW"},
        ],
        "memberships_ended": [
            {"codelist_uid": "C1", "term_uid": "T1", "submission_value": "OLD"},
            {"codelist_uid": "C2", "term_uid": "T2", "submission_value": "OLD"},
            {"codelist_uid": "C3", "term_uid": "T3", "submission_value": "GONE"},
            {"codelist_uid": "C4", "term_uid": "T4", "submission_value": "GONE"},
        ],
    }
    asked = {}

    def usage(pairs):
        asked["pairs"] = pairs
        return {}

    monkeypatch.setattr(
        sponsor_impact_service.mdr_repository, "get_membership_usage", usage
    )
    scope = AssessmentScope.from_findings(
        [
            finding("CODELIST", "C1", "T1", "CONFLICTING_SUBMISSION_VALUES"),
            finding("TERM", "T3"),
        ]
    )

    _, checked = sponsor_impact_service.collect_used_term_changes(
        PACKAGE_DATE, delta, scope
    )

    assert asked["pairs"] == [("C2", "T2"), ("C4", "T4")]
    assert checked == 2


def test_a_finding_reports_the_downstream_usage_total_not_the_codelist_count(
    monkeypatch,
):
    """Raised on references through the changed codelist, but reported as the same number
    the term's Downstream usage card shows, so the two can be checked against each other.
    """

    delta = {
        "terms": {"updated": []},
        "memberships_added": [],
        "memberships_ended": [
            {"codelist_uid": "C1", "term_uid": "T1", "submission_value": "GONE"},
            {"codelist_uid": "C2", "term_uid": "T1", "submission_value": "GONE"},
            {"codelist_uid": "C3", "term_uid": "T9", "submission_value": "GONE"},
        ],
    }
    read: list[str] = []

    def membership_usage(pairs):
        # T9 is referred to by name only: nothing through its codelist.
        return {pair: ([{"count": 2}] if pair[1] == "T1" else []) for pair in pairs}

    def downstream(term_uid, codelist_ids):
        read.append(term_uid)
        return DownstreamUsage(total=4)

    monkeypatch.setattr(
        sponsor_impact_service.mdr_repository,
        "get_membership_usage",
        membership_usage,
    )
    monkeypatch.setattr(
        sponsor_impact_service.downstream_usage_service,
        "get_downstream_usage",
        downstream,
    )

    findings, _ = sponsor_impact_service.collect_used_term_changes(PACKAGE_DATE, delta)

    assert [(f["concept_id"], f["usage_count"]) for f in findings] == [
        ("C1", 4),
        ("C2", 4),
    ]
    assert read == ["T1"]


def test_a_term_in_scope_has_its_name_left_unchecked(monkeypatch):
    delta = {
        "terms": {
            "updated": [
                {"concept_id": "T1", "props": {}, "head": None},
                {"concept_id": "T2", "props": {}, "head": None},
            ]
        }
    }
    asked = {}

    def held(term_ids):
        asked["term_ids"] = term_ids
        return {}

    monkeypatch.setattr(sponsor_impact_service.mdr_repository, "get_term_names", held)

    _, checked = sponsor_impact_service.collect_diverged_names(
        Session(),
        PACKAGE_DATE,
        delta,
        [],
        AssessmentScope.from_findings([finding("TERM", "T1")]),
    )

    assert asked["term_ids"] == ["T2"]
    assert checked == 0


def additions_delta():
    return {
        "codelists": {"new": [], "all": []},
        "terms": {"all": []},
        "memberships_added": [
            {"codelist_uid": "C1", "term_uid": "T1", "submission_value": "A"},
            {"codelist_uid": "C1", "term_uid": "T2", "submission_value": "B"},
            {"codelist_uid": "C2", "term_uid": "T3", "submission_value": "C"},
        ],
    }


@pytest.fixture
def sponsor_terms(monkeypatch):
    monkeypatch.setattr(
        sponsor_impact_service.mdr_repository,
        "get_sponsor_terms_in_codelists",
        lambda uids: [{"codelist_uid": uid, "uid": f"S-{uid}"} for uid in uids],
    )
    monkeypatch.setattr(
        sponsor_impact_service,
        "settled_term_names",
        lambda _session, _date, term_ids: {uid: f"name {uid}" for uid in term_ids},
    )


@pytest.mark.usefixtures("sponsor_terms")
def test_the_plan_leaves_out_skipped_memberships_and_names_the_codelists_that_lost_one():
    plan, partial = sponsor_impact_service.build_comparison_plan(
        Session(),
        PACKAGE_DATE,
        additions_delta(),
        AssessmentScope.from_findings([finding("TERM", "T1")]),
    )

    assert {added["concept_id"] for added in plan["C1"]["added"]} == {"T2"}
    assert {added["concept_id"] for added in plan["C2"]["added"]} == {"T3"}
    assert partial == {"C1"}


@pytest.mark.usefixtures("sponsor_terms")
def test_a_codelist_in_scope_has_no_plan_entry_at_all():
    plan, _ = sponsor_impact_service.build_comparison_plan(
        Session(),
        PACKAGE_DATE,
        additions_delta(),
        AssessmentScope.from_findings([finding("CODELIST", "C1")]),
    )

    assert set(plan) == {"C2"}


@pytest.mark.usefixtures("sponsor_terms")
def test_without_a_scope_the_plan_is_complete_and_nothing_is_partial():
    plan, partial = sponsor_impact_service.build_comparison_plan(
        Session(), PACKAGE_DATE, additions_delta()
    )

    assert set(plan) == {"C1", "C2"}
    assert partial == set()


def test_the_model_is_not_asked_about_a_codelist_that_lost_an_addition(monkeypatch):
    """The model sees a codelist whole; asking about part of it would put a different
    question again once the rest is settled, and pay for it twice."""

    plan = {
        "C1": {"codelist_name": "One", "sponsor": [], "added": []},
        "C2": {"codelist_name": "Two", "sponsor": [], "added": []},
    }
    monkeypatch.setattr(
        sponsor_impact_service,
        "build_comparison_plan",
        lambda *_: (plan, {"C1"}),
    )
    monkeypatch.setattr(
        sponsor_impact_service, "collect_term_duplicates", lambda *_: ([], set())
    )
    given = {}

    def semantic(_session, _date, semantic_plan, _matched, _refresh):
        given["codelists"] = set(semantic_plan)
        return [], 0

    monkeypatch.setattr(sponsor_impact_service, "collect_semantic_duplicates", semantic)
    monkeypatch.setattr(
        sponsor_impact_service, "collect_codelist_duplicates", lambda *_: ([], 0)
    )
    monkeypatch.setattr(
        sponsor_impact_service, "collect_diverged_names", lambda *_: ([], 0)
    )
    monkeypatch.setattr(
        sponsor_impact_service, "collect_used_term_changes", lambda *_: ([], 0)
    )

    _, _, partial = sponsor_impact_service.collect_findings(
        Session(), PACKAGE_DATE, {}, [], False, AssessmentScope()
    )

    assert given["codelists"] == {"C2"}
    assert partial == {"C1"}


# --- reporting ------------------------------------------------------------------


def test_the_summary_says_what_was_skipped():
    scope = AssessmentScope.from_findings(
        [
            finding("CODELIST", "C1"),
            finding("TERM", "T1"),
            finding("CODELIST", "C2", "T2", "CONFLICTING_SUBMISSION_VALUES"),
        ]
    )

    summary = sponsor_impact_service.build_summary(
        sponsor_impact_service.date.fromisoformat(PACKAGE_DATE),
        EffectiveDateStatus.BLOCKED,
        {"assessed_at": datetime(2026, 3, 27, 10, 0)},
        [],
        {},
        scope,
    )

    assert summary.skipped_codelists == ["C1"]
    assert summary.skipped_terms == ["T1"]
    assert [(m.codelist_id, m.term_id) for m in summary.skipped_memberships] == [
        ("C2", "T2")
    ]
    assert summary.skipped_count == 3
