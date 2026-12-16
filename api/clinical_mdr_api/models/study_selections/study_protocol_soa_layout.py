"""User-defined layout of the Protocol SoA: custom rows and row order.

A custom row gathers any set of StudyActivities under one row, regardless of their
library grouping, and is placed among the top-level rows of the Protocol SoA.

The row order is the order of the rows of the Protocol SoA, independent of the
order of the study selections, which the other SoA layouts follow.

Which rows are shown is set by the show_*_in_protocol_flowchart flags of the study selections.
"""

from typing import Annotated, Literal

from pydantic import ConfigDict, Field

from clinical_mdr_api.models.utils import BaseModel, PatchInputModel, PostInputModel

# Ref type of the first cell of a custom row in the SoA table
PROTOCOL_SOA_CUSTOM_ROW_REF_TYPE = "StudyProtocolSoaCustomRow"

CustomRowLevel = Literal["soaGroup", "activityGroup", "activitySubgroup"]
CustomRowType = Literal["rollup", "custom_group"]

_TYPE_DESC = (
    "'rollup' shows the union of the activities' visits on the row itself, "
    "'custom_group' lists the activities beneath the row"
)

# Without the control characters XML 1.0 forbids, which DOCX and XLSX documents cannot hold
_NAME_PATTERN = r"^[^\x00-\x08\x0B\x0C\x0E-\x1F]*$"
_NAME_DESC = "Row label, without control characters other than tab and line breaks"


class StudyProtocolSoaCustomRowInput(PostInputModel):
    model_config = ConfigDict(title="Protocol SoA custom row input")

    name: Annotated[
        str, Field(min_length=1, pattern=_NAME_PATTERN, description=_NAME_DESC)
    ]
    level: Annotated[CustomRowLevel, Field(description="Level used for styling")]
    type: Annotated[CustomRowType, Field(description=_TYPE_DESC)]
    activity_uids: list[str] = Field(
        default_factory=list,
        description="Uids of the linked StudyActivities, in display order",
    )


class StudyProtocolSoaCustomRowEditInput(PatchInputModel):
    model_config = ConfigDict(title="Protocol SoA custom row edit input")

    name: Annotated[
        str | None,
        Field(min_length=1, pattern=_NAME_PATTERN, description=_NAME_DESC),
    ] = None
    level: Annotated[
        CustomRowLevel | None, Field(description="Level used for styling")
    ] = None
    type: Annotated[CustomRowType | None, Field(description=_TYPE_DESC)] = None
    activity_uids: Annotated[
        list[str] | None,
        Field(description="Uids of the linked StudyActivities, in display order"),
    ] = None


class StudyProtocolSoaCustomRow(BaseModel):
    model_config = ConfigDict(title="Protocol SoA custom row")

    uid: Annotated[str, Field(description="Uid of the custom row")]
    name: Annotated[str, Field(description="Row label")]
    level: Annotated[CustomRowLevel, Field(description="Level used for styling")]
    type: Annotated[CustomRowType, Field(description=_TYPE_DESC)]
    activity_uids: Annotated[
        list[str],
        Field(description="Uids of the linked StudyActivities, in display order"),
    ]


class StudyProtocolSoaRowOrder(PostInputModel):
    model_config = ConfigDict(title="Protocol SoA row order")

    uids: list[str] = Field(
        default_factory=list,
        description="Uids of the study selections and custom rows, in Protocol SoA order. "
        "Rows are reordered among their siblings, those not listed stay after the sibling "
        "they follow.",
    )


class StudyProtocolSoaMergedSoaGroups(BaseModel):
    """
    The SoA groups merged at the top of the Protocol SoA, where the activity groups of the same
    name are shown once for all of them, as hidden SoA groups always were.

    Stored on the first change of the visibility of a SoA group of the study, as the hidden SoA
    groups at that moment, so that the Protocol SoA looks the same. Until then the hidden SoA
    groups are the merged ones. From then on hiding a SoA group hides its row only, and showing
    a merged one takes it out of the merged rows for good: it is then listed with its own
    activity groups where its first activity was among them, the merged rows that follow
    beneath it. So showing or hiding a SoA group does not move rows.
    """

    model_config = ConfigDict(title="Protocol SoA merged SoA groups")

    merged: list[str] = Field(
        default_factory=list, description="Uids of the merged StudySoAGroups"
    )
    pulled: list[str] = Field(
        default_factory=list,
        description="Uids of the StudySoAGroups taken out of the merged ones, where they were",
    )
