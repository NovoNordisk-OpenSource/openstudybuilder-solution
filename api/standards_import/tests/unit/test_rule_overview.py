"""Resolution rules in words: what each means, how a list narrows them, who changed one."""

import contextlib
from datetime import datetime

import pytest

from common.exceptions import ValidationException
from standards_import.models.inconsistencies import (
    EntityType,
    InconsistencyType,
    MatchTier,
    ResolutionRule,
    ResolutionRuleUpdate,
    ResolutionStrategy,
    RewriteStep,
    RuleField,
    RuleScope,
    RuleState,
)
from standards_import.repositories import rules_repository
from standards_import.services import (
    inconsistency_service,
    rule_description_service as describe,
    rule_overview_service as overview,
)

NAMES = {
    "C66729": {"name": "Route of Administration Response", "submission_value": "ROUTE"},
    "C64596": {"name": "QPM", "submission_value": None},
}


def make_rule(**overrides):
    fields = {
        "uid": "r1",
        "scope": RuleScope.CONCEPT,
        "strategy": ResolutionStrategy.CUSTOM_VALUE,
        "author_id": "someone",
        "created_at": datetime(2026, 11, 4, 9, 56),
    }
    return ResolutionRule(**{**fields, **overrides})


def summary_of(usage=None, names=None, **overrides):
    return overview.summarise(make_rule(**overrides), usage, names or NAMES)


# --- what a rule applies to --------------------------------------------------------


def test_a_global_rule_applies_to_everything_of_its_kind():
    rule = make_rule(
        scope=RuleScope.GLOBAL, inconsistency_type=InconsistencyType.SPONSOR_NAME
    )

    assert describe.describe_applies_to(rule, NAMES) == "Sponsor name · everything"


def test_a_codelist_rule_names_the_codelist_the_way_a_reader_knows_it():
    rule = make_rule(
        inconsistency_type=InconsistencyType.SPONSOR_NAME,
        entity_type=EntityType.TERM,
        in_codelist_id="C66729",
    )

    assert describe.describe_applies_to(rule, NAMES) == (
        "Sponsor name · terms of codelist "
        "ROUTE - Route of Administration Response (C66729)"
    )


def test_a_concept_without_a_known_name_is_shown_by_its_code():
    rule = make_rule(entity_type=EntityType.TERM, concept_id="C12345")

    assert describe.describe_applies_to(rule, NAMES) == "Any finding · term C12345"


def test_a_rule_limited_to_one_release_says_so():
    rule = make_rule(
        scope=RuleScope.OCCURRENCE,
        inconsistency_type=InconsistencyType.INCONSISTENT_TERM_SETS,
        entity_type=EntityType.CODELIST,
        concept_id="C66729",
        effective_date="2017-09-29",
        match_tier=MatchTier.EXACT,
    )

    assert describe.describe_applies_to(rule, NAMES) == (
        "Inconsistent term sets · "
        "codelist ROUTE - Route of Administration Response (C66729) · "
        "Exact match · release 2017-09-29 only"
    )


def test_a_property_rule_names_the_property():
    rule = make_rule(scope=RuleScope.PROPERTY, property="synonyms")

    assert (
        describe.describe_applies_to(rule, NAMES) == "Any finding · property synonyms"
    )


def test_a_condition_on_the_value_is_stated():
    assert describe.describe_condition(make_rule(when="^Administration via")) == (
        "value matches /^Administration via/"
    )
    assert describe.describe_condition(make_rule()) is None


# --- what a rule does --------------------------------------------------------------


def test_a_rewrite_lists_its_steps_in_order():
    rule = make_rule(
        strategy=ResolutionStrategy.REWRITE,
        steps=[
            RewriteStep(pattern="^Dosage Form for", replacement="For"),
            RewriteStep(pattern=" Per Day$", replacement=""),
        ],
    )

    assert describe.describe_action_details(rule, NAMES) == [
        '1. /^Dosage Form for/ → "For"',
        "2. / Per Day$/ → (removed)",
    ]


@pytest.mark.parametrize(
    "value, expected",
    [
        ("", ["Pattern: / Study$/", "Remove the match"]),
        (None, ["Pattern: / Study$/", "Remove the match"]),
        ("X", ["Pattern: / Study$/", 'Replace with: "X"']),
    ],
)
def test_a_regex_replace_says_what_it_replaces_with(value, expected):
    rule = make_rule(
        strategy=ResolutionStrategy.REGEX_REPLACE, pattern=" Study$", value=value
    )

    assert describe.describe_action_details(rule, NAMES) == expected


def test_a_value_chosen_from_several_is_joined():
    rule = make_rule(value=["a", "b"])

    assert describe.describe_action_details(rule, NAMES) == ['Value: "a, b"']


def test_title_casing_is_mentioned_only_when_it_applies():
    uses = ResolutionStrategy.USE_SUBMISSION_VALUE

    assert describe.describe_action_details(
        make_rule(strategy=uses, title_case=True), NAMES
    ) == ["Title-cased"]
    assert describe.describe_action_details(make_rule(strategy=uses), NAMES) == []


# --- what can be edited ------------------------------------------------------------


@pytest.mark.parametrize(
    "strategy, parameters",
    [
        (ResolutionStrategy.CUSTOM_VALUE, [RuleField.VALUE]),
        (ResolutionStrategy.REGEX_REPLACE, [RuleField.PATTERN, RuleField.VALUE]),
        (ResolutionStrategy.REWRITE, [RuleField.STEPS]),
        (ResolutionStrategy.USE_SUBMISSION_VALUE, [RuleField.TITLE_CASE]),
        (ResolutionStrategy.PREFER_CATALOGUE, [RuleField.CATALOGUE]),
        (ResolutionStrategy.ACCEPT_AS_IS, []),
    ],
)
def test_each_strategy_offers_its_own_parameters_then_the_common_ones(
    strategy, parameters
):
    fields = describe.editable_fields(make_rule(strategy=strategy))

    assert fields == [
        *parameters,
        RuleField.WHEN,
        RuleField.PRIORITY,
        RuleField.NOTE,
        RuleField.ENABLED,
    ]


def test_every_field_offered_is_one_the_update_accepts():
    accepted = set(ResolutionRuleUpdate.model_fields)

    for strategy in ResolutionStrategy:
        offered = describe.editable_fields(make_rule(strategy=strategy))
        assert {field.value for field in offered} <= accepted


# --- the summary ---------------------------------------------------------------------


def test_a_summary_carries_the_rule_its_words_and_its_use():
    summary = summary_of(
        usage={"applied": 4, "last_applied": datetime(2026, 11, 18, 13, 1)},
        inconsistency_type=InconsistencyType.SPONSOR_NAME,
        value="Every Day",
        note="Named by hand.",
    )

    assert summary.author_id == "someone"
    assert summary.type_label == "Sponsor name"
    assert summary.strategy_label == "Custom value"
    assert summary.scope_label == "Concept"
    assert summary.applied_count == 4
    assert summary.last_applied_at == datetime(2026, 11, 18, 13, 1)


def test_a_rule_that_never_settled_anything_has_no_use():
    summary = summary_of()

    assert summary.applied_count == 0
    assert summary.last_applied_at is None


# --- narrowing a list ----------------------------------------------------------------


def matching(summaries, **filters):
    arguments = dict(
        inconsistency_type=None, strategy=None, scope=None, state=None, search=None
    )
    return [s.uid for s in summaries if overview.matches(s, **{**arguments, **filters})]


@pytest.fixture
def summaries():
    return [
        summary_of(
            usage={"applied": 3, "last_applied": datetime(2026, 11, 18)},
            uid="used",
            inconsistency_type=InconsistencyType.SPONSOR_NAME,
            note="Units are called by their submission value.",
        ),
        summary_of(
            uid="idle",
            scope=RuleScope.GLOBAL,
            strategy=ResolutionStrategy.STRIP_QUOTES,
            inconsistency_type=InconsistencyType.UNWANTED_QUOTES,
            author_id="jdoe",
        ),
        summary_of(uid="off", enabled=False, in_codelist_id="C66729"),
    ]


def test_no_filter_keeps_every_rule(summaries):
    assert matching(summaries) == ["used", "idle", "off"]


@pytest.mark.parametrize(
    "filters, expected",
    [
        ({"inconsistency_type": InconsistencyType.SPONSOR_NAME}, ["used"]),
        ({"strategy": ResolutionStrategy.STRIP_QUOTES}, ["idle"]),
        ({"scope": RuleScope.GLOBAL}, ["idle"]),
        ({"state": RuleState.ENABLED}, ["used", "idle"]),
        ({"state": RuleState.DISABLED}, ["off"]),
        ({"state": RuleState.NEVER_APPLIED}, ["idle", "off"]),
    ],
)
def test_a_list_narrows_by_each_filter(summaries, filters, expected):
    assert matching(summaries, **filters) == expected


@pytest.mark.parametrize(
    "search, expected",
    [
        ("SUBMISSION", ["used"]),
        ("jdoe", ["idle"]),
        ("route of administration", ["off"]),
        ("strip quotes", ["idle"]),
        ("  ", ["used", "idle", "off"]),
        ("nothing like this", []),
    ],
)
def test_a_search_looks_through_what_a_reader_sees(summaries, search, expected):
    assert matching(summaries, search=search) == expected


def test_filters_combine(summaries):
    assert matching(summaries, state=RuleState.ENABLED, scope=RuleScope.GLOBAL) == [
        "idle"
    ]
    assert matching(summaries, state=RuleState.DISABLED, scope=RuleScope.GLOBAL) == []


def test_facets_count_what_there_is_to_filter_on_most_used_first(summaries):
    facets = overview.facets(s.strategy for s in summaries)

    assert [(f.value, f.label, f.count) for f in facets] == [
        ("CUSTOM_VALUE", "Custom value", 2),
        ("STRIP_QUOTES", "Strip quotes", 1),
    ]


def test_a_rule_of_no_particular_kind_is_not_a_facet(summaries):
    facets = overview.facets(s.inconsistency_type for s in summaries)

    assert sorted(f.value for f in facets) == ["SPONSOR_NAME", "UNWANTED_QUOTES"]


# --- who changed a rule ----------------------------------------------------------------


def test_an_edit_records_who_made_it_and_keeps_the_author(monkeypatch):
    stored = {
        "uid": "r1",
        "scope": "CONCEPT",
        "strategy": "CUSTOM_VALUE",
        "concept_id": "C64596",
        "value": "Every Day",
        "author_id": "creator",
        "created_at": datetime(2026, 11, 4),
        "enabled": True,
        "priority": 100,
        "steps": [],
    }
    saved = {}

    class Editor:
        def id(self):
            return "editor"

    def upsert(_session, rule):
        saved.update(rule)
        return {**rule, "updated_at": datetime(2026, 11, 19)}

    monkeypatch.setattr(inconsistency_service, "user", Editor)
    monkeypatch.setattr(
        inconsistency_service, "staging_session", lambda: contextlib.nullcontext(None)
    )
    monkeypatch.setattr(rules_repository, "find_rule", lambda *_: dict(stored))
    monkeypatch.setattr(rules_repository, "upsert_rule", upsert)

    updated = inconsistency_service.update_rule(
        "r1", ResolutionRuleUpdate(value="Every Evening", note="Changed my mind.")
    )

    assert saved["updated_by"] == "editor"
    assert saved["value"] == "Every Evening"
    assert updated.author_id == "creator"
    assert updated.updated_by == "editor"
    assert updated.updated_at == datetime(2026, 11, 19)


@pytest.mark.parametrize("note", [None, "", "   "], ids=["none", "empty", "blank"])
def test_an_edit_cannot_erase_the_note(monkeypatch, note):
    monkeypatch.setattr(
        inconsistency_service, "staging_session", lambda: contextlib.nullcontext(None)
    )
    monkeypatch.setattr(
        rules_repository,
        "find_rule",
        lambda *_: {"uid": "r1", "scope": "GLOBAL", "strategy": "ACCEPT_AS_IS"},
    )

    with pytest.raises(ValidationException, match="needs a note"):
        inconsistency_service.update_rule("r1", ResolutionRuleUpdate(note=note))


def test_the_overview_lists_rules_by_priority_keeping_the_matching_order_within_one(
    monkeypatch,
):
    rules = [
        make_rule(uid="narrow-late", priority=100),
        make_rule(uid="urgent", priority=10),
        make_rule(uid="narrow-second", priority=100),
        make_rule(uid="middling", priority=20),
    ]
    monkeypatch.setattr(
        overview, "staging_session", lambda: contextlib.nullcontext(None)
    )
    monkeypatch.setattr(rules_repository, "ensure_seed_data", lambda *_: None)
    monkeypatch.setattr(rules_repository, "get_rules", lambda *_: rules)
    monkeypatch.setattr(rules_repository, "get_rule_usage", lambda *_: {})
    monkeypatch.setattr(rules_repository, "get_concept_names", lambda *_: {})
    monkeypatch.setattr(inconsistency_service, "rule_to_model", lambda rule: rule)

    result = overview.get_overview()

    assert [item.uid for item in result.items] == [
        "urgent",
        "middling",
        "narrow-late",
        "narrow-second",
    ]
