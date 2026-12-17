"""The resolution rules as a list a person can work through.

`rule_description_service` says what one rule means; this puts every rule through it with
what the database knows besides - how often each was used, what the concepts it names are
called - and narrows the result to what was asked for. The page showing it filters by
asking again, so how a rule is found is decided here and nowhere else.
"""

from collections import Counter
from collections.abc import Iterable
from typing import Any

from standards_import.models.inconsistencies import (
    InconsistencyType,
    ResolutionRule,
    ResolutionRuleOverview,
    ResolutionRuleSummary,
    ResolutionStrategy,
    RuleFacet,
    RuleScope,
    RuleState,
)
from standards_import.repositories import rules_repository
from standards_import.repositories.staging_db import staging_session, to_native
from standards_import.services import (
    inconsistency_service,
    rule_description_service as describe,
)
from standards_import.services.rule_description_service import Names


def get_overview(
    inconsistency_type: InconsistencyType | None = None,
    strategy: ResolutionStrategy | None = None,
    scope: RuleScope | None = None,
    state: RuleState | None = None,
    search: str | None = None,
) -> ResolutionRuleOverview:
    """Every rule that matches, lowest priority number first.

    The sort is stable, so rules of one priority stay in the order analysis tries them in:
    narrowest first. That is not the order of the list as a whole, which analysis does not
    read by priority alone - a narrow rule is tried before a broad one whatever their
    numbers.
    """

    with staging_session() as session:
        rules_repository.ensure_seed_data(session)
        rules = [
            inconsistency_service.rule_to_model(record)
            for record in rules_repository.get_rules(session)
        ]
        usage = rules_repository.get_rule_usage(session)
        names = rules_repository.get_concept_names(
            session,
            sorted({code for rule in rules for code in describe.concept_ids_of(rule)}),
        )

    summaries = sorted(
        (summarise(rule, usage.get(rule.uid), names) for rule in rules),
        key=lambda summary: summary.priority,
    )
    matching = [
        summary
        for summary in summaries
        if matches(summary, inconsistency_type, strategy, scope, state, search)
    ]
    return ResolutionRuleOverview(
        items=matching,
        total=len(matching),
        all_total=len(summaries),
        types=facets(summary.inconsistency_type for summary in summaries),
        strategies=facets(summary.strategy for summary in summaries),
        scopes=facets(summary.scope for summary in summaries),
    )


def summarise(
    rule: ResolutionRule, usage: dict[str, Any] | None, names: Names
) -> ResolutionRuleSummary:
    """A rule with what it means in words and how it has been used."""

    return ResolutionRuleSummary(
        **rule.model_dump(),
        type_label=(
            describe.humanise(rule.inconsistency_type.value)
            if rule.inconsistency_type
            else None
        ),
        strategy_label=describe.humanise(rule.strategy.value),
        scope_label=describe.humanise(rule.scope.value),
        applies_to=describe.describe_applies_to(rule, names),
        condition=describe.describe_condition(rule),
        action=describe.describe_action(rule),
        action_details=describe.describe_action_details(rule, names),
        applied_count=usage["applied"] if usage else 0,
        last_applied_at=to_native(usage["last_applied"]) if usage else None,
        editable_fields=describe.editable_fields(rule),
    )


def matches(
    summary: ResolutionRuleSummary,
    inconsistency_type: InconsistencyType | None,
    strategy: ResolutionStrategy | None,
    scope: RuleScope | None,
    state: RuleState | None,
    search: str | None,
) -> bool:
    """Whether a rule passes every filter that was given."""

    if inconsistency_type and summary.inconsistency_type != inconsistency_type:
        return False
    if strategy and summary.strategy != strategy:
        return False
    if scope and summary.scope != scope:
        return False
    if state is RuleState.ENABLED and not summary.enabled:
        return False
    if state is RuleState.DISABLED and summary.enabled:
        return False
    if state is RuleState.NEVER_APPLIED and summary.applied_count:
        return False
    needle = (search or "").strip().casefold()
    if needle:
        text = " ".join(
            filter(
                None,
                [
                    summary.uid,
                    summary.note,
                    summary.applies_to,
                    summary.condition,
                    summary.action,
                    *summary.action_details,
                    summary.author_id,
                    summary.updated_by,
                ],
            )
        )
        return needle in text.casefold()
    return True


def facets(values: Iterable[Any]) -> list[RuleFacet]:
    """What a filter can be set to, with how many rules each holds; the most used first."""

    counts = Counter(value for value in values if value is not None)
    return [
        RuleFacet(
            value=value.value if hasattr(value, "value") else str(value),
            label=describe.facet_label(value),
            count=count,
        )
        for value, count in sorted(
            counts.items(), key=lambda item: (-item[1], describe.facet_label(item[0]))
        )
    ]
