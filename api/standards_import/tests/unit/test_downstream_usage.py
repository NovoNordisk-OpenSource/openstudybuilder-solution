"""How references to a term are grouped, ordered and described for a reviewer.

`build_downstream_usage` is pure: it takes the rows `mdr_repository` returns and says what
they mean, so everything here is rows in, report out.
"""

from standards_import.models.codelists import CTPackageImpact, UsageSeverity
from standards_import.services import downstream_usage_service as service

CATALOGUES = {"SDTM CT"}


def study_row(
    consumer_id,
    study_uid,
    labels=("StudySelection", "StudyObjective"),
    status="DRAFT",
    open_=True,
    version=None,
    selected=(),
    parents=(),
    actions=(),
    props=None,
):
    return {
        "uid": "T1",
        "through": "selected in context",
        "relationship": "HAS_DOSE_FREQUENCY",
        "consumer_id": consumer_id,
        "consumer_labels": list(labels),
        "props": props or {"uid": consumer_id},
        "codelist_ids": ["C1"],
        "versions": [],
        "template_versions": [],
        "item_owners": [],
        "attachments": [
            {
                "study_uid": study_uid,
                "status": status,
                "open": open_,
                "version": version,
            }
        ],
        "actions": list(actions),
        "selected": list(selected),
        "parents": list(parents),
    }


def library_row(
    consumer_id, name, labels=("ConceptValue", "UnitDefinitionValue"), uid=None
):
    return {
        "uid": "T1",
        "through": "selected in context",
        "relationship": "HAS_CT_UNIT",
        "consumer_id": consumer_id,
        "consumer_labels": list(labels),
        "props": {"name": name},
        "codelist_ids": ["C1"],
        "versions": [
            {
                "uid": uid or f"UD_{consumer_id}",
                "status": "Final",
                "version": "2.0",
                "author": "alice",
                "at": "2026-10-01T09:00:00.000000000+00:00",
            }
        ],
        "template_versions": [],
        "item_owners": [],
        "attachments": [],
        "actions": [],
        "selected": [],
        "parents": [],
    }


def study_context(uid, number, packages=(), status="DRAFT"):
    return {
        "uid": uid,
        "prefix": "ABC",
        "number": number,
        "acronym": None,
        "open_versions": [{"status": status, "start": "2026-01-01T00:00:00Z"}],
        "packages": list(packages),
    }


def package(name, effective_date, catalogue="SDTM CT", extends=None):
    return {
        "uid": name,
        "name": name,
        "effective_date": effective_date,
        "extends": extends,
        "catalogues": [catalogue],
    }


def build(rows, studies=None, referencing=(), owners=None, users=None):
    return service.build_downstream_usage(
        rows,
        list(referencing),
        owners or {},
        studies or {},
        CATALOGUES,
        users or {},
    )


def test_nothing_downstream_is_an_empty_report():
    usage = build([])

    assert usage.total == 0
    assert usage.studies == []
    assert usage.library == []


def test_studies_are_ordered_most_severe_first():
    """Live and reached, live but pinned older, locked or released — whatever order the
    graph happened to return them in."""

    rows = [
        study_row("a", "S_LOCKED", status="LOCKED", open_=True, version="1.0"),
        study_row("b", "S_OLDER"),
        study_row("c", "S_LIVE"),
    ]
    studies = {
        "S_LOCKED": study_context("S_LOCKED", "1", status="LOCKED"),
        "S_OLDER": study_context(
            "S_OLDER", "2", [package("Sponsor SDTM CT 2026-01-05", "2026-01-05")]
        ),
        "S_LIVE": study_context("S_LIVE", "3"),
    }

    usage = build(rows, studies)

    assert [(s.study_uid, s.severity) for s in usage.studies] == [
        ("S_LIVE", UsageSeverity.LIVE_STUDY),
        ("S_OLDER", UsageSeverity.LIVE_STUDY_OLDER_CT_PACKAGE),
        ("S_LOCKED", UsageSeverity.FROZEN_STUDY),
    ]


def test_a_study_with_no_sponsor_package_reads_the_current_terminology():
    usage = build([study_row("a", "S1")], {"S1": study_context("S1", "1")})

    assert usage.studies[0].ct_impact == CTPackageImpact.NO_SPONSOR_PACKAGE
    assert usage.studies[0].ct_package is None
    assert usage.studies[0].severity == UsageSeverity.LIVE_STUDY


def test_a_sponsor_package_always_shields_the_study_whatever_its_date():
    """Dated by when it was made, so older than the release by definition."""

    packages = [
        package(
            "Sponsor SDTM CT 2099-01-05",
            "2099-01-05",
            extends="SDTM CT 2025-03-28",
        )
    ]
    usage = build([study_row("a", "S1")], {"S1": study_context("S1", "1", packages)})

    study = usage.studies[0]
    assert study.ct_impact == CTPackageImpact.SPONSOR_PACKAGE
    assert study.severity == UsageSeverity.LIVE_STUDY_OLDER_CT_PACKAGE
    assert study.ct_package.name == "Sponsor SDTM CT 2099-01-05"
    assert study.ct_package.cdisc_package == "SDTM CT 2025-03-28"


def test_only_the_sponsor_package_of_the_catalogue_in_question_counts():
    """A sponsor package for ADaM says nothing about SDTM."""

    packages = [package("Sponsor ADAM CT 2020-01-01", "2020-01-01", "ADAM CT")]
    usage = build([study_row("a", "S1")], {"S1": study_context("S1", "1", packages)})

    assert usage.studies[0].ct_impact == CTPackageImpact.NO_SPONSOR_PACKAGE


def test_a_cdisc_package_does_not_shield_the_study():
    packages = [package("SDTM CT 2025-03-28", "2025-03-28T00:00:00.000000000+00:00")]
    usage = build([study_row("a", "S1")], {"S1": study_context("S1", "1", packages)})

    assert usage.studies[0].ct_impact == CTPackageImpact.NO_SPONSOR_PACKAGE
    assert usage.studies[0].ct_package is None


def test_the_newest_of_several_sponsor_packages_is_shown():
    packages = [
        package("Sponsor SDTM CT 2026-01-05", "2026-01-05"),
        package("Sponsor SDTM CT 2026-06-05", "2026-06-05"),
    ]
    usage = build([study_row("a", "S1")], {"S1": study_context("S1", "1", packages)})

    assert usage.studies[0].ct_package.name == "Sponsor SDTM CT 2026-06-05"


def test_a_study_only_a_locked_version_refers_to_is_not_live_whatever_its_package():
    packages = [package("Sponsor SDTM CT 2026-11-02", "2026-11-02")]
    usage = build(
        [study_row("a", "S1", status="LOCKED", version="1.0")],
        {"S1": study_context("S1", "1", packages, status="LOCKED")},
    )

    study = usage.studies[0]
    assert study.live is False
    assert study.severity == UsageSeverity.FROZEN_STUDY
    assert study.status == "LOCKED"
    assert [(v.status, v.version) for v in study.items[0].study_versions] == [
        ("LOCKED", "1.0")
    ]


def test_a_selection_shared_by_the_draft_and_a_lock_says_both():
    row = study_row("a", "S1")
    row["attachments"].append(
        {"study_uid": "S1", "status": "LOCKED", "open": False, "version": "1.0"}
    )

    usage = build([row], {"S1": study_context("S1", "1")})

    assert usage.studies[0].live is True
    assert [
        (v.status, v.version) for v in usage.studies[0].items[0].study_versions
    ] == [("DRAFT", None), ("LOCKED", "1.0")]


def test_a_study_selection_is_named_by_what_it_selects():
    row = study_row(
        "a", "S1", selected=["<p>Time to <b>first</b>&nbsp;occurrence of MACE</p>"]
    )

    usage = build([row], {"S1": study_context("S1", "1")})

    item = usage.studies[0].items[0]
    assert item.kind == "Study objective"
    assert item.name == "Time to first occurrence of MACE"


def test_a_dosing_is_placed_by_the_compound_it_belongs_to():
    row = study_row(
        "a",
        "S1",
        labels=("StudySelection", "StudyCompoundDosing"),
        parents=[
            {
                "labels": ["StudyCompound", "StudySelection"],
                "name": None,
                "selected": ["Metformin"],
            },
            {
                "labels": ["StudyElement", "StudySelection"],
                "name": "Screening",
                "selected": [],
            },
            {
                "labels": ["StudyActivitySchedule", "StudySelection"],
                "name": None,
                "selected": [],
            },
        ],
    )

    item = build([row], {"S1": study_context("S1", "1")}).studies[0].items[0]

    assert item.kind == "Study compound dosing"
    assert item.used_as == "Dose frequency"
    assert item.context == ["Study compound: Metformin", "Study element: Screening"]


def test_the_latest_change_to_a_selection_names_who_made_it():
    row = study_row(
        "a",
        "S1",
        actions=[
            {"author": "alice", "at": "2026-08-01T10:00:00Z"},
            {"author": "bob", "at": "2026-09-01T10:00:00Z"},
        ],
    )

    item = (
        build([row], {"S1": study_context("S1", "1")}, users={"bob": "Bob B"})
        .studies[0]
        .items[0]
    )

    assert item.last_changed_by == "Bob B"
    assert item.last_changed_at.month == 9


def test_an_unknown_author_is_shown_as_their_id():
    row = study_row(
        "a", "S1", actions=[{"author": "ghost", "at": "2026-09-01T10:00:00Z"}]
    )

    item = build([row], {"S1": study_context("S1", "1")}).studies[0].items[0]

    assert item.last_changed_by == "ghost"


def test_the_study_is_known_by_its_id_and_status():
    usage = build([study_row("a", "S1")], {"S1": study_context("S1", "0042")})

    assert usage.studies[0].study_id == "ABC-0042"
    assert usage.studies[0].status == "DRAFT"


def test_library_objects_say_what_they_are_and_who_changed_them():
    usage = build([library_row("u1", "mg")], users={"alice": "Alice A"})

    item = usage.library[0]
    assert (item.kind, item.name, item.uid) == ("Unit definition", "mg", "UD_u1")
    assert (item.status, item.version) == ("Final", "2.0")
    assert item.last_changed_by == "Alice A"
    assert item.used_as == "CT unit"
    assert usage.studies == []


def test_one_library_object_referring_twice_is_listed_once_and_counted_twice():
    usage = build(
        [library_row("u1", "mg", uid="UD_1"), library_row("u1b", "mg", uid="UD_1")]
    )

    assert len(usage.library) == 1
    assert usage.library[0].references == 2
    assert usage.library_count == 2


def test_an_activity_instance_a_study_selects_appears_in_the_library_and_the_study():
    item_row = library_row("item1", "ignored", labels=("ActivityItem",))
    item_row["versions"] = []
    item_row["relationship"] = "HAS_CT_TERM"
    item_row["item_owners"] = [
        {
            "owner_id": "aiv1",
            "labels": ["ConceptValue", "ActivityInstanceValue"],
            "name": "Systolic Blood Pressure",
            "uid": "ActivityInstance_000001",
            "status": "Final",
            "version": "2.0",
            "author": None,
            "at": None,
        }
    ]
    selection = study_row(
        "sai1",
        "S1",
        labels=("StudySelection", "StudyActivityInstance"),
        selected=["Systolic Blood Pressure"],
    )
    selection["owner_id"] = "aiv1"
    selection["relationship"] = "HAS_SELECTED_ACTIVITY_INSTANCE"

    usage = build(
        [item_row],
        {"S1": study_context("S1", "1")},
        referencing=[selection],
        owners={"aiv1": item_row},
    )

    assert [(i.kind, i.name) for i in usage.library] == [
        ("Activity instance", "Systolic Blood Pressure")
    ]
    study_item = usage.studies[0].items[0]
    assert (study_item.kind, study_item.name) == (
        "Study activity instance",
        "Systolic Blood Pressure",
    )
    assert study_item.used_as == "Activity item value"


def test_a_long_list_is_cut_and_says_how_many_it_left_out(monkeypatch):
    monkeypatch.setattr(service, "MAX_ITEMS_LISTED", 3)
    rows = [library_row(f"u{i}", f"unit {i}") for i in range(5)]
    rows += [study_row(f"s{i}", "S1", props={"uid": f"SO_{i}"}) for i in range(5)]

    usage = build(rows, {"S1": study_context("S1", "1")})

    assert len(usage.library) == 3
    assert usage.library_not_shown == 2
    assert len(usage.studies[0].items) == 3
    assert usage.studies[0].items_not_shown == 2
    assert usage.total == 10


def test_kinds_are_put_into_words():
    assert service.kind_of(["OdmItemGroupValue", "Odm", "OdmValue"]) == "ODM item group"
    assert (
        service.kind_of(
            ["SyntaxIndexingTemplateRoot", "SyntaxTemplateRoot", "CriteriaTemplateRoot"]
        )
        == "Criteria template"
    )
    assert service.kind_of(["StudySelection", "StudyDesignCell"]) == "Study design cell"


def test_what_a_selection_hangs_under_is_listed_in_the_same_order_every_time():
    """The graph returns parents in no particular order; two dosings of the same compound
    and element must not read differently because of it."""

    def dosing(parents):
        return study_row(
            "a",
            "S1",
            labels=("StudySelection", "StudyCompoundDosing"),
            parents=parents,
        )

    compound = {"labels": ["StudyCompound"], "name": None, "selected": ["Metformin"]}
    element = {"labels": ["StudyElement"], "name": "Screening", "selected": []}

    first = build([dosing([compound, element])], {"S1": study_context("S1", "1")})
    second = build([dosing([element, compound])], {"S1": study_context("S1", "1")})

    assert (
        first.studies[0].items[0].context
        == second.studies[0].items[0].context
        == ["Study compound: Metformin", "Study element: Screening"]
    )
