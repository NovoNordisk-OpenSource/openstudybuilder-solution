"""The codelist-by-codelist review layer: pure regrouping and scoping logic.

The Cypher itself — grouping, the MDR diff, finding attribution — is what
`tests/integration/test_codelist_review.py` proves against real databases. This file
is for the logic on top: which codelists are "in scope", how a page is filtered and
sliced, what a diff reports, and that the codelist-scoped reads are actually scoped.
"""

from datetime import date, datetime
from typing import Any

import pytest

from common.exceptions import NotFoundException, ValidationException
from standards_import.models.codelists import (
    ChangeStatus,
    CodelistDetail,
    CodelistReview,
    CodelistSummary,
    CodelistTermSummary,
    FindingStatusCounts,
    ImpactedProperty,
    MembershipChange,
    ReviewStatus,
    TermChangeStatus,
    TermMembershipFilter,
    TermSummary,
)
from standards_import.models.imports import ChangeCounts, MembershipChanges
from standards_import.models.inconsistencies import (
    EntityType,
    Inconsistency,
    InconsistencyStatus,
    InconsistencyType,
)
from standards_import.repositories import (
    changelog_repository,
    codelist_review_repository,
    inconsistency_repository,
    job_repository,
    mdr_repository,
    release_repository,
    review_snapshot_repository,
)
from standards_import.services import (
    codelist_service,
    import_service,
    inconsistency_service,
    review_snapshot_service,
)
from standards_import.services.codelist_service import (
    action_rank,
    any_findings,
    attribute_changes,
    attribute_values,
    bucket_status,
    to_codelist_review,
    to_term_review,
)

# --- attribute_changes -------------------------------------------------------------


def row(attributes, head_props=None):
    return {
        "attributes": attributes,
        "head": {"props": head_props} if head_props else None,
    }


def test_no_head_reports_every_attribute_as_new():
    changes = attribute_changes(row({"name": "N", "definition": "D"}))

    fields = {c.field for c in changes}
    assert "name" in fields and "definition" in fields
    assert all(c.old_value is None for c in changes)


def test_identical_attributes_report_nothing():
    attributes = {
        "name": "N",
        "definition": "D",
        "submission_value": "SV",
        "extensible": True,
        "synonyms": ["a", "b"],
    }
    assert not attribute_changes(row(attributes, attributes))


def test_only_the_field_that_actually_changed_is_reported():
    wanted = {"name": "New name", "definition": "Same"}
    had = {"name": "Old name", "definition": "Same"}

    changes = attribute_changes(row(wanted, had))

    assert [c.field for c in changes] == ["name"]
    assert (changes[0].old_value, changes[0].new_value) == ("Old name", "New name")


def test_extensible_true_and_the_string_true_are_not_a_change():
    """CDISC ships `extensible` as the string `"true"`; comparing it raw to a Python
    bool would report every extensible codelist as changed."""

    wanted = {"extensible": "true"}
    had = {"extensible": True}

    assert not attribute_changes(row(wanted, had))


def test_synonyms_are_compared_regardless_of_order():
    wanted = {"synonyms": ["b", "a"]}
    had = {"synonyms": ["a", "b"]}

    assert not attribute_changes(row(wanted, had))


def test_preferred_term_and_concept_id_are_never_reported():
    """`preferred_term` mirrors `name` by construction; `concept_id` is identity, not
    a property that changes."""

    wanted = {"preferred_term": "New", "concept_id": "C1"}
    had = {"preferred_term": "Old", "concept_id": "C2"}

    assert not attribute_changes(row(wanted, had))


# --- attribute_values --------------------------------------------------------------


def test_attribute_values_lists_every_field_even_when_nothing_changed():
    attributes = {
        "name": "N",
        "definition": "D",
        "submission_value": "SV",
        "extensible": True,
        "synonyms": ["a"],
    }

    values = attribute_values(row(attributes, attributes))

    assert [(v.field, v.value) for v in values] == [
        ("name", "N"),
        ("definition", "D"),
        ("submission_value", "SV"),
        ("extensible", True),
        ("synonyms", ["a"]),
    ]


def test_attribute_values_reads_cdisc_string_extensible_as_a_boolean():
    values = {v.field: v.value for v in attribute_values(row({"extensible": "false"}))}

    assert values["extensible"] is False


def test_attribute_values_reports_missing_synonyms_as_an_empty_list():
    values = {v.field: v.value for v in attribute_values(row({"name": "N"}))}

    assert values["synonyms"] == []
    assert values["definition"] is None


# --- bucket_status -----------------------------------------------------------------


def test_bucket_status_maps_each_concept_id_to_its_bucket():
    bucket = {
        "new": [{"concept_id": "A"}],
        "updated": [{"concept_id": "B"}],
        "unchanged": [{"concept_id": "C"}],
    }

    assert bucket_status(bucket) == {"A": "NEW", "B": "UPDATED", "C": "UNCHANGED"}


# --- any_findings --------------------------------------------------------------


def test_any_findings_is_false_when_every_count_is_zero():
    assert any_findings(FindingStatusCounts()) is False


def test_any_findings_is_true_for_a_single_ignored_finding():
    assert any_findings(FindingStatusCounts(ignored=1)) is True


# --- action_rank -------------------------------------------------------------------


@pytest.mark.parametrize(
    "counts, rank",
    [
        ({"open": 1, "informational": 1}, 0),
        ({"informational": 1, "auto_resolved": 1}, 1),
        ({"auto_resolved": 1, "resolved": 1, "ignored": 1, "acknowledged": 1}, 2),
        ({}, 2),
    ],
)
def test_action_rank_puts_what_blocks_import_first(counts, rank):
    assert action_rank(FindingStatusCounts(**counts)) == rank


# --- list_codelists: filtering and pagination, summaries stubbed -------------------


def summary(
    codelist_id,
    change_status,
    open_count=0,
    findings_total=0,
    review=ReviewStatus.NOT_REVIEWED,
) -> tuple[bool, CodelistSummary]:
    findings = FindingStatusCounts(
        open=open_count, auto_resolved=max(findings_total - open_count, 0)
    )
    in_scope = change_status != ChangeStatus.UNCHANGED or any_findings(findings)
    built = CodelistSummary(
        codelist_id=codelist_id,
        change_status=change_status,
        term_changes=ChangeCounts(),
        memberships=MembershipChanges(),
        findings=findings,
        review=CodelistReview(status=review),
    )
    return in_scope, built


class _NullSession:
    def __enter__(self):
        return None

    def __exit__(self, *exc):
        return False


def null_session():
    return _NullSession()


def list_with(monkeypatch, summaries, **kwargs):
    monkeypatch.setattr(import_service, "require_release", lambda *_a, **_k: {})
    monkeypatch.setattr(review_snapshot_service, "codelist_rows", lambda *_a, **_k: [])
    monkeypatch.setattr(
        inconsistency_repository,
        "get_finding_counts_by_codelist_and_entity",
        lambda *_a, **_k: {},
    )
    monkeypatch.setattr(codelist_review_repository, "get_reviews", lambda *_a, **_k: {})
    monkeypatch.setattr(
        changelog_repository, "get_changelog_subjects", lambda *_a, **_k: {}
    )
    monkeypatch.setattr(
        codelist_service, "summarise_codelists", lambda *_a, **_k: summaries
    )
    monkeypatch.setattr(codelist_service, "staging_session", null_session)
    return codelist_service.list_codelists(date(2025, 9, 26), **kwargs)


def test_in_scope_is_the_default(monkeypatch):
    summaries = [summary("C1", ChangeStatus.NEW), summary("C2", ChangeStatus.UNCHANGED)]

    page = list_with(monkeypatch, summaries)

    assert [c.codelist_id for c in page.items] == ["C1"]


def test_show_all_includes_the_untouched_codelist(monkeypatch):
    summaries = [summary("C1", ChangeStatus.NEW), summary("C2", ChangeStatus.UNCHANGED)]

    page = list_with(monkeypatch, summaries, show="all")

    assert {c.codelist_id for c in page.items} == {"C1", "C2"}


def test_change_status_filter(monkeypatch):
    summaries = [summary("C1", ChangeStatus.NEW), summary("C2", ChangeStatus.UPDATED)]

    page = list_with(
        monkeypatch, summaries, show="all", change_status=ChangeStatus.UPDATED
    )

    assert [c.codelist_id for c in page.items] == ["C2"]


def test_has_open_findings_filter(monkeypatch):
    summaries = [
        summary("C1", ChangeStatus.UNCHANGED, open_count=1, findings_total=1),
        summary("C1b", ChangeStatus.UNCHANGED, open_count=0, findings_total=1),
    ]

    page = list_with(monkeypatch, summaries, show="all", has_open_findings=True)

    assert [c.codelist_id for c in page.items] == ["C1"]


def test_has_sponsor_terms_filter(monkeypatch):
    asked: list[Any] = []

    def sponsor_codelists(uids):
        asked.append(uids)
        return {"C2"}

    monkeypatch.setattr(
        mdr_repository, "get_codelists_with_sponsor_terms", sponsor_codelists
    )
    summaries = [summary("C1", ChangeStatus.NEW), summary("C2", ChangeStatus.NEW)]

    with_terms = list_with(monkeypatch, summaries, has_sponsor_terms=True)
    without_terms = list_with(monkeypatch, summaries, has_sponsor_terms=False)

    assert [c.codelist_id for c in with_terms.items] == ["C2"]
    assert [c.codelist_id for c in without_terms.items] == ["C1"]
    assert asked[0] == ["C1", "C2"]


def test_mdr_is_not_asked_about_sponsor_terms_unless_the_filter_is_used(monkeypatch):
    def fail(_uids):
        raise AssertionError("asked MDR")

    monkeypatch.setattr(mdr_repository, "get_codelists_with_sponsor_terms", fail)

    page = list_with(monkeypatch, [summary("C1", ChangeStatus.NEW)])

    assert [c.codelist_id for c in page.items] == ["C1"]


def test_review_status_not_reviewed_matches_everything_in_phase_one(monkeypatch):
    summaries = [summary("C1", ChangeStatus.NEW)]

    page = list_with(
        monkeypatch, summaries, show="all", review_status=[ReviewStatus.NOT_REVIEWED]
    )

    assert [c.codelist_id for c in page.items] == ["C1"]


def test_review_status_reviewed_matches_nothing_in_phase_one(monkeypatch):
    """No codelist can be REVIEWED yet — that lands in Phase 2 — so filtering for it
    is a legitimate way to ask "which of these have been reviewed" and correctly get
    an empty answer rather than an error."""

    summaries = [summary("C1", ChangeStatus.NEW)]

    page = list_with(
        monkeypatch, summaries, show="all", review_status=[ReviewStatus.REVIEWED]
    )

    assert page.items == []
    assert page.total == 0


def test_a_page_size_of_zero_returns_every_matching_row(monkeypatch):
    summaries = [summary(f"C{i}", ChangeStatus.NEW) for i in range(5)]

    page = list_with(monkeypatch, summaries, show="all", page_size=0)

    assert len(page.items) == page.total == 5


def test_pagination_slices_after_filtering(monkeypatch):
    summaries = [summary(f"C{i}", ChangeStatus.NEW) for i in range(5)]

    page = list_with(monkeypatch, summaries, show="all", page_number=2, page_size=2)

    assert page.total == 5
    assert [c.codelist_id for c in page.items] == ["C2", "C3"]


def test_items_are_sorted_by_codelist_id(monkeypatch):
    summaries = [summary("C9", ChangeStatus.NEW), summary("C2", ChangeStatus.NEW)]

    page = list_with(monkeypatch, summaries, show="all")

    assert [c.codelist_id for c in page.items] == ["C2", "C9"]


def test_codelists_needing_action_come_first(monkeypatch):
    summaries = [
        summary("C1", ChangeStatus.NEW),
        summary("C2", ChangeStatus.UNCHANGED, findings_total=1),
        summary("C8", ChangeStatus.UNCHANGED, open_count=1, findings_total=1),
        summary("C9", ChangeStatus.NEW, open_count=2, findings_total=2),
    ]
    in_scope, informational = summary("C5", ChangeStatus.UPDATED)
    informational.findings.informational = 1
    summaries.append((in_scope, informational))

    page = list_with(monkeypatch, summaries, show="all")

    # Open first, then informational, then the rest - by id within each.
    assert [c.codelist_id for c in page.items] == ["C8", "C9", "C5", "C1", "C2"]


def test_needing_action_first_holds_across_pages(monkeypatch):
    summaries = [summary(f"C{i}", ChangeStatus.NEW) for i in range(4)]
    summaries.append(summary("C9", ChangeStatus.NEW, open_count=1, findings_total=1))

    page = list_with(monkeypatch, summaries, show="all", page_number=1, page_size=2)

    assert [c.codelist_id for c in page.items] == ["C9", "C0"]


def named_summary(codelist_id, submission_value, name) -> tuple[bool, CodelistSummary]:
    in_scope, built = summary(codelist_id, ChangeStatus.NEW)
    built.submission_value = submission_value
    built.name = name
    return in_scope, built


@pytest.mark.parametrize(
    "search, expected",
    [
        ("c66742", ["C66742"]),  # codelist id, whatever the case
        ("NY", ["C66742"]),  # submission value
        ("route of", ["C66729"]),  # name
        ("  ny  ", ["C66742"]),  # surrounding blanks ignored
        ("", ["C66729", "C66742"]),  # empty means no search
        ("nothing", []),
    ],
)
def test_search_matches_id_submission_value_or_name(monkeypatch, search, expected):
    summaries = [
        named_summary("C66742", "NY", "No Yes Response"),
        named_summary("C66729", "ROUTE", "Route of Administration"),
    ]

    page = list_with(monkeypatch, summaries, search=search)

    assert [c.codelist_id for c in page.items] == expected
    assert page.total == len(expected)


def test_search_skips_a_codelist_without_name_or_submission_value(monkeypatch):
    summaries = [summary("C1", ChangeStatus.NEW)]

    page = list_with(monkeypatch, summaries, search="route")

    assert page.items == []


# --- list_terms: filtering and pagination, summaries stubbed -----------------------


def term_summary(
    concept_id,
    change_status,
    open_count=0,
    findings_total=0,
    review=ReviewStatus.NOT_REVIEWED,
) -> TermSummary:
    findings = FindingStatusCounts(
        open=open_count, auto_resolved=max(findings_total - open_count, 0)
    )
    return TermSummary(
        concept_id=concept_id,
        change_status=change_status,
        findings=findings,
        review=CodelistReview(status=review),
    )


def list_terms_with(monkeypatch, summaries, **kwargs):
    monkeypatch.setattr(import_service, "require_release", lambda *_a, **_k: {})
    monkeypatch.setattr(review_snapshot_service, "term_rows", lambda *_a, **_k: [])
    monkeypatch.setattr(
        inconsistency_repository, "get_finding_counts_by_term", lambda *_a, **_k: {}
    )
    monkeypatch.setattr(codelist_review_repository, "get_reviews", lambda *_a, **_k: {})
    monkeypatch.setattr(
        changelog_repository, "get_changelog_subjects", lambda *_a, **_k: {}
    )
    monkeypatch.setattr(
        codelist_service, "summarise_terms", lambda *_a, **_k: summaries
    )
    monkeypatch.setattr(codelist_service, "staging_session", null_session)
    return codelist_service.list_terms(date(2025, 9, 26), **kwargs)


def test_terms_change_status_filter_selects_deleted(monkeypatch):
    summaries = [
        term_summary("T1", TermChangeStatus.CHANGED),
        term_summary("T2", TermChangeStatus.DELETED),
    ]

    page = list_terms_with(
        monkeypatch, summaries, change_status=TermChangeStatus.DELETED
    )

    assert [t.concept_id for t in page.items] == ["T2"]


def test_terms_has_findings_filter(monkeypatch):
    summaries = [
        term_summary("T1", TermChangeStatus.CHANGED, findings_total=1),
        term_summary("T2", TermChangeStatus.CHANGED),
    ]

    page = list_terms_with(monkeypatch, summaries, has_findings=True)

    assert [t.concept_id for t in page.items] == ["T1"]


def test_terms_has_open_findings_filter(monkeypatch):
    summaries = [
        term_summary("T1", TermChangeStatus.CHANGED, open_count=1, findings_total=1),
        term_summary("T2", TermChangeStatus.CHANGED, open_count=0, findings_total=1),
    ]

    page = list_terms_with(monkeypatch, summaries, has_open_findings=True)

    assert [t.concept_id for t in page.items] == ["T1"]


def test_terms_review_status_filter(monkeypatch):
    summaries = [
        term_summary("T1", TermChangeStatus.NEW, review=ReviewStatus.REVIEWED),
        term_summary("T2", TermChangeStatus.NEW),
    ]

    page = list_terms_with(
        monkeypatch, summaries, review_status=[ReviewStatus.REVIEWED]
    )

    assert [t.concept_id for t in page.items] == ["T1"]


def test_review_status_matches_any_of_several(monkeypatch):
    """What the review dialog's "To review" asks for: never marked, or marked and
    reopened since."""

    summaries = [
        term_summary("T1", TermChangeStatus.NEW, review=ReviewStatus.REVIEWED),
        term_summary("T2", TermChangeStatus.NEW, review=ReviewStatus.REVIEWED_STALE),
        term_summary("T3", TermChangeStatus.NEW),
    ]

    page = list_terms_with(
        monkeypatch,
        summaries,
        review_status=[ReviewStatus.NOT_REVIEWED, ReviewStatus.REVIEWED_STALE],
    )

    assert [t.concept_id for t in page.items] == ["T2", "T3"]


def test_a_term_page_size_of_zero_returns_every_matching_row(monkeypatch):
    summaries = [term_summary(f"T{i}", TermChangeStatus.NEW) for i in range(5)]

    page = list_terms_with(monkeypatch, summaries, page_size=0)

    assert len(page.items) == page.total == 5


def test_term_pagination_slices_after_filtering(monkeypatch):
    summaries = [term_summary(f"T{i}", TermChangeStatus.NEW) for i in range(5)]

    page = list_terms_with(monkeypatch, summaries, page_number=2, page_size=2)

    assert page.total == 5
    assert [t.concept_id for t in page.items] == ["T2", "T3"]


def test_terms_are_sorted_by_concept_id(monkeypatch):
    summaries = [
        term_summary("T9", TermChangeStatus.NEW),
        term_summary("T2", TermChangeStatus.NEW),
    ]

    page = list_terms_with(monkeypatch, summaries)

    assert [t.concept_id for t in page.items] == ["T2", "T9"]


@pytest.mark.parametrize(
    "search, expected",
    [
        ("c49488", ["C49488"]),  # concept id, whatever the case
        ("unkn", ["C17998"]),  # preferred term
        ("nothing", []),
    ],
)
def test_term_search_matches_concept_id_or_preferred_term(
    monkeypatch, search, expected
):
    summaries = [
        term_summary("C49488", TermChangeStatus.CHANGED),
        term_summary("C17998", TermChangeStatus.CHANGED),
    ]
    summaries[0].preferred_term = "Yes"
    summaries[1].preferred_term = "Unknown"

    page = list_terms_with(monkeypatch, summaries, search=search)

    assert [t.concept_id for t in page.items] == expected
    assert page.total == len(expected)


def test_term_search_applies_before_pagination(monkeypatch):
    summaries = [term_summary(f"T{i}", TermChangeStatus.NEW) for i in range(5)]
    summaries.append(term_summary("X1", TermChangeStatus.NEW))

    page = list_terms_with(monkeypatch, summaries, search="x", page_size=2)

    assert page.total == 1
    assert [t.concept_id for t in page.items] == ["X1"]


# --- attribute_changes for a term --------------------------------------------------


def test_term_fields_match_what_the_import_actually_compares():
    """If these drift apart, a term reports an impacted property the diff never looked
    at, or stays silent about one it did."""

    compared = set(import_service.term_attributes("C1", {})) - {"concept_id"}

    assert compared == set(review_snapshot_service.TERM_FIELDS)


def test_a_terms_preferred_term_change_is_reported():
    """The codelist default suppresses `preferred_term` because it mirrors `name`. For a
    term it is the attribute that carries the CDISC wording, so `TERM_FIELDS` has to
    bring it back."""

    wanted = {"preferred_term": "New", "definition": "Same"}
    had = {"preferred_term": "Old", "definition": "Same"}

    changes = attribute_changes(
        row(wanted, had), fields=review_snapshot_service.TERM_FIELDS
    )

    assert [c.field for c in changes] == ["preferred_term"]


def test_a_terms_name_and_submission_value_are_never_reported_as_attribute_changes():
    """Neither is a term attribute the release diffs: the sponsor name is never
    rewritten, and a submission value belongs to a membership."""

    wanted = {"name": "New", "submission_value": "NEW"}
    had = {"name": "Old", "submission_value": "OLD"}

    assert not attribute_changes(
        row(wanted, had), fields=review_snapshot_service.TERM_FIELDS
    )


# --- to_term_review: inherited from the covering codelists -------------------------


def reviewed(author, at):
    return {"author_id": author, "reviewed_at": at}


def test_a_term_in_no_codelist_is_not_reviewed():
    """Nothing covers it, so nothing vouches for it — not vacuously reviewed."""

    assert to_term_review({}, set(), has_open_finding=False) == CodelistReview()


def test_a_term_is_not_reviewed_while_any_of_its_codelists_is_unmarked():
    reviews = {"C1": reviewed("alice", datetime(2025, 9, 26, 10, 0))}

    result = to_term_review(reviews, {"C1", "C2"}, has_open_finding=False)

    assert result.status == ReviewStatus.NOT_REVIEWED
    assert result.reviewed_by is None


def test_a_term_is_reviewed_once_every_covering_codelist_is():
    reviews = {
        "C1": reviewed("alice", datetime(2025, 9, 26, 10, 0)),
        "C2": reviewed("bob", datetime(2025, 9, 26, 11, 0)),
    }

    result = to_term_review(reviews, {"C1", "C2"}, has_open_finding=False)

    assert result.status == ReviewStatus.REVIEWED


def test_the_latest_of_the_covering_reviews_is_the_one_reported():
    """ "This term was reviewed" is only as recent as the last walkthrough covering it."""

    reviews = {
        "C1": reviewed("alice", datetime(2025, 9, 26, 10, 0)),
        "C2": reviewed("bob", datetime(2025, 9, 26, 11, 0)),
    }

    result = to_term_review(reviews, {"C1", "C2"}, has_open_finding=False)

    assert result.reviewed_by == "bob"
    assert result.reviewed_at == datetime(2025, 9, 26, 11, 0)


def test_an_open_finding_makes_a_reviewed_term_stale():
    reviews = {"C1": reviewed("alice", datetime(2025, 9, 26, 10, 0))}

    result = to_term_review(reviews, {"C1"}, has_open_finding=True)

    assert result.status == ReviewStatus.REVIEWED_STALE
    assert result.reviewed_by == "alice"


# --- build_term_rows + summarise_terms: change status, impact, membership ----------


def term_row(concept_id, preferred_term="Term", head=None):
    return {
        "concept_id": concept_id,
        "attributes": {"preferred_term": preferred_term},
        "head": {"props": head} if head else None,
    }


def build_terms(*, terms, memberships, added=(), ended=(), findings=None):
    """Builds the term rows from a hand-made delta, then summarises them the way
    `list_terms` does. Each deleted term is named `Gone <id>`, as if MDR said so."""

    delta = {
        "terms": terms,
        "memberships_added": list(added),
        "memberships_ended": list(ended),
    }
    deleted_heads = {
        uid: {"props": {"preferred_term": f"Gone {uid}"}}
        for uid in review_snapshot_service.deleted_term_ids(delta)
    }
    rows = review_snapshot_service.build_term_rows(delta, memberships, deleted_heads)
    return {
        term.concept_id: term
        for term in codelist_service.summarise_terms(rows, findings or {}, {})
    }


def membership(codelist_id, term_id, submission_value):
    return {
        "codelist_id": codelist_id,
        "term_id": term_id,
        "submission_value": submission_value,
    }


def delta_membership(codelist_uid, term_uid, submission_value):
    return {
        "codelist_uid": codelist_uid,
        "term_uid": term_uid,
        "submission_value": submission_value,
    }


def buckets(new=(), updated=(), unchanged=()):
    return {
        "new": list(new),
        "updated": list(updated),
        "unchanged": list(unchanged),
        "all": [*new, *updated, *unchanged],
    }


def test_a_term_gone_from_every_codelist_is_deleted():
    """Nothing in the release defines it any more and its only membership closed."""

    result = build_terms(
        terms=buckets(),
        memberships=[],
        ended=[delta_membership("C1", "T1", "A")],
    )

    term = result["T1"]
    assert term.change_status == TermChangeStatus.DELETED
    assert term.impacted == [ImpactedProperty.MEMBERSHIP]


def test_a_deleted_terms_name_comes_from_mdr():
    """The release says nothing about it, so there is no staging name to show."""

    result = build_terms(
        terms=buckets(),
        memberships=[],
        ended=[delta_membership("C1", "T1", "A")],
    )

    assert result["T1"].preferred_term == "Gone T1"


def test_a_term_leaving_one_of_two_codelists_is_changed_not_deleted():
    """It still ships in the release — only the set of codelists holding it moved."""

    result = build_terms(
        terms=buckets(unchanged=[term_row("T1")]),
        memberships=[membership("C1", "T1", "A")],
        ended=[delta_membership("C2", "T1", "A")],
    )

    term = result["T1"]
    assert term.change_status == TermChangeStatus.CHANGED
    assert term.impacted == [ImpactedProperty.MEMBERSHIP]
    assert term.codelist_count == 1


def test_the_same_codelist_on_both_sides_is_a_submission_value_change():
    """A value moving looks like an ended membership plus an added one. The term has not
    changed codelists, so reporting `membership` would be wrong."""

    result = build_terms(
        terms=buckets(unchanged=[term_row("T1")]),
        memberships=[membership("C1", "T1", "NEW")],
        added=[delta_membership("C1", "T1", "NEW")],
        ended=[delta_membership("C1", "T1", "OLD")],
    )

    term = result["T1"]
    assert term.impacted == [ImpactedProperty.SUBMISSION_VALUE]
    assert term.change_status == TermChangeStatus.CHANGED


def test_an_updated_terms_impacted_properties_come_from_its_attributes():
    rows = [term_row("T1", "New name", head={"preferred_term": "Old name"})]

    result = build_terms(
        terms=buckets(updated=rows),
        memberships=[membership("C1", "T1", "A")],
    )

    term = result["T1"]
    assert term.impacted == [ImpactedProperty.PREFERRED_TERM]
    assert [(c.old_value, c.new_value) for c in term.changes] == [
        ("Old name", "New name")
    ]


def test_a_new_term_reports_no_impacted_properties():
    """Everything about it is new, so naming individual properties says nothing."""

    result = build_terms(
        terms=buckets(new=[term_row("T1")]),
        memberships=[membership("C1", "T1", "A")],
        added=[delta_membership("C1", "T1", "A")],
    )

    term = result["T1"]
    assert term.change_status == TermChangeStatus.NEW
    assert term.impacted == []


def test_an_untouched_term_is_not_listed():
    result = build_terms(
        terms=buckets(unchanged=[term_row("T1")]),
        memberships=[membership("C1", "T1", "A")],
    )

    assert "T1" not in result


def test_an_untouched_term_with_a_finding_is_still_not_listed():
    """The finding is not lost: it still counts against the codelist holding the term."""

    result = build_terms(
        terms=buckets(unchanged=[term_row("T1")]),
        memberships=[membership("C1", "T1", "A")],
        findings={"T1": {"OPEN": 1}},
    )

    assert "T1" not in result


def test_a_terms_codelist_count_is_the_codelists_holding_it():
    """One per codelist, however the release reaches it."""

    rows = [term_row("T1", "New name", head={"preferred_term": "Old name"})]

    result = build_terms(
        terms=buckets(updated=rows),
        memberships=[membership("C1", "T1", "A"), membership("C2", "T1", "B")],
    )

    assert result["T1"].codelist_count == 2


def test_a_deleted_term_is_held_by_no_codelist():
    """Its memberships are all ending, and an ended membership no longer holds it."""

    result = build_terms(
        terms=buckets(),
        memberships=[],
        ended=[delta_membership("C1", "T1", "A"), delta_membership("C2", "T1", "B")],
    )

    assert result["T1"].codelist_count == 0


# --- build_codelist_rows + summarise_codelists: tallies and scope ------------------


def codelist_delta_row(concept_id, name="Codelist"):
    return {"concept_id": concept_id, "attributes": {"name": name}}


def build_codelists(*, codelists, terms=None, memberships=(), added=(), findings=None):
    """Builds the codelist rows from a hand-made delta, then summarises them the way
    `list_codelists` does, keyed by codelist with whether each is in scope."""

    delta = {
        "codelists": codelists,
        "terms": terms or buckets(),
        "memberships_added": list(added),
        "memberships_ended": [],
    }
    rows = review_snapshot_service.build_codelist_rows(delta, list(memberships))
    return {
        summary.codelist_id: (in_scope, summary)
        for in_scope, summary in codelist_service.summarise_codelists(
            rows, findings or {}, {}
        )
    }


def test_a_codelists_term_tally_counts_what_it_holds():
    result = build_codelists(
        codelists=buckets(unchanged=[codelist_delta_row("C1")]),
        terms=buckets(
            new=[term_row("T1")], updated=[term_row("T2")], unchanged=[term_row("T3")]
        ),
        memberships=[
            membership("C1", "T1", "A"),
            membership("C1", "T2", "B"),
            membership("C1", "T3", "C"),
        ],
    )

    _, summary = result["C1"]
    assert (summary.term_changes.new, summary.term_changes.updated) == (1, 1)
    assert summary.term_changes.unchanged == 1
    assert summary.term_changes.new_examples == ["T1"]


def test_an_untouched_codelist_is_out_of_scope():
    result = build_codelists(codelists=buckets(unchanged=[codelist_delta_row("C1")]))

    in_scope, summary = result["C1"]
    assert not in_scope
    assert summary.change_status == ChangeStatus.UNCHANGED
    assert summary.review.status == ReviewStatus.NOTHING_TO_REVIEW


def test_an_untouched_codelist_with_a_finding_is_in_scope():
    """The delta's half of scope is stored; the findings half is decided on reading,
    so settling a finding never needs the snapshot rebuilt."""

    result = build_codelists(
        codelists=buckets(unchanged=[codelist_delta_row("C1")]),
        findings={"C1": {"RESOLVED": 1}},
    )

    in_scope, summary = result["C1"]
    assert in_scope
    assert summary.review.status == ReviewStatus.NOT_REVIEWED


def test_a_codelist_gaining_a_term_is_in_scope():
    result = build_codelists(
        codelists=buckets(unchanged=[codelist_delta_row("C1")]),
        added=[delta_membership("C1", "T1", "A")],
    )

    in_scope, summary = result["C1"]
    assert in_scope
    assert summary.memberships.added == 1


# --- review snapshot: when the stored rows still hold ------------------------------


SNAPSHOT_VERSION = review_snapshot_repository.SNAPSHOT_VERSION


def stamp_at(mdr_head, has_summary=True, version=SNAPSHOT_VERSION):
    return {
        "snapshot_at": datetime(2025, 9, 26),
        "mdr_head": mdr_head,
        "has_summary": has_summary,
        "version": version,
    }


@pytest.mark.parametrize(
    "stamp, mdr_head, holds",
    [
        (None, "2025-06-27", False),
        ({"snapshot_at": None, "mdr_head": None, "has_summary": False}, None, False),
        (stamp_at("2025-03-28"), "2025-06-27", False),
        (stamp_at("2025-06-27"), "2025-06-27", True),
        (stamp_at(None), None, True),
        (stamp_at("2025-06-27", has_summary=False), "2025-06-27", False),
        (stamp_at("2025-06-27", version=SNAPSHOT_VERSION - 1), "2025-06-27", False),
        (stamp_at("2025-06-27", version=None), "2025-06-27", False),
    ],
    ids=[
        "never-taken",
        "cleared",
        "mdr-moved-on",
        "same-head",
        "empty-mdr",
        "taken-before-summaries",
        "older-row-shape",
        "taken-before-versions",
    ],
)
def test_a_snapshot_holds_only_against_the_head_it_was_taken_against(
    stamp, mdr_head, holds
):
    assert review_snapshot_service.snapshot_holds(stamp, mdr_head) is holds


def ensure_with(monkeypatch, *, stamp, mdr_head="2025-06-27", running_job=None):
    """Runs `ensure_review_snapshot` with every read stubbed, recording what it did."""

    calls: list[str] = []
    built = review_snapshot_service.ReviewSnapshot(
        codelists=[{"codelist_id": "C1"}],
        terms=[{"concept_id": "T1"}],
        summary={"catalogues": ["SDTM CT"]},
    )

    def recorded(name):
        def fake(*_args, **_kwargs):
            calls.append(name)
            return built

        return fake

    monkeypatch.setattr(
        review_snapshot_repository, "get_snapshot_stamp", lambda *_a, **_k: stamp
    )
    monkeypatch.setattr(
        mdr_repository, "get_head_effective_date", lambda **_k: mdr_head
    )
    monkeypatch.setattr(
        job_repository, "find_running_job", lambda *_a, **_k: running_job
    )
    monkeypatch.setattr(review_snapshot_service, "build_rows", recorded("build"))
    monkeypatch.setattr(review_snapshot_service, "rebuild", recorded("rebuild"))
    result = review_snapshot_service.ensure_review_snapshot(
        None, "2025-09-26"  # type: ignore[arg-type]
    )
    return result, calls


def test_a_holding_snapshot_is_read_as_stored(monkeypatch):
    result, calls = ensure_with(monkeypatch, stamp=stamp_at("2025-06-27"))

    assert result is None
    assert not calls


def test_a_missing_snapshot_is_rebuilt_and_stored(monkeypatch):
    """A release analysed before snapshots existed needs no backfill: its first read
    builds one."""

    result, calls = ensure_with(monkeypatch, stamp={"snapshot_at": None})

    assert calls == ["rebuild"]
    assert result is not None


def test_a_snapshot_is_not_stored_while_a_step_runs_on_the_release(monkeypatch):
    """The running step is about to change what the rows were built from; storing them
    would vouch for a delta it is replacing."""

    result, calls = ensure_with(
        monkeypatch, stamp=None, running_job={"uid": "job", "kind": "ANALYSIS"}
    )

    assert calls == ["build"]
    assert result is not None


def test_a_running_step_costs_the_dashboard_one_build_not_two(monkeypatch):
    """The summary and the codelist rows come from the same build, not one each."""

    monkeypatch.setattr(
        review_snapshot_service, "ensure_review_snapshot", lambda *_a: None
    )
    monkeypatch.setattr(
        review_snapshot_repository, "get_release_summary", lambda *_a: None
    )
    builds: list[str] = []
    built = review_snapshot_service.ReviewSnapshot(
        codelists=[{"codelist_id": "C1"}], terms=[], summary={"catalogues": []}
    )

    def build(*_args):
        builds.append("build")
        return built

    monkeypatch.setattr(review_snapshot_service, "build_rows", build)

    summary, rows = review_snapshot_service.dashboard_inputs(
        None, "2025-09-26"  # type: ignore[arg-type]
    )

    assert builds == ["build"]
    assert (summary, rows) == (built.summary, built.codelists)


def delta_for_summary(added=(), ended=()):
    return {
        "packages": [{"name": "SDTM CT 2025-09-26"}],
        "codelists": buckets(unchanged=[codelist_delta_row("C1")]),
        "terms": buckets(new=[term_row("T1")]),
        "memberships_added": list(added),
        "memberships_ended": list(ended),
    }


def test_the_release_summary_answers_the_blockers_as_the_full_delta_would():
    delta = delta_for_summary(
        added=[
            delta_membership("C1", "T1", "NEW VALUE"),  # value change
            delta_membership("C1", "T5", "E"),  # plain addition
        ],
        ended=[
            delta_membership("C1", "T1", "OLD VALUE"),
            delta_membership("C1", "T2", "B"),  # removal
        ],
    )

    stored = review_snapshot_service.build_release_summary(delta)["membership_changes"]

    assert import_service.changed_and_removed_memberships(
        stored
    ) == import_service.changed_and_removed_memberships(delta)


def test_the_release_summary_keeps_no_opening_that_changes_nothing():
    """On a first release every membership is an opening; none of them can be a value
    change or a removal, so none is worth storing."""

    delta = delta_for_summary(added=[delta_membership("C1", "T1", "A")])

    summary = review_snapshot_service.build_release_summary(delta)

    assert summary["membership_changes"]["memberships_added"] == []
    assert summary["memberships_added"] == 1
    assert summary["catalogues"] == ["SDTM CT 2025-09-26"]
    assert ChangeCounts.model_validate(summary["terms"]).new == 1


# --- get_codelist_detail: the 404 guard, repositories stubbed ----------------------


def test_an_unknown_codelist_raises_not_found(monkeypatch):
    monkeypatch.setattr(import_service, "require_release", lambda *_a, **_k: {})
    other = {"concept_id": "OTHER"}
    monkeypatch.setattr(
        import_service,
        "diff_codelists",
        lambda *_a, **_k: {
            "all": [other],
            "new": [],
            "updated": [],
            "unchanged": [other],
        },
    )
    monkeypatch.setattr(codelist_service, "staging_session", null_session)

    with pytest.raises(NotFoundException, match="MISSING"):
        codelist_service.get_codelist_detail(date(2025, 9, 26), "MISSING")


# --- diff_codelist_terms / diff_codelist_memberships: scoping ----------------------


def test_diff_codelist_terms_reads_and_diffs_only_that_codelist(monkeypatch):
    seen = {}

    def fake_get_codelist_terms(_session, package_date, codelist_id):
        seen["package_date"], seen["codelist_id"] = package_date, codelist_id
        return [
            {
                "concept_id": "T1",
                "props": {"preferredTerm": "Term T1"},
                "submission_value": "A",
            }
        ]

    monkeypatch.setattr(
        release_repository, "get_codelist_terms", fake_get_codelist_terms
    )
    monkeypatch.setattr(mdr_repository, "get_term_heads", lambda uids, _pd: {})

    result = import_service.diff_codelist_terms(None, "2025-09-26", "C1")

    assert seen == {"package_date": "2025-09-26", "codelist_id": "C1"}
    assert [r["concept_id"] for r in result["new"]] == ["T1"]


def test_diff_codelist_memberships_compares_only_that_codelists_mdr_state(monkeypatch):
    seen = {}

    def fake_get_open_memberships(codelist_uids):
        seen["codelist_uids"] = codelist_uids
        return {("C1", "T2", "B")}

    monkeypatch.setattr(
        mdr_repository, "get_open_memberships", fake_get_open_memberships
    )

    rows = [{"concept_id": "T1", "submission_value": "A"}]
    added, ended = import_service.diff_codelist_memberships("2025-09-26", "C1", rows)

    assert seen == {"codelist_uids": ["C1"]}
    assert [m["term_uid"] for m in added] == ["T1"]
    assert [m["term_uid"] for m in ended] == ["T2"]


# --- to_codelist_review: deriving status rather than storing it -------------------


def test_no_record_is_not_reviewed():
    review = to_codelist_review(None, has_open_finding=True)

    assert review == CodelistReview()


def test_a_record_with_nothing_open_is_reviewed():
    record = {"author_id": "jdoe", "reviewed_at": datetime(2026, 9, 14, 9, 0)}

    review = to_codelist_review(record, has_open_finding=False)

    assert review.status == ReviewStatus.REVIEWED
    assert review.reviewed_by == "jdoe"
    assert review.reviewed_at == datetime(2026, 9, 14, 9, 0)


def test_a_record_with_something_open_is_stale_but_keeps_the_audit_trail():
    record = {"author_id": "jdoe", "reviewed_at": datetime(2026, 9, 14, 9, 0)}

    review = to_codelist_review(record, has_open_finding=True)

    assert review.status == ReviewStatus.REVIEWED_STALE
    assert review.reviewed_by == "jdoe"
    assert review.reviewed_at == datetime(2026, 9, 14, 9, 0)


# --- mark_reviewed: the OPEN-finding guard, get_codelist_detail stubbed -----------


def finding(status, concept_id="T1"):
    return Inconsistency(
        uid=f"finding-{concept_id}-{status}",
        effective_date=date(2025, 9, 26),
        type=InconsistencyType.CONFLICTING_VALUES,
        entity_type=EntityType.TERM,
        concept_id=concept_id,
        status=status,
        detected_at=datetime(2026, 9, 14, 9, 0),
    )


def detail_with(findings=(), terms=()):
    return CodelistDetail(
        codelist_id="C1",
        change_status=ChangeStatus.UNCHANGED,
        findings=list(findings),
        terms=list(terms),
        term_count=len(terms),
        review=CodelistReview(),
    )


class _FakeUser:
    def id(self):
        return "jdoe"


def test_marking_reviewed_is_refused_while_a_codelist_level_finding_is_open(
    monkeypatch,
):
    monkeypatch.setattr(
        codelist_service,
        "get_codelist_detail",
        lambda *_a, **_k: detail_with(findings=[finding(InconsistencyStatus.OPEN)]),
    )

    with pytest.raises(ValidationException, match="1 open or informational finding"):
        codelist_service.mark_reviewed(date(2025, 9, 26), "C1")


def test_marking_reviewed_is_refused_while_a_term_level_finding_is_open(monkeypatch):
    term = CodelistTermSummary(
        concept_id="T1",
        change_status=ChangeStatus.UPDATED,
        findings=[finding(InconsistencyStatus.OPEN)],
    )
    monkeypatch.setattr(
        codelist_service,
        "get_codelist_detail",
        lambda *_a, **_k: detail_with(terms=[term]),
    )

    with pytest.raises(ValidationException, match="1 open or informational finding"):
        codelist_service.mark_reviewed(date(2025, 9, 26), "C1")


def test_marking_reviewed_is_also_refused_by_an_informational_finding(monkeypatch):
    """Review is a wider guarantee than import: import never waits on INFORMATIONAL,
    but "reviewed" means a person looked at everything on the codelist, informational
    items included."""

    monkeypatch.setattr(
        codelist_service,
        "get_codelist_detail",
        lambda *_a, **_k: detail_with(
            findings=[finding(InconsistencyStatus.INFORMATIONAL)]
        ),
    )

    with pytest.raises(ValidationException, match="1 open or informational finding"):
        codelist_service.mark_reviewed(date(2025, 9, 26), "C1")


def test_marking_reviewed_is_refused_on_a_codelist_with_nothing_to_review(
    monkeypatch,
):
    detail = detail_with()
    detail.review = CodelistReview(status=ReviewStatus.NOTHING_TO_REVIEW)
    monkeypatch.setattr(
        codelist_service, "get_codelist_detail", lambda *_a, **_k: detail
    )

    with pytest.raises(ValidationException, match="nothing to review"):
        codelist_service.mark_reviewed(date(2025, 9, 26), "C1")


def test_an_informational_finding_makes_the_detail_view_report_it_unreviewable():
    """`get_codelist_detail`'s `has_open` feeds `to_codelist_review`, which is what
    decides REVIEWED vs REVIEWED_STALE — an informational finding must widen that the
    same way it widens `mark_reviewed`'s guard."""

    assert codelist_service.blocks_review(finding(InconsistencyStatus.INFORMATIONAL))
    assert codelist_service.blocks_review(finding(InconsistencyStatus.OPEN))
    assert not codelist_service.blocks_review(finding(InconsistencyStatus.RESOLVED))
    assert not codelist_service.blocks_review(finding(InconsistencyStatus.IGNORED))


def test_marking_reviewed_checked_against_show_all_not_the_default_filter(
    monkeypatch,
):
    """A finding on a term hidden behind the default `show=changed` filter must still
    block — the guard has to see what `show=all` sees, not what a caller happened to
    request."""

    seen_kwargs = {}

    def fake_detail(_effective_date, _codelist_id, **kwargs):
        seen_kwargs.update(kwargs)
        return detail_with()

    monkeypatch.setattr(codelist_service, "get_codelist_detail", fake_detail)
    monkeypatch.setattr(codelist_service, "staging_session", null_session)
    monkeypatch.setattr(codelist_service, "user", _FakeUser)
    monkeypatch.setattr(
        codelist_review_repository,
        "mark_reviewed",
        lambda *_a, **_k: {"author_id": "jdoe", "reviewed_at": datetime(2026, 9, 14)},
    )

    codelist_service.mark_reviewed(date(2025, 9, 26), "C1")

    assert seen_kwargs == {"show": "all"}


def test_marking_reviewed_with_nothing_open_records_it(monkeypatch):
    seen = {}

    def fake_mark_reviewed(_session, package_date, codelist_id, author_id):
        seen.update(
            package_date=package_date, codelist_id=codelist_id, author_id=author_id
        )
        return {"author_id": author_id, "reviewed_at": datetime(2026, 9, 14, 9, 0)}

    monkeypatch.setattr(
        codelist_service, "get_codelist_detail", lambda *_a, **_k: detail_with()
    )
    monkeypatch.setattr(codelist_service, "staging_session", null_session)
    monkeypatch.setattr(codelist_review_repository, "mark_reviewed", fake_mark_reviewed)
    monkeypatch.setattr(codelist_service, "user", _FakeUser)

    review = codelist_service.mark_reviewed(date(2025, 9, 26), "C1")

    assert seen == {
        "package_date": "2025-09-26",
        "codelist_id": "C1",
        "author_id": "jdoe",
    }
    assert review.status == ReviewStatus.REVIEWED
    assert review.reviewed_by == "jdoe"


# --- clear_review: exists-or-404, otherwise an unconditional no-op ----------------


def test_clearing_review_of_an_unknown_codelist_is_a_404(monkeypatch):
    monkeypatch.setattr(import_service, "require_release", lambda *_a, **_k: {})
    monkeypatch.setattr(
        import_service,
        "diff_codelists",
        lambda *_a, **_k: {"all": [], "new": [], "updated": [], "unchanged": []},
    )
    monkeypatch.setattr(codelist_service, "staging_session", null_session)

    with pytest.raises(NotFoundException, match="MISSING"):
        codelist_service.clear_review(date(2025, 9, 26), "MISSING")


def test_clearing_review_of_a_known_codelist_calls_the_repository(monkeypatch):
    seen = {}
    other = {"concept_id": "C1"}
    monkeypatch.setattr(import_service, "require_release", lambda *_a, **_k: {})
    monkeypatch.setattr(
        import_service,
        "diff_codelists",
        lambda *_a, **_k: {
            "all": [other],
            "new": [],
            "updated": [],
            "unchanged": [other],
        },
    )
    monkeypatch.setattr(codelist_service, "staging_session", null_session)
    monkeypatch.setattr(
        codelist_review_repository,
        "clear_review",
        lambda _session, package_date, codelist_id: seen.update(
            package_date=package_date, codelist_id=codelist_id
        ),
    )

    review = codelist_service.clear_review(date(2025, 9, 26), "C1")

    assert seen == {"package_date": "2025-09-26", "codelist_id": "C1"}
    assert review == CodelistReview()


# --- get_term_detail: memberships and findings, repositories stubbed --------------


def pair_finding(status, codelist_id, term_id="T1"):
    return Inconsistency(
        uid=f"finding-{codelist_id}-{term_id}-{status}",
        effective_date=date(2025, 9, 26),
        type=InconsistencyType.SPONSOR_TERM_DUPLICATE,
        entity_type=EntityType.CODELIST,
        concept_id=codelist_id,
        related_concept_id=term_id,
        status=status,
        detected_at=datetime(2026, 9, 14, 9, 0),
    )


def term_detail_with(
    monkeypatch,
    *,
    staged=None,
    head=None,
    existing=(),
    findings=(),
    codelists=("C1", "C2", "C3"),
    reviews=None,
    usage=None,
    usage_calls=None,
    removed_before=None,
    removed_calls=None,
):
    def get_closed_memberships(uid, before):
        if removed_calls is not None:
            removed_calls.append((uid, before))
        return dict(removed_before or {})

    def get_usage_details(uid):
        if usage_calls is not None:
            usage_calls.append(uid)
        return list(usage or [])

    monkeypatch.setattr(import_service, "require_release", lambda *_a, **_k: {})
    monkeypatch.setattr(
        review_snapshot_service,
        "codelist_rows",
        lambda *_a, **_k: [
            {"codelist_id": c, "name": f"Name {c}", "submission_value": f"SV{c}"}
            for c in codelists
        ],
    )
    monkeypatch.setattr(
        codelist_service,
        "codelist_catalogues",
        lambda *_a, **_k: {c: {"SDTM CT"} for c in codelists if c != "C3"},
    )
    monkeypatch.setattr(release_repository, "get_term", lambda *_a, **_k: staged)
    monkeypatch.setattr(
        mdr_repository,
        "get_term_heads",
        lambda *_a, **_k: {"T1": head} if head else {},
    )
    monkeypatch.setattr(
        mdr_repository, "get_open_memberships_of_terms", lambda _ids: set(existing)
    )
    monkeypatch.setattr(inconsistency_service, "to_model", lambda record: record)
    monkeypatch.setattr(
        inconsistency_repository,
        "get_findings_for_term",
        lambda *_a, **_k: list(findings),
    )
    monkeypatch.setattr(
        inconsistency_repository,
        "get_finding_counts_by_codelist",
        lambda *_a, **_k: {},
    )
    monkeypatch.setattr(
        codelist_review_repository, "get_reviews", lambda *_a, **_k: reviews or {}
    )
    monkeypatch.setattr(
        mdr_repository, "get_closed_memberships_of_term", get_closed_memberships
    )
    monkeypatch.setattr(mdr_repository, "get_usage_details", get_usage_details)
    monkeypatch.setattr(mdr_repository, "get_selections_referencing", lambda _ids: [])
    monkeypatch.setattr(mdr_repository, "get_study_contexts", lambda _uids: {})
    monkeypatch.setattr(
        mdr_repository, "get_catalogues_of_codelists", lambda _uids: set()
    )
    monkeypatch.setattr(mdr_repository, "get_user_names", lambda _ids: {})
    monkeypatch.setattr(
        changelog_repository, "get_changelog_for_term", lambda *_a, **_k: []
    )
    monkeypatch.setattr(codelist_service, "staging_session", null_session)
    return codelist_service.get_term_detail(date(2025, 9, 26), "T1")


def staged_term(memberships, preferred_term="Term"):
    return {
        "props": {"preferredTerm": preferred_term, "definition": "D", "synonyms": []},
        "memberships": [
            {"codelist_id": c, "submission_value": sv} for c, sv in memberships
        ],
    }


def mdr_head(preferred_term="Term"):
    return {
        "props": {
            "preferred_term": preferred_term,
            "definition": "D",
            "concept_id": "T1",
            "synonyms": [],
        },
        "version": "1.0",
    }


def test_a_term_in_neither_release_nor_mdr_raises_not_found(monkeypatch):
    with pytest.raises(NotFoundException, match="T1"):
        term_detail_with(monkeypatch)


def test_a_term_new_to_mdr_reports_every_attribute_as_a_change(monkeypatch):
    detail = term_detail_with(monkeypatch, staged=staged_term([("C1", "A")]))

    assert detail.change_status == ChangeStatus.NEW
    assert {c.field for c in detail.changes} == {"preferred_term", "definition"}
    assert [c.membership_change for c in detail.codelists] == [MembershipChange.ADDED]


def test_an_unchanged_term_reports_no_changes_but_every_attribute(monkeypatch):
    detail = term_detail_with(
        monkeypatch,
        staged=staged_term([("C1", "A")]),
        head=mdr_head(),
        existing=[("C1", "T1", "A")],
    )

    assert detail.change_status == ChangeStatus.UNCHANGED
    assert detail.changes == []
    assert [a.field for a in detail.attributes] == [
        "preferred_term",
        "definition",
        "synonyms",
    ]
    assert detail.codelists[0].membership_change is None
    assert detail.codelists[0].previous_submission_value is None


def test_each_codelist_reports_whether_the_release_opens_or_closes_it(monkeypatch):
    detail = term_detail_with(
        monkeypatch,
        staged=staged_term([("C1", "A"), ("C2", "NEW")], preferred_term="Renamed"),
        head=mdr_head(),
        existing=[("C1", "T1", "A"), ("C2", "T1", "OLD"), ("C3", "T1", "GONE")],
    )

    assert detail.change_status == ChangeStatus.UPDATED
    by_id = {c.codelist_id: c for c in detail.codelists}
    assert list(by_id) == ["C1", "C2", "C3"]
    assert by_id["C1"].membership_change is None
    assert by_id["C2"].membership_change is None
    assert by_id["C2"].term_submission_value == "NEW"
    assert by_id["C2"].previous_submission_value == "OLD"
    assert by_id["C3"].membership_change == MembershipChange.ENDED
    assert by_id["C3"].term_submission_value == "GONE"
    assert by_id["C1"].name == "Name C1"
    assert by_id["C1"].submission_value == "SVC1"


def test_an_mdr_membership_outside_the_release_is_left_out(monkeypatch):
    detail = term_detail_with(
        monkeypatch,
        staged=staged_term([("C1", "A")]),
        head=mdr_head(),
        existing=[("C1", "T1", "A"), ("OTHER", "T1", "X")],
    )

    assert [c.codelist_id for c in detail.codelists] == ["C1"]


def test_a_term_the_release_no_longer_ships_is_read_from_mdr(monkeypatch):
    detail = term_detail_with(
        monkeypatch,
        head=mdr_head(preferred_term="Old name"),
        existing=[("C1", "T1", "A")],
    )

    assert detail.change_status is None
    assert detail.preferred_term == "Old name"
    assert detail.changes == []
    assert detail.codelists[0].membership_change == MembershipChange.ENDED


def test_term_findings_stay_top_level_and_pair_findings_go_to_their_codelist(
    monkeypatch,
):
    term_wide = finding(InconsistencyStatus.OPEN)
    in_c2 = pair_finding(InconsistencyStatus.IGNORED, "C2")
    detail = term_detail_with(
        monkeypatch,
        staged=staged_term([("C1", "A"), ("C2", "B")]),
        head=mdr_head(),
        existing=[("C1", "T1", "A"), ("C2", "T1", "B")],
        findings=[term_wide, in_c2],
    )

    assert detail.findings == [term_wide]
    by_id = {c.codelist_id: c for c in detail.codelists}
    assert by_id["C1"].findings == []
    assert by_id["C2"].findings == [in_c2]


def test_a_codelist_only_a_finding_names_is_listed_without_a_membership(
    monkeypatch,
):
    detail = term_detail_with(
        monkeypatch,
        staged=staged_term([("C1", "A")]),
        head=mdr_head(),
        existing=[("C1", "T1", "A")],
        findings=[pair_finding(InconsistencyStatus.RESOLVED, "C2")],
    )

    by_id = {c.codelist_id: c for c in detail.codelists}
    assert by_id["C2"].membership_change is None
    assert by_id["C2"].term_submission_value is None
    assert len(by_id["C2"].findings) == 1


def test_a_terms_review_is_inherited_from_the_codelists_holding_it(monkeypatch):
    marked = reviewed("jdoe", datetime(2026, 9, 14, 9, 0))
    detail = term_detail_with(
        monkeypatch,
        staged=staged_term([("C1", "A")]),
        head=mdr_head(),
        existing=[("C1", "T1", "A"), ("C2", "T1", "B")],
        reviews={"C1": marked, "C2": marked},
    )

    assert detail.review.status == ReviewStatus.REVIEWED
    assert detail.codelists[0].review.status == ReviewStatus.REVIEWED


def test_an_open_finding_makes_an_inherited_review_stale(monkeypatch):
    marked = reviewed("jdoe", datetime(2026, 9, 14, 9, 0))
    detail = term_detail_with(
        monkeypatch,
        staged=staged_term([("C1", "A")]),
        head=mdr_head(),
        existing=[("C1", "T1", "A")],
        findings=[finding(InconsistencyStatus.OPEN)],
        reviews={"C1": marked},
    )

    assert detail.review.status == ReviewStatus.REVIEWED_STALE


def usage_row(name, labels=("ActivityItem",)):
    """One live library consumer, as `mdr_repository.get_usage_details` returns it."""

    return {
        "uid": "T1",
        "through": "selected in context",
        "relationship": "HAS_CT_TERM",
        "consumer_id": f"id-{name}",
        "consumer_labels": list(labels),
        "props": {},
        "codelist_ids": ["C1"],
        "versions": [],
        "template_versions": [],
        "item_owners": [
            {
                "owner_id": f"owner-{name}",
                "labels": ["ConceptValue", "ActivityInstanceValue"],
                "name": name,
                "uid": f"AI_{name}",
                "status": "Final",
                "version": "1.0",
                "author": None,
                "at": None,
            }
        ],
        "attachments": [],
        "actions": [],
        "selected": [],
        "parents": [],
    }


def test_a_terms_usage_is_listed_in_the_library_by_name(monkeypatch):
    detail = term_detail_with(
        monkeypatch,
        staged=staged_term([("C1", "A")]),
        head=mdr_head(),
        existing=[("C1", "T1", "A")],
        usage=[usage_row("Weight"), usage_row("Height")],
    )

    assert [(i.kind, i.name) for i in detail.usage.library] == [
        ("Activity instance", "Height"),
        ("Activity instance", "Weight"),
    ]
    assert detail.usage.total == 2
    assert detail.usage.studies == []


def test_a_new_term_is_not_looked_up_for_usage(monkeypatch):
    calls: list[Any] = []
    detail = term_detail_with(
        monkeypatch,
        staged=staged_term([("C1", "A")]),
        usage=[usage_row("Weight")],
        usage_calls=calls,
    )

    assert not calls
    assert detail.usage.total == 0


def test_a_dropped_terms_usage_is_still_read(monkeypatch):
    detail = term_detail_with(
        monkeypatch,
        head=mdr_head(),
        existing=[("C1", "T1", "A")],
        usage=[usage_row("Weight")],
    )

    assert detail.usage.library_count == 1


def test_the_dashboard_reports_decisions_not_yet_applied_by_an_analysis(monkeypatch):
    """The page warns from this: a decision only reaches the staged values with the
    next analysis, and the count is of CDISC conflicts, not sponsor impact findings."""

    seen = {}

    def pending(_session, package_date, types):
        seen["args"] = (package_date, types)
        return 3

    release = {"status": "ANALYZED", "assessed_at": None}
    monkeypatch.setattr(codelist_service, "staging_session", null_session)
    monkeypatch.setattr(import_service, "require_release", lambda *_a, **_k: release)
    monkeypatch.setattr(
        review_snapshot_service,
        "dashboard_inputs",
        lambda *_a, **_k: (
            {
                "catalogues": [],
                "codelists": {},
                "terms": {},
                "memberships_added": 0,
                "memberships_ended": 0,
                "membership_changes": {},
            },
            [],
        ),
    )
    monkeypatch.setattr(import_service, "import_blockers", lambda *_a, **_k: [])
    monkeypatch.setattr(
        inconsistency_repository, "get_finding_counts_by_codelist", lambda *_a: {}
    )
    monkeypatch.setattr(codelist_review_repository, "get_reviews", lambda *_a: {})
    monkeypatch.setattr(codelist_service, "codelist_catalogues", lambda *_a: {})
    monkeypatch.setattr(
        inconsistency_repository, "count_by_type_and_status", lambda *_a: []
    )
    monkeypatch.setattr(
        inconsistency_repository, "count_decisions_since_analysis", pending
    )

    dashboard = codelist_service.dashboard(date(2025, 9, 26))

    assert dashboard.inconsistencies.pending_decisions == 3
    package_date, types = seen["args"]
    assert package_date == "2025-09-26"
    assert "CONFLICTING_VALUES" in types
    assert "SPONSOR_TERM_DUPLICATE" not in types


# --- changed attributes and changelog flags on the list rows -----------------------


def updated_codelist_row(concept_id, head, **attributes):
    return {
        "concept_id": concept_id,
        "attributes": attributes,
        "head": {"props": head},
    }


def test_an_updated_codelist_names_the_attributes_it_changes():
    result = build_codelists(
        codelists=buckets(
            updated=[
                updated_codelist_row(
                    "C1",
                    {"name": "Old", "definition": "Same", "synonyms": ["a"]},
                    name="New",
                    definition="Same",
                    synonyms=["a", "b"],
                )
            ]
        )
    )

    _, summary = result["C1"]
    assert summary.impacted == ["name", "synonyms"]


def test_a_new_or_unchanged_codelist_names_no_attributes():
    result = build_codelists(
        codelists=buckets(
            new=[codelist_delta_row("C1")], unchanged=[codelist_delta_row("C2")]
        )
    )

    assert result["C1"][1].impacted == []
    assert result["C2"][1].impacted == []


def summarise_one_codelist(subjects, submission_value="LBTEST"):
    row = {
        "codelist_id": "C1",
        "name": "Codelist",
        "submission_value": submission_value,
        "change_status": "UNCHANGED",
        "impacted": [],
        "term_new": 0,
        "term_updated": 0,
        "term_unchanged": 0,
        "term_new_examples": [],
        "term_updated_examples": [],
        "memberships_added": 0,
        "memberships_ended": 0,
        "changed_in_scope": False,
    }
    [(_, summary)] = codelist_service.summarise_codelists(
        [row], {}, {}, changelog_subjects=subjects
    )
    return summary


@pytest.mark.parametrize(
    "subjects, expected",
    [
        (None, False),
        ({"concept_ids": set(), "codelist_short_names": set()}, False),
        ({"concept_ids": {"C1"}, "codelist_short_names": set()}, True),
        ({"concept_ids": set(), "codelist_short_names": {"LBTEST"}}, True),
        # A note about one of its terms is not a note about the codelist.
        ({"concept_ids": {"T1"}, "codelist_short_names": {"OTHER"}}, False),
    ],
    ids=["none-read", "empty", "by-code", "by-short-name", "about-something-else"],
)
def test_a_codelist_flags_a_changelog_entry_about_itself(subjects, expected):
    assert summarise_one_codelist(subjects).has_changelog is expected


def test_a_term_flags_a_changelog_entry_about_it():
    rows = [
        {
            "concept_id": concept_id,
            "preferred_term": "Term",
            "change_status": "CHANGED",
            "impacted": ["definition"],
            "changes": [],
            "memberships_added": 0,
            "memberships_ended": 0,
            "codelist_count": 1,
            "covering_codelist_ids": [],
        }
        for concept_id in ("T1", "T2")
    ]

    terms = codelist_service.summarise_terms(
        rows,
        {},
        {},
        changelog_subjects={"concept_ids": {"T1"}, "codelist_short_names": set()},
    )

    assert {term.concept_id: term.has_changelog for term in terms} == {
        "T1": True,
        "T2": False,
    }


def test_a_term_counts_the_memberships_this_release_opens_and_closes():
    """Added to one codelist, removed from two, and still held by the rest."""

    result = build_terms(
        terms=buckets(unchanged=[term_row("T1")]),
        memberships=[membership(c, "T1", "A") for c in ("C1", "C2", "C3", "C4")],
        added=[delta_membership("C1", "T1", "A")],
        ended=[delta_membership("C8", "T1", "A"), delta_membership("C9", "T1", "A")],
    )

    term = result["T1"]
    assert (term.memberships.added, term.memberships.ended) == (1, 2)
    # Held by four once the release lands, one of them new: three stay.
    assert term.codelist_count - term.memberships.added == 3


def test_a_submission_value_change_is_neither_an_added_nor_a_removed_membership():
    result = build_terms(
        terms=buckets(unchanged=[term_row("T1")]),
        memberships=[membership("C1", "T1", "NEW")],
        added=[delta_membership("C1", "T1", "NEW")],
        ended=[delta_membership("C1", "T1", "OLD")],
    )

    assert result["T1"].memberships.added == 0
    assert result["T1"].memberships.ended == 0


def test_a_deleted_term_is_removed_from_every_codelist_that_held_it():
    result = build_terms(
        terms=buckets(),
        memberships=[],
        ended=[delta_membership("C1", "T1", "A"), delta_membership("C2", "T1", "A")],
    )

    assert (result["T1"].memberships.added, result["T1"].memberships.ended) == (0, 2)


# --- list filters: term membership (codelists), attributes changed (terms) ---------


def codelist_with_term_changes(codelist_id, *, added=0, updated=0, ended=0):
    return True, CodelistSummary(
        codelist_id=codelist_id,
        change_status=ChangeStatus.UNCHANGED,
        term_changes=ChangeCounts(updated=updated),
        memberships=MembershipChanges(added=added, ended=ended),
        findings=FindingStatusCounts(),
        review=CodelistReview(),
    )


@pytest.mark.parametrize(
    "term_membership, expected",
    [
        (TermMembershipFilter.ADDED, ["C1"]),
        (TermMembershipFilter.CHANGED, ["C2"]),
        (TermMembershipFilter.REMOVED, ["C3"]),
        (None, ["C1", "C2", "C3"]),
    ],
)
def test_codelists_filter_on_the_term_change_each_chip_shows(
    monkeypatch, term_membership, expected
):
    summaries = [
        codelist_with_term_changes("C1", added=2),
        codelist_with_term_changes("C2", updated=1),
        codelist_with_term_changes("C3", ended=4),
    ]

    page = list_with(monkeypatch, summaries, term_membership=term_membership)

    assert [c.codelist_id for c in page.items] == expected


def term_with_impact(concept_id, change_status, impacted=()):
    return TermSummary(
        concept_id=concept_id,
        change_status=change_status,
        impacted=list(impacted),
        findings=FindingStatusCounts(),
        review=CodelistReview(),
    )


@pytest.mark.parametrize(
    "attributes_changed, expected",
    [
        (True, ["T1"]),
        (False, ["T2"]),
        (None, ["T1", "T2", "T3", "T4"]),
    ],
)
def test_terms_filter_on_whether_their_attributes_change(
    monkeypatch, attributes_changed, expected
):
    summaries = [
        term_with_impact("T1", TermChangeStatus.CHANGED, [ImpactedProperty.DEFINITION]),
        # Listed for its memberships alone.
        term_with_impact("T2", TermChangeStatus.CHANGED, [ImpactedProperty.MEMBERSHIP]),
        # New and dropped terms are neither changed nor unchanged.
        term_with_impact("T3", TermChangeStatus.NEW),
        term_with_impact("T4", TermChangeStatus.DELETED, [ImpactedProperty.MEMBERSHIP]),
    ]

    page = list_terms_with(
        monkeypatch, summaries, attributes_changed=attributes_changed
    )

    assert [t.concept_id for t in page.items] == expected


def test_a_term_changing_attributes_and_membership_counts_as_changed(monkeypatch):
    summaries = [
        term_with_impact(
            "T1",
            TermChangeStatus.CHANGED,
            [ImpactedProperty.DEFINITION, ImpactedProperty.MEMBERSHIP],
        )
    ]

    page = list_terms_with(monkeypatch, summaries, attributes_changed=True)

    assert [t.concept_id for t in page.items] == ["T1"]


def test_a_codelists_findings_are_split_between_itself_and_its_terms():
    row = {
        "codelist_id": "C1",
        "name": "Codelist",
        "submission_value": "LB",
        "change_status": "UNCHANGED",
        "impacted": [],
        "term_new": 0,
        "term_updated": 0,
        "term_unchanged": 0,
        "term_new_examples": [],
        "term_updated_examples": [],
        "memberships_added": 0,
        "memberships_ended": 0,
        "changed_in_scope": False,
    }

    [(_, summary)] = codelist_service.summarise_codelists(
        [row],
        {"C1": {"OPEN": 3, "INFORMATIONAL": 2, "RESOLVED": 1}},
        {},
        term_finding_counts={"C1": {"OPEN": 2, "INFORMATIONAL": 2}},
    )

    assert (summary.findings.open, summary.findings.informational) == (3, 2)
    assert (summary.codelist_findings.open, summary.codelist_findings.resolved) == (
        1,
        1,
    )
    assert summary.codelist_findings.informational == 0
    assert (summary.term_findings.open, summary.term_findings.informational) == (2, 2)


def test_per_entity_finding_counts_add_up_to_the_codelists_total():
    by_entity = {"CODELIST": {"OPEN": 1, "RESOLVED": 2}, "TERM": {"OPEN": 3}}

    assert codelist_service.sum_counts(by_entity.values()) == {
        "OPEN": 4,
        "RESOLVED": 2,
    }


def term_moving_between_codelists(concept_id, *, added=0, ended=0):
    return TermSummary(
        concept_id=concept_id,
        change_status=TermChangeStatus.CHANGED,
        impacted=[ImpactedProperty.MEMBERSHIP],
        memberships=MembershipChanges(added=added, ended=ended),
        findings=FindingStatusCounts(),
        review=CodelistReview(),
    )


@pytest.mark.parametrize(
    "membership_change, expected",
    [
        (MembershipChange.ADDED, ["T1"]),
        (MembershipChange.ENDED, ["T2"]),
        (None, ["T1", "T2", "T3"]),
    ],
)
def test_terms_filter_on_the_codelists_they_join_or_leave(
    monkeypatch, membership_change, expected
):
    summaries = [
        term_moving_between_codelists("T1", added=1),
        term_moving_between_codelists("T2", ended=2),
        term_moving_between_codelists("T3"),
    ]

    page = list_terms_with(monkeypatch, summaries, membership_change=membership_change)

    assert [t.concept_id for t in page.items] == expected


def test_the_term_filters_combine():
    changed_and_added = term_with_impact(
        "T1", TermChangeStatus.CHANGED, [ImpactedProperty.DEFINITION]
    )
    changed_and_added.memberships = MembershipChanges(added=1)
    membership_only = term_moving_between_codelists("T2", added=1)

    matcher = codelist_service.all_of(
        codelist_service.attributes_changed_matcher(True),
        codelist_service.membership_change_matcher(MembershipChange.ADDED),
    )

    assert matcher(changed_and_added) is True
    assert matcher(membership_only) is False
    assert codelist_service.all_of(None, None) is None


# --- term search by submission value -----------------------------------------------


def test_a_term_carries_its_submission_value_in_every_codelist_it_is_in():
    result = build_terms(
        terms=buckets(unchanged=[term_row("T1")]),
        memberships=[
            membership("C1", "T1", "APRELSUB"),
            membership("C2", "T1", "APRELSUB"),
            membership("C3", "T1", "OTHER"),
        ],
        added=[delta_membership("C1", "T1", "APRELSUB")],
    )

    assert result["T1"].submission_values == ["APRELSUB", "OTHER"]


def test_a_term_leaving_a_codelist_keeps_the_value_it_had_there():
    result = build_terms(
        terms=buckets(),
        memberships=[],
        ended=[delta_membership("C1", "T1", "GONE")],
    )

    assert result["T1"].submission_values == ["GONE"]


def test_a_term_listed_only_for_its_membership_is_found_by_its_submission_value(
    monkeypatch,
):
    """A term added to a codelist with nothing else changed is listed, and reviewers look
    for it by the submission value it has there, not by its concept id."""

    delta = {
        "terms": buckets(unchanged=[term_row("C147175", "Relationship")]),
        "memberships_added": [delta_membership("C66734", "C147175", "APRELSUB")],
        "memberships_ended": [],
    }
    rows = review_snapshot_service.build_term_rows(
        delta, [membership("C66734", "C147175", "APRELSUB")], {}
    )
    monkeypatch.setattr(import_service, "require_release", lambda *_a, **_k: {})
    monkeypatch.setattr(review_snapshot_service, "term_rows", lambda *_a, **_k: rows)
    monkeypatch.setattr(
        inconsistency_repository, "get_finding_counts_by_term", lambda *_a, **_k: {}
    )
    monkeypatch.setattr(codelist_review_repository, "get_reviews", lambda *_a, **_k: {})
    monkeypatch.setattr(
        changelog_repository, "get_changelog_subjects", lambda *_a, **_k: {}
    )
    monkeypatch.setattr(codelist_service, "staging_session", null_session)

    page = codelist_service.list_terms(date(2025, 9, 26), search="aprelsub")

    assert [t.concept_id for t in page.items] == ["C147175"]
    assert page.items[0].change_status == TermChangeStatus.CHANGED


def test_a_term_put_back_into_a_codelist_says_when_it_was_taken_out(monkeypatch):
    """MDR never deletes a term, so one that returns is not new - its membership is."""

    detail = term_detail_with(
        monkeypatch,
        staged=staged_term([("C1", "A")]),
        head=mdr_head(),
        removed_before={"C1": datetime(2021, 9, 24)},
    )

    assert detail.change_status == ChangeStatus.UNCHANGED
    [codelist] = detail.codelists
    assert codelist.membership_change == MembershipChange.ADDED
    assert codelist.previously_removed_on == date(2021, 9, 24)


def test_a_term_added_to_a_codelist_it_was_never_in_has_no_earlier_removal(
    monkeypatch,
):
    detail = term_detail_with(
        monkeypatch,
        staged=staged_term([("C1", "A")]),
        head=mdr_head(),
        removed_before={"C2": datetime(2021, 9, 24)},
    )

    assert detail.codelists[0].previously_removed_on is None


def test_mdr_is_asked_about_earlier_removals_only_when_a_membership_is_added(
    monkeypatch,
):
    calls: list[tuple[str, str]] = []

    detail = term_detail_with(
        monkeypatch,
        staged=staged_term([("C1", "A")]),
        head=mdr_head(),
        existing=[("C1", "T1", "A")],
        removed_calls=calls,
    )

    assert detail.codelists[0].membership_change is None
    assert calls == []

    term_detail_with(
        monkeypatch,
        staged=staged_term([("C1", "A")]),
        head=mdr_head(),
        removed_calls=calls,
    )

    assert calls == [("T1", "2025-09-26")]


def test_a_term_names_the_catalogues_of_the_codelists_holding_it(monkeypatch):
    """A codelist the release does not ship has none, so it adds nothing."""

    detail = term_detail_with(
        monkeypatch,
        staged=staged_term([("C1", "A"), ("C2", "A")]),
        head=mdr_head(),
        existing=[("C1", "T1", "A"), ("C2", "T1", "A"), ("C3", "T1", "A")],
    )

    assert detail.catalogues == ["SDTM CT"]


def test_a_term_in_no_shipped_codelist_names_no_catalogue(monkeypatch):
    detail = term_detail_with(
        monkeypatch,
        head=mdr_head(),
        existing=[("C3", "T1", "A")],
        codelists=("C3",),
    )

    assert detail.catalogues == []


# --- sponsor_terms_of: who last changed a sponsor term ----------------------------


def sponsor_row(**overrides):
    row = {
        "codelist_uid": "C1",
        "uid": "S1",
        "library_name": "Sponsor",
        "name": "Widget",
        "submission_value": "WIDGET",
        "definition": "A widget.",
        "name_author": "alice",
        "name_changed_at": "2026-01-01T09:00:00.000000000+00:00",
        "attributes_author": "bob",
        "attributes_changed_at": "2026-03-01T09:00:00.000000000+00:00",
    }
    return {**row, **overrides}


def test_a_sponsor_terms_last_change_is_the_later_of_its_name_and_attributes(
    monkeypatch,
):
    monkeypatch.setattr(
        mdr_repository,
        "get_sponsor_terms_in_codelists",
        lambda _uids: [
            sponsor_row(),
            sponsor_row(uid="S2", name_changed_at="2026-06-01T09:00:00+00:00"),
        ],
    )
    monkeypatch.setattr(mdr_repository, "get_user_names", lambda _ids: {"bob": "Bob B"})

    first, second = codelist_service.sponsor_terms_of("C1")

    assert (first.last_changed_by, first.last_changed_at.month) == ("Bob B", 3)
    assert (second.last_changed_by, second.last_changed_at.month) == ("alice", 6)


def test_a_sponsor_term_with_no_recorded_author_has_no_last_change(monkeypatch):
    monkeypatch.setattr(
        mdr_repository,
        "get_sponsor_terms_in_codelists",
        lambda _uids: [
            sponsor_row(
                name_author=None,
                name_changed_at=None,
                attributes_author=None,
                attributes_changed_at=None,
            )
        ],
    )
    monkeypatch.setattr(mdr_repository, "get_user_names", lambda _ids: {})

    [term] = codelist_service.sponsor_terms_of("C1")

    assert (term.last_changed_by, term.last_changed_at) == (None, None)
