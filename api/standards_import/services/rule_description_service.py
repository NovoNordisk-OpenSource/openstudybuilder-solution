"""A resolution rule in words, for the people who have to decide whether to keep it.

A stored rule is a bag of discriminators and parameters: `scope`, `in_codelist_id`,
`when`, `step_patterns`... Reading one means knowing how the matcher uses each. Everything
a list view needs to say about a rule is worked out here, once, so that the page showing it
has nothing to interpret: it prints what it is given.

Pure functions over a `ResolutionRule` and a lookup of names. Nothing here reads a
database.
"""

from typing import Any

from standards_import.models.inconsistencies import (
    EntityType,
    ResolutionRule,
    ResolutionStrategy,
    RuleField,
)

Names = dict[str, dict[str, str | None]]
"""`{concept id: {"name": ..., "submission_value": ...}}`, for those that are known."""

# What a rule of each strategy carries beyond what every rule has. Whatever else a rule
# matches on is fixed: it composes the rule's uid, so changing it would be another rule.
STRATEGY_PARAMETERS: dict[ResolutionStrategy, tuple[RuleField, ...]] = {
    ResolutionStrategy.PREFER_CATALOGUE: (RuleField.CATALOGUE,),
    ResolutionStrategy.PICK_VALUE: (RuleField.VALUE,),
    ResolutionStrategy.CUSTOM_VALUE: (RuleField.VALUE,),
    ResolutionStrategy.REGEX_REPLACE: (RuleField.PATTERN, RuleField.VALUE),
    ResolutionStrategy.REWRITE: (RuleField.STEPS,),
    ResolutionStrategy.USE_SUBMISSION_VALUE: (RuleField.TITLE_CASE,),
    ResolutionStrategy.DROP_TERM_FROM_CODELIST: (RuleField.VALUE,),
}

ALWAYS_EDITABLE = (
    RuleField.WHEN,
    RuleField.PRIORITY,
    RuleField.NOTE,
    RuleField.ENABLED,
)


def humanise(value: str) -> str:
    """`SPONSOR_NAME` as a reader would write it: `Sponsor name`."""

    text = value.lower().replace("_", " ")
    return text[:1].upper() + text[1:]


def editable_fields(rule: ResolutionRule) -> list[RuleField]:
    """What can be changed on this rule: its strategy's parameters, then the rest."""

    return [*STRATEGY_PARAMETERS.get(rule.strategy, ()), *ALWAYS_EDITABLE]


def concept_ids_of(rule: ResolutionRule) -> list[str]:
    """The codes in a rule that a name can be looked up for."""

    candidates = [rule.concept_id, rule.related_concept_id, rule.in_codelist_id]
    if rule.strategy is ResolutionStrategy.DROP_TERM_FROM_CODELIST:
        candidates.append(rule.value if isinstance(rule.value, str) else None)
    return [code for code in candidates if code]


def label_of(concept_id: str, names: Names, *, codelist: bool) -> str:
    """A concept as a reader knows it, with its code kept for finding it again."""

    known = names.get(concept_id)
    if not known:
        return concept_id
    name = known.get("name")
    if codelist:
        head = known.get("submission_value") or concept_id
        text = f"{head} - {name}" if name and name != head else head
    else:
        text = name or concept_id
    return f"{text} ({concept_id})" if text != concept_id else concept_id


def describe_applies_to(rule: ResolutionRule, names: Names) -> str:
    """Which findings the rule settles."""

    parts = [
        (
            humanise(rule.inconsistency_type.value)
            if rule.inconsistency_type
            else "Any finding"
        )
    ]

    targets = []
    if rule.in_codelist_id:
        targets.append(
            f"terms of codelist {label_of(rule.in_codelist_id, names, codelist=True)}"
        )
    if rule.concept_id:
        if rule.entity_type is EntityType.CODELIST:
            targets.append(
                f"codelist {label_of(rule.concept_id, names, codelist=True)}"
            )
        elif rule.entity_type is EntityType.TERM:
            targets.append(f"term {label_of(rule.concept_id, names, codelist=False)}")
        else:
            targets.append(
                f"concept {label_of(rule.concept_id, names, codelist=False)}"
            )
    if rule.related_concept_id:
        targets.append(
            f"term {label_of(rule.related_concept_id, names, codelist=False)}"
        )
    if rule.property:
        targets.append(f"property {rule.property}")
    parts.append(", ".join(targets) if targets else "everything")

    if rule.match_tier:
        parts.append(f"{humanise(rule.match_tier.value)} match")
    if rule.effective_date:
        parts.append(f"release {rule.effective_date} only")
    return " · ".join(parts)


def describe_condition(rule: ResolutionRule) -> str | None:
    """What the value has to look like for the rule to apply, if it says."""

    return f"value matches /{rule.when}/" if rule.when else None


def describe_action(rule: ResolutionRule) -> str:
    """What the rule does, in a few words."""

    return humanise(rule.strategy.value)


def describe_action_details(rule: ResolutionRule, names: Names) -> list[str]:
    """The parameters of what the rule does, one line each."""

    strategy = rule.strategy
    if strategy in (ResolutionStrategy.CUSTOM_VALUE, ResolutionStrategy.PICK_VALUE):
        return [f'Value: "{_text(rule.value)}"']
    if strategy is ResolutionStrategy.REGEX_REPLACE:
        replacement = _text(rule.value)
        return [
            f"Pattern: /{rule.pattern}/",
            f'Replace with: "{replacement}"' if replacement else "Remove the match",
        ]
    if strategy is ResolutionStrategy.REWRITE:
        return [
            f"{number}. /{step.pattern}/ → "
            + (f'"{step.replacement}"' if step.replacement else "(removed)")
            for number, step in enumerate(rule.steps, start=1)
        ]
    if strategy is ResolutionStrategy.USE_SUBMISSION_VALUE:
        return ["Title-cased"] if rule.title_case else []
    if strategy is ResolutionStrategy.PREFER_CATALOGUE:
        return [f"Catalogue: {rule.catalogue}"]
    if strategy is ResolutionStrategy.DROP_TERM_FROM_CODELIST and isinstance(
        rule.value, str
    ):
        return [f"Term: {label_of(rule.value, names, codelist=False)}"]
    return []


def facet_label(value: Any) -> str:
    """How a filter value reads in a list of choices."""

    return humanise(value.value if hasattr(value, "value") else str(value))


def _text(value: str | list[str] | None) -> str:
    if isinstance(value, list):
        return ", ".join(value)
    return value or ""
