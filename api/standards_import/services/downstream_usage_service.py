"""What refers to a term, put into the terms a reviewer decides in.

`mdr_repository` says *whether* something refers to a term and returns the graph as it is:
node labels, relationship types, a count. That is what the gates need and it is useless to
the person who has to decide what to do about a CDISC change landing on a term — they need
to know which studies, in what state, what the thing is called, and who last touched it.

So this groups the references the way that decision is made:

* **By where they are** — each study on its own, and the library. A library object that a
  study selects (an activity instance, through its `StudyActivityInstance`) is in both,
  because the library owner and the study team are different people with different
  decisions to make.
* **By how much it matters**, most severe first: a study still being worked on that this
  release reaches, one still being worked on but pinned to a sponsor CT package so it is
  not reached yet, one that is locked or released and cannot be edited at all, and then
  the library.

Whether a release reaches a study depends on its sponsor CT package. A study with none
reads the current terminology; one pinned to a sponsor package is not reached, because
that package is older than the release by definition. Which sponsor term and codelist
versions the package holds is not looked at.
"""

import html
import logging
import re
from collections import defaultdict
from datetime import date, datetime
from typing import Any

from common.config import settings
from standards_import.models.codelists import (
    CTPackageImpact,
    DownstreamUsage,
    StudyUsage,
    StudyVersionRef,
    UsageCTPackage,
    UsageItem,
    UsageSeverity,
)
from standards_import.repositories import mdr_repository

log = logging.getLogger(__name__)

# What is listed per study, and for the library. A term in a codelist as widely used as
# a unit or a data type can be referred to by hundreds of activity instances; the page
# says how many more there are rather than rendering all of them.
MAX_ITEMS_LISTED = 100

MAX_NAME_LENGTH = 140
MAX_CONTEXT_ENTRIES = 3

# Labels that say what a node is only in the most general sense. A consumer carries
# several, and the one a person would use is the most specific that is left.
GENERIC_LABELS = frozenset(
    {
        "ConceptValue",
        "Odm",
        "OdmValue",
        "SimpleConceptValue",
        "StudyField",
        "StudySelection",
        "SyntaxInstanceValue",
        "SyntaxTemplateRoot",
        "SyntaxTemplateValue",
        "TemplateParameterTermRoot",
        "TemplateParameterTermValue",
    }
)

ACRONYMS = {
    "adam": "ADaM",
    "ct": "CT",
    "odm": "ODM",
    "sdtm": "SDTM",
    "soa": "SoA",
    "crf": "CRF",
    "id": "ID",
}

# Relationships whose name says nothing to somebody who has never seen the graph.
USED_AS = {
    "HAS_CT_TERM": "Activity item value",
    "USES_VALUE": "Parameter in text",
}

# The properties a node might be called by, most telling first.
NAME_PROPERTIES = (
    "name",
    "short_name",
    "short_visit_label",
    "title",
    "label",
    "oid",
    "element_code",
)

LOCKED_OR_RELEASED = ("LOCKED", "RELEASED")


def get_downstream_usage(term_uid: str, codelist_ids: list[str]) -> DownstreamUsage:
    """Everything that refers to the term today, grouped and ordered for a decision.

    `codelist_ids` are the codelists holding the term, which is how it is known which
    catalogue's sponsor CT package decides whether a study is reached.
    """

    rows = mdr_repository.get_usage_details(term_uid)
    if not rows:
        return DownstreamUsage()

    library_rows = [row for row in rows if not row["attachments"]]
    owners = {owner_id: row for row in library_rows for owner_id in owner_ids_of(row)}
    referencing = mdr_repository.get_selections_referencing(sorted(owners))

    study_uids = sorted(
        {
            attachment["study_uid"]
            for row in [*rows, *referencing]
            for attachment in row["attachments"]
        }
    )
    studies = mdr_repository.get_study_contexts(study_uids)
    catalogues = mdr_repository.get_catalogues_of_codelists(codelist_ids)

    return build_downstream_usage(
        rows,
        referencing,
        owners,
        studies,
        catalogues,
        user_names_for(rows, referencing),
    )


def owner_ids_of(row: dict[str, Any]) -> list[str]:
    """The library nodes a study could select that carry this reference.

    An activity item is owned by an activity instance version, and it is that version the
    study picks. A template root has no study picking *it*, but its open versions do.
    """

    return [owner["owner_id"] for owner in row["item_owners"]] + [
        version["owner_id"] for version in row["template_versions"]
    ]


def user_names_for(*row_groups: list[dict[str, Any]]) -> dict[str, str]:
    author_ids = {
        entry["author"]
        for rows in row_groups
        for row in rows
        for entry in (
            *row.get("actions", ()),
            *row.get("versions", ()),
            *row.get("template_versions", ()),
            *row.get("item_owners", ()),
        )
        if entry.get("author")
    }
    return mdr_repository.get_user_names(sorted(author_ids))


def build_downstream_usage(
    rows: list[dict[str, Any]],
    referencing: list[dict[str, Any]],
    owners: dict[str, dict[str, Any]],
    studies: dict[str, dict[str, Any]],
    catalogues: set[str],
    user_names: dict[str, str],
) -> DownstreamUsage:
    """Pure: the same rows always give the same report, whatever MDR holds."""

    library = merge(
        library_item(row, user_names) for row in rows if not row["attachments"]
    )

    by_study: dict[str, dict[str, UsageItem]] = defaultdict(dict)
    for row in rows:
        for study_uid, item in study_items(row, user_names):
            add(by_study[study_uid], (study_uid, row["consumer_id"]), item)
    for row in referencing:
        # What the study selects carries the term the way the library object does, so
        # the role and codelists are the library owner's, not the selection's.
        owner = owners.get(row["owner_id"])
        for study_uid, item in study_items(row, user_names):
            if owner is not None:
                item.used_as = used_as_of(owner["relationship"])
                item.codelist_ids = sorted(set(owner["codelist_ids"]))
            add(by_study[study_uid], (study_uid, row["consumer_id"]), item)

    study_usages = [
        study_usage(study_uid, items, studies.get(study_uid), catalogues)
        for study_uid, items in by_study.items()
    ]
    study_usages.sort(
        key=lambda usage: (SEVERITY_ORDER[usage.severity], usage.study_id or "")
    )

    library.sort(key=lambda item: (item.kind, (item.name or "").lower()))
    library_count = sum(item.references for item in library)
    return DownstreamUsage(
        total=library_count + sum(usage.reference_count for usage in study_usages),
        studies=study_usages,
        library=library[:MAX_ITEMS_LISTED],
        library_count=library_count,
        library_not_shown=max(len(library) - MAX_ITEMS_LISTED, 0),
    )


SEVERITY_ORDER = {
    severity: rank
    for rank, severity in enumerate(
        (
            UsageSeverity.LIVE_STUDY,
            UsageSeverity.LIVE_STUDY_OLDER_CT_PACKAGE,
            UsageSeverity.FROZEN_STUDY,
        )
    )
}


def add(items: dict[Any, UsageItem], key: Any, item: UsageItem) -> None:
    """Keeps one item per thing: a second reference from it counts, it is not listed again."""

    existing = items.get(key)
    if existing is None:
        items[key] = item
        return
    existing.references += item.references
    if item.used_as and item.used_as != existing.used_as:
        existing.used_as = (
            f"{existing.used_as}, {item.used_as}" if existing.used_as else item.used_as
        )
    existing.codelist_ids = sorted(set(existing.codelist_ids) | set(item.codelist_ids))


def merge(items) -> list[UsageItem]:
    merged: dict[Any, UsageItem] = {}
    for item in items:
        add(merged, (item.kind, item.uid, item.name), item)
    return list(merged.values())


# --- one consumer, described ------------------------------------------------------


def library_item(row: dict[str, Any], user_names: dict[str, str]) -> UsageItem:
    """A library object, named by the version that is live now.

    Three shapes of owner, as in `mdr_repository._LIVE_CONSUMER`: the consumer is the
    versioned value, it is a root that owns its versions, or it is an item inside a
    versioned instance — in which case the instance is what a person would recognise.
    """

    owner = (row["item_owners"] or row["versions"] or row["template_versions"] or [{}])[
        0
    ]
    labels = owner.get("labels") or row["consumer_labels"]
    return UsageItem(
        kind=kind_of(labels),
        uid=owner.get("uid") or row["props"].get("uid"),
        name=clean(owner.get("name") or name_from(row["props"])),
        used_as=used_as_of(row["relationship"]),
        codelist_ids=sorted(set(row["codelist_ids"])),
        status=owner.get("status"),
        version=owner.get("version"),
        last_changed_by=user_names.get(owner.get("author"), owner.get("author")),
        last_changed_at=parse_time(owner.get("at")),
    )


def study_items(
    row: dict[str, Any], user_names: dict[str, str]
) -> list[tuple[str, UsageItem]]:
    """The study selection or field, once for each study it is part of."""

    by_study: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for attachment in row["attachments"]:
        by_study[attachment["study_uid"]].append(attachment)

    last = latest_action(row["actions"])
    selected = next((clean(name) for name in row["selected"] if clean(name)), None)
    props = row["props"]
    name = selected or name_from(props) or humanize_field(props.get("field_name"))

    return [
        (
            study_uid,
            UsageItem(
                kind=kind_of(row["consumer_labels"]),
                uid=props.get("uid"),
                name=clean(name),
                used_as=used_as_of(row["relationship"]),
                context=context_of(row["parents"]),
                codelist_ids=sorted(set(row.get("codelist_ids") or [])),
                study_versions=version_labels(attachments),
                last_changed_by=(
                    user_names.get(last["author"], last["author"]) if last else None
                ),
                last_changed_at=parse_time(last["at"]) if last else None,
            ),
        )
        for study_uid, attachments in sorted(by_study.items())
    ]


def study_usage(
    study_uid: str,
    items: dict[Any, UsageItem],
    context: dict[str, Any] | None,
    catalogues: set[str],
) -> StudyUsage:
    context = context or {}
    package = relevant_package(context.get("packages") or [], catalogues)
    impact = (
        CTPackageImpact.SPONSOR_PACKAGE
        if package
        else CTPackageImpact.NO_SPONSOR_PACKAGE
    )

    listed = sorted(
        items.values(),
        key=lambda item: (
            not is_live(item),
            item.kind,
            item.name or "",
        ),
    )
    live = any(is_live(item) for item in listed)
    if not live:
        severity = UsageSeverity.FROZEN_STUDY
    elif impact == CTPackageImpact.SPONSOR_PACKAGE:
        severity = UsageSeverity.LIVE_STUDY_OLDER_CT_PACKAGE
    else:
        severity = UsageSeverity.LIVE_STUDY

    return StudyUsage(
        study_uid=study_uid,
        study_id=study_id_of(context),
        acronym=context.get("acronym"),
        status=study_status_of(context.get("open_versions") or []),
        live=live,
        severity=severity,
        ct_impact=impact,
        ct_package=package,
        reference_count=sum(item.references for item in listed),
        items=listed[:MAX_ITEMS_LISTED],
        items_not_shown=max(len(listed) - MAX_ITEMS_LISTED, 0),
    )


# --- study state ------------------------------------------------------------------


def version_labels(attachments: list[dict[str, Any]]) -> list[StudyVersionRef]:
    """Which versions of the study hold a selection.

    A draft relationship that has since been closed is the study moving on to a lock or a
    release, which has its own relationship to the same value, so it says nothing.
    """

    versions = {
        (attachment["status"], attachment.get("version"))
        for attachment in attachments
        if (attachment["status"] == "DRAFT" and attachment["open"])
        or attachment["status"] in LOCKED_OR_RELEASED
    }
    return [
        StudyVersionRef(status=status, version=version)
        for status, version in sorted(versions, key=lambda v: (v[0], v[1] or ""))
    ]


def is_live(item: UsageItem) -> bool:
    return any(version.status == "DRAFT" for version in item.study_versions)


def study_status_of(open_versions: list[dict[str, Any]]) -> str | None:
    """The study's own status: whichever of draft and lock was opened last."""

    current = [v for v in open_versions if v["status"] in ("DRAFT", "LOCKED")]
    if not current:
        return None
    return max(current, key=lambda v: v["start"] or "")["status"]


def study_id_of(context: dict[str, Any]) -> str | None:
    prefix, number = context.get("prefix"), context.get("number")
    if prefix and number:
        return f"{prefix}-{number}"
    return prefix or number


def relevant_package(
    packages: list[dict[str, Any]], catalogues: set[str]
) -> UsageCTPackage | None:
    """The sponsor CT package that shields a study from this release, if it has one.

    A sponsor package is dated by when it was made, so it is always older than the
    release being imported and the study pinned to it is not reached by it. Only a
    package of a catalogue holding the term's codelists says anything about the term;
    where there are several, the newest is shown. With no catalogue known, any sponsor
    package is better than claiming there is none. A CDISC package pins nothing here.
    """

    candidates = [
        (package, catalogue)
        for package in packages
        if is_sponsor(package)
        for catalogue in (package.get("catalogues") or [None])
        if not catalogues or catalogue in catalogues
    ]
    if not candidates:
        return None

    package, catalogue = max(
        candidates, key=lambda pair: package_date(pair[0]) or date.min
    )
    return UsageCTPackage(
        uid=package["uid"],
        name=package["name"],
        cdisc_package=package.get("extends"),
        catalogue=catalogue,
    )


def is_sponsor(package: dict[str, Any]) -> bool:
    return str(package["name"]).startswith(f"{settings.sponsor_library_name} ")


def package_date(package: dict[str, Any]) -> date | None:
    """CT packages hold their effective date as text, sometimes with a time attached."""

    value = package.get("effective_date")
    try:
        return date.fromisoformat(str(value)[:10]) if value else None
    except ValueError:
        log.warning(
            "CT package %s has an unreadable date %r", package.get("uid"), value
        )
        return None


# --- words ------------------------------------------------------------------------


def kind_of(labels: list[str]) -> str:
    candidates = [label for label in labels if label not in GENERIC_LABELS]
    specific = [label for label in candidates if not label.startswith("Syntax")]
    chosen = (specific or candidates or labels or ["Item"])[0]
    return humanize(re.sub(r"(Value|Root)$", "", chosen) or chosen)


def humanize(text: str) -> str:
    words = re.findall(r"[A-Z]+(?![a-z])|[A-Z]?[a-z0-9]+", text.replace("_", " "))
    spoken = [ACRONYMS.get(word.lower(), word.lower()) for word in words]
    sentence = " ".join(spoken)
    return sentence[:1].upper() + sentence[1:]


def humanize_field(field_name: str | None) -> str | None:
    return humanize(field_name) if field_name else None


def used_as_of(relationship: str) -> str:
    if relationship in USED_AS:
        return USED_AS[relationship]
    return humanize(
        re.sub(r"^(HAS_SELECTED_|HAS_|REFERENCES_)", "", relationship).lower()
    )


def name_from(props: dict[str, Any]) -> str | None:
    return next((props[key] for key in NAME_PROPERTIES if props.get(key)), None)


def clean(text: Any) -> str | None:
    """Plain text from what may be rich text: tags dropped, whitespace collapsed."""

    if not text:
        return None
    plain = re.sub(
        r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", str(text)))
    ).strip()
    if len(plain) > MAX_NAME_LENGTH:
        plain = plain[: MAX_NAME_LENGTH - 1].rstrip() + "…"
    return plain or None


def context_of(parents: list[dict[str, Any]]) -> list[str]:
    """What a selection hangs under, as `Kind: name` - a dosing is its compound's."""

    entries = []
    for parent in parents:
        label = next(
            (clean(name) for name in parent["selected"] if clean(name)),
            clean(parent.get("name")),
        )
        if label:
            entries.append(f"{kind_of(parent['labels'])}: {label}")
    return sorted(set(entries))[:MAX_CONTEXT_ENTRIES]


def latest_action(actions: list[dict[str, Any]]) -> dict[str, Any] | None:
    return max(actions, key=lambda action: action["at"] or "") if actions else None


def parse_time(value: str | None) -> datetime | None:
    try:
        return datetime.fromisoformat(value) if value else None
    except ValueError:
        return None
