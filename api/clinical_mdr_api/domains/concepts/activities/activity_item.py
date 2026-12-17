import re
from dataclasses import dataclass
from typing import Self

from pydantic import BaseModel

from clinical_mdr_api.models.concepts.activities.activity_item import (
    CompactUnitDefinition,
)


class LibraryItem(BaseModel):
    uid: str
    name: str | None = None


class CTCodelistItem(LibraryItem): ...


class CTTermItem(LibraryItem):
    codelist_uid: str | None = None
    submission_value: str | None = None
    from_sdtmig_version: str | None = None
    to_sdtmig_version: str | None = None


def sdtmig_version_sort_key(version: str | None) -> tuple[int, ...]:
    """Orders SDTMIG versions numerically ("3.10" > "3.4"); None sorts first."""
    if version is None:
        return ()
    return tuple(int(part) for part in re.findall(r"\d+", version))


def has_overlapping_sdtmig_ranges(ct_terms: list[CTTermItem]) -> bool:
    """True if more than one term would apply to the same SDTMIG version."""
    from_versions = [term.from_sdtmig_version for term in ct_terms]
    return len(set(from_versions)) < len(from_versions)


def derive_sdtmig_version_ranges(ct_terms: list[CTTermItem]) -> list[CTTermItem]:
    """
    Sets `to_sdtmig_version` of every term to the closest later `from_sdtmig_version`
    found among the terms of the same ActivityItem, or None if there is none.
    A term without `from_sdtmig_version` applies to every version before that.
    """
    from_versions = {
        term.from_sdtmig_version for term in ct_terms if term.from_sdtmig_version
    }
    derived_terms = []
    for term in ct_terms:
        own_key = sdtmig_version_sort_key(term.from_sdtmig_version)
        later_versions = [
            version
            for version in from_versions
            if sdtmig_version_sort_key(version) > own_key
        ]
        to_version = (
            min(later_versions, key=sdtmig_version_sort_key) if later_versions else None
        )
        derived_terms.append(term.model_copy(update={"to_sdtmig_version": to_version}))
    return derived_terms


@dataclass(frozen=True)
class ActivityItemVO:
    """
    The ActivityItemVO acts as the value object for a single ActivityItem value object
    """

    is_adam_param_specific: bool
    is_activity_instance_id_specific: bool | None
    activity_item_class_uid: str
    activity_item_class_name: str | None
    ct_codelist: CTCodelistItem | None
    ct_terms: list[CTTermItem]
    unit_definitions: list[CompactUnitDefinition]
    text_value: str | None = None

    @classmethod
    def from_repository_values(
        cls,
        is_adam_param_specific: bool,
        activity_item_class_uid: str,
        activity_item_class_name: str | None,
        ct_codelist: CTCodelistItem | None,
        ct_terms: list[CTTermItem],
        unit_definitions: list[CompactUnitDefinition],
        text_value: str | None = None,
        is_activity_instance_id_specific: bool | None = None,
    ) -> Self:
        return cls(
            is_adam_param_specific=is_adam_param_specific,
            is_activity_instance_id_specific=is_activity_instance_id_specific,
            activity_item_class_uid=activity_item_class_uid,
            activity_item_class_name=activity_item_class_name,
            ct_codelist=ct_codelist,
            ct_terms=derive_sdtmig_version_ranges(ct_terms),
            unit_definitions=unit_definitions,
            text_value=text_value,
        )
