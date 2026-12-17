"""Pydantic models for study subgroup factors and study subgroup levels."""

from datetime import datetime
from typing import Annotated, Self

from pydantic import BaseModel, Field

from clinical_mdr_api.domain_repositories.study_selections.study_subgroup_factor_repository import (
    SelectionHistorySubgroupFactor,
)
from clinical_mdr_api.domain_repositories.study_selections.study_subgroup_level_repository import (
    SelectionHistorySubgroupLevel,
)
from clinical_mdr_api.domains.study_selections.study_selection_subgroup_factor import (
    StudySelectionSubgroupFactorVO,
    StudySubgroupLevelReferenceVO,
)
from clinical_mdr_api.domains.study_selections.study_selection_subgroup_level import (
    StudySelectionSubgroupLevelVO,
)
from clinical_mdr_api.domains.user_info import UserInfoService
from clinical_mdr_api.models.study_selections.study_selection import (
    AUTHOR_FIELD_DESC,
    CHANGE_TYPE_FIELD,
    END_DATE_FIELD,
    START_DATE_DESC,
    STATUS_FIELD,
    StudySelection,
)
from clinical_mdr_api.models.utils import (
    PatchInputModel,
    PostInputModel,
    get_latest_on_datetime_str,
)
from common.config import settings

# Study subgroup factors


class StudySubgroupLevelReference(BaseModel):
    """Read-only reference to a study subgroup level linked to a subgroup factor."""

    subgroup_level_uid: Annotated[
        str, Field(description="UID of the study Subgroup Level")
    ]

    name: Annotated[
        str | None,
        Field(
            description="name of the study Subgroup Level",
            json_schema_extra={"nullable": True},
        ),
    ] = None

    short_name: Annotated[
        str | None,
        Field(
            description="short name of the study Subgroup Level",
            json_schema_extra={"nullable": True},
        ),
    ] = None

    @classmethod
    def from_vo(cls, vo: StudySubgroupLevelReferenceVO) -> Self:
        return cls(
            subgroup_level_uid=vo.subgroup_level_uid,
            name=vo.name,
            short_name=vo.short_name,
        )


class StudySelectionSubgroupFactorBase(StudySelection):
    subgroup_factor_uid: Annotated[
        str | None,
        Field(
            description="uid for the study Subgroup Factor",
            json_schema_extra={"nullable": True},
        ),
    ]

    name: Annotated[str, Field(description="name for the study Subgroup Factor")]

    short_name: Annotated[
        str, Field(description="short name for the study Subgroup Factor")
    ]

    code: Annotated[
        str | None,
        Field(
            description="code for the study Subgroup Factor",
            json_schema_extra={"nullable": True},
        ),
    ] = None

    description: Annotated[
        str | None,
        Field(
            description="description for the study Subgroup Factor",
            json_schema_extra={"nullable": True},
        ),
    ] = None

    activity_instance_uid: Annotated[
        str | None,
        Field(
            description="UID of the (Final) activity instance measuring the study Subgroup Factor.",
            json_schema_extra={"nullable": True},
        ),
    ] = None

    start_date: Annotated[
        datetime | None,
        Field(description=START_DATE_DESC, json_schema_extra={"nullable": True}),
    ]

    author_username: Annotated[
        str | None,
        Field(
            description=AUTHOR_FIELD_DESC,
            json_schema_extra={"nullable": True},
        ),
    ] = None

    end_date: Annotated[datetime | None, END_DATE_FIELD] = None

    status: Annotated[str | None, STATUS_FIELD] = None

    change_type: Annotated[str | None, CHANGE_TYPE_FIELD] = None

    accepted_version: Annotated[
        bool | None,
        Field(
            description="Denotes if user accepted obsolete subgroup factor versions",
            json_schema_extra={"nullable": True},
        ),
    ] = None


class StudySelectionSubgroupFactor(StudySelectionSubgroupFactorBase):
    activity_instance_name: Annotated[
        str | None,
        Field(
            description="Read-only. Name of the activity instance version this factor is pinned to.",
            json_schema_extra={"nullable": True},
        ),
    ] = None
    is_activity_instance_updated: Annotated[
        bool,
        Field(
            description="Read-only. True when a newer Final version of the linked "
            "activity instance exists than the one this factor is pinned to."
        ),
    ] = False
    subgroup_levels: list[StudySubgroupLevelReference] = Field(
        default_factory=list,
        description="Read-only. The study Subgroup Levels linked to this factor, "
        "ordered by level order. Levels are assigned to a factor from the "
        "level create/edit input (subgroup_factor_uid) only.",
    )

    @classmethod
    def from_study_selection_subgroup_factor_vo_and_order(
        cls,
        study_uid: str,
        selection: StudySelectionSubgroupFactorVO,
        order: int,
        study_value_version: str | None = None,
    ) -> Self:
        return cls(
            study_uid=study_uid,
            study_version=study_value_version or get_latest_on_datetime_str(),
            subgroup_factor_uid=selection.study_selection_uid,
            name=selection.name,
            short_name=selection.short_name,
            code=selection.code,
            description=selection.description,
            activity_instance_uid=selection.activity_instance_uid,
            activity_instance_name=selection.activity_instance_name,
            is_activity_instance_updated=selection.activity_instance_updated,
            subgroup_levels=[
                StudySubgroupLevelReference.from_vo(level)
                for level in selection.subgroup_levels
            ],
            order=order,
            start_date=selection.start_date,
            author_username=selection.author_username,
            end_date=selection.end_date,
            status=selection.status,
            change_type=selection.change_type,
            accepted_version=selection.accepted_version,
        )


class StudySelectionSubgroupFactorHistory(StudySelectionSubgroupFactorBase):
    activity_instance_name: Annotated[
        str | None,
        Field(
            description="Read-only. Name of the activity instance version this factor was pinned to.",
            json_schema_extra={"nullable": True},
        ),
    ] = None

    @classmethod
    def from_study_selection_history(
        cls,
        study_selection_history: SelectionHistorySubgroupFactor,
        study_uid: str,
    ) -> Self:
        return cls(
            study_uid=study_uid,
            order=study_selection_history.order,
            subgroup_factor_uid=study_selection_history.study_selection_uid,
            name=study_selection_history.subgroup_factor_name or "",
            short_name=study_selection_history.subgroup_factor_short_name or "",
            code=study_selection_history.subgroup_factor_code,
            description=study_selection_history.subgroup_factor_description,
            activity_instance_uid=study_selection_history.activity_instance_uid,
            activity_instance_name=study_selection_history.activity_instance_name,
            start_date=study_selection_history.start_date,
            author_username=UserInfoService.get_author_username_from_id(
                study_selection_history.author_id
            ),
            end_date=study_selection_history.end_date,
            status=study_selection_history.status,
            change_type=study_selection_history.change_type,
            accepted_version=study_selection_history.accepted_version,
        )


class StudySelectionSubgroupFactorVersion(StudySelectionSubgroupFactorHistory):
    changes: Annotated[list[str], Field()]


class StudySelectionSubgroupFactorCreateInput(PostInputModel):
    name: Annotated[str, Field(description="name for the study Subgroup Factor")]

    short_name: Annotated[
        str, Field(description="short name for the study Subgroup Factor")
    ]

    code: Annotated[
        str | None, Field(description="code for the study Subgroup Factor")
    ] = None

    description: Annotated[
        str | None, Field(description="description for the study Subgroup Factor")
    ] = None

    activity_instance_uid: Annotated[
        str | None,
        Field(
            description="UID of the (Final) activity instance measuring the study Subgroup Factor.",
            json_schema_extra={"nullable": True},
        ),
    ] = None


class StudySelectionSubgroupFactorEditInput(PatchInputModel):
    name: Annotated[
        str | None, Field(description="name for the study Subgroup Factor")
    ] = None

    short_name: Annotated[
        str | None, Field(description="short name for the study Subgroup Factor")
    ] = None

    code: Annotated[
        str | None, Field(description="code for the study Subgroup Factor")
    ] = None

    description: Annotated[
        str | None, Field(description="description for the study Subgroup Factor")
    ] = None

    activity_instance_uid: Annotated[
        str | None,
        Field(
            description="UID of the (Final) activity instance measuring the study Subgroup Factor. Omit to keep the existing link, pass null to remove it.",
            json_schema_extra={"nullable": True},
        ),
    ] = None


class StudySelectionSubgroupFactorNewOrder(PatchInputModel):
    new_order: Annotated[
        int,
        Field(
            description="new order of the selected Subgroup Factor",
            gt=-settings.max_int_neo4j,
            lt=settings.max_int_neo4j,
        ),
    ]


# Study subgroup levels


class StudySelectionSubgroupLevelBase(StudySelection):
    subgroup_level_uid: Annotated[
        str | None,
        Field(
            description="uid for the study Subgroup Level",
            json_schema_extra={"nullable": True},
        ),
    ]

    name: Annotated[str, Field(description="name for the study Subgroup Level")]

    short_name: Annotated[
        str, Field(description="short name for the study Subgroup Level")
    ]

    code: Annotated[
        str | None,
        Field(
            description="code for the study Subgroup Level",
            json_schema_extra={"nullable": True},
        ),
    ] = None

    description: Annotated[
        str | None,
        Field(
            description="description for the study Subgroup Level",
            json_schema_extra={"nullable": True},
        ),
    ] = None

    subgroup_factor_uid: Annotated[
        str | None,
        Field(
            description="UID of the study Subgroup Factor the level belongs to.",
            json_schema_extra={"nullable": True},
        ),
    ] = None

    data_response_value_uid: Annotated[
        str | None,
        Field(
            description="UID of the term selected as data response value. It is one of the terms of the activity items of the activity instance measuring the subgroup factor.",
            json_schema_extra={"nullable": True},
        ),
    ] = None

    data_response_value_name: Annotated[
        str | None,
        Field(
            description="Name of the term selected as data response value.",
            json_schema_extra={"nullable": True},
        ),
    ] = None

    start_date: Annotated[
        datetime | None,
        Field(description=START_DATE_DESC, json_schema_extra={"nullable": True}),
    ]

    author_username: Annotated[
        str | None,
        Field(
            description=AUTHOR_FIELD_DESC,
            json_schema_extra={"nullable": True},
        ),
    ] = None

    end_date: Annotated[datetime | None, END_DATE_FIELD] = None

    status: Annotated[str | None, STATUS_FIELD] = None

    change_type: Annotated[str | None, CHANGE_TYPE_FIELD] = None

    accepted_version: Annotated[
        bool | None,
        Field(
            description="Denotes if user accepted obsolete subgroup level versions",
            json_schema_extra={"nullable": True},
        ),
    ] = None


class StudySelectionSubgroupLevel(StudySelectionSubgroupLevelBase):
    @classmethod
    def from_study_selection_subgroup_level_vo_and_order(
        cls,
        study_uid: str,
        selection: StudySelectionSubgroupLevelVO,
        order: int,
        study_value_version: str | None = None,
    ) -> Self:
        return cls(
            study_uid=study_uid,
            study_version=study_value_version or get_latest_on_datetime_str(),
            subgroup_level_uid=selection.study_selection_uid,
            name=selection.name,
            short_name=selection.short_name,
            code=selection.code,
            description=selection.description,
            subgroup_factor_uid=selection.subgroup_factor_uid,
            data_response_value_uid=selection.data_response_value_uid,
            data_response_value_name=selection.data_response_value_name,
            order=order,
            start_date=selection.start_date,
            author_username=selection.author_username,
            end_date=selection.end_date,
            status=selection.status,
            change_type=selection.change_type,
            accepted_version=selection.accepted_version,
        )


class StudySelectionSubgroupLevelHistory(StudySelectionSubgroupLevelBase):
    @classmethod
    def from_study_selection_history(
        cls,
        study_selection_history: SelectionHistorySubgroupLevel,
        study_uid: str,
    ) -> Self:
        return cls(
            study_uid=study_uid,
            order=study_selection_history.order,
            subgroup_level_uid=study_selection_history.study_selection_uid,
            name=study_selection_history.subgroup_level_name or "",
            short_name=study_selection_history.subgroup_level_short_name or "",
            code=study_selection_history.subgroup_level_code,
            description=study_selection_history.subgroup_level_description,
            subgroup_factor_uid=study_selection_history.subgroup_factor_uid,
            data_response_value_uid=study_selection_history.data_response_value_uid,
            data_response_value_name=study_selection_history.data_response_value_name,
            start_date=study_selection_history.start_date,
            author_username=UserInfoService.get_author_username_from_id(
                study_selection_history.author_id
            ),
            end_date=study_selection_history.end_date,
            status=study_selection_history.status,
            change_type=study_selection_history.change_type,
            accepted_version=study_selection_history.accepted_version,
        )


class StudySelectionSubgroupLevelVersion(StudySelectionSubgroupLevelHistory):
    changes: Annotated[list[str], Field()]


class StudySelectionSubgroupLevelCreateInput(PostInputModel):
    name: Annotated[str, Field(description="name for the study Subgroup Level")]

    short_name: Annotated[
        str, Field(description="short name for the study Subgroup Level")
    ]

    code: Annotated[
        str | None, Field(description="code for the study Subgroup Level")
    ] = None

    description: Annotated[
        str | None, Field(description="description for the study Subgroup Level")
    ] = None

    subgroup_factor_uid: Annotated[
        str,
        Field(
            min_length=1,
            description="UID of the study Subgroup Factor the level belongs to.",
        ),
    ]

    data_response_value_uid: Annotated[
        str | None,
        Field(
            description="UID of the term to use as data response value. It must be "
            "one of the terms of the activity items of the activity instance "
            "measuring the subgroup factor, which requires a subgroup factor.",
            json_schema_extra={"nullable": True},
        ),
    ] = None


class StudySelectionSubgroupLevelEditInput(PatchInputModel):
    name: Annotated[
        str | None, Field(description="name for the study Subgroup Level")
    ] = None

    short_name: Annotated[
        str | None, Field(description="short name for the study Subgroup Level")
    ] = None

    code: Annotated[
        str | None, Field(description="code for the study Subgroup Level")
    ] = None

    description: Annotated[
        str | None, Field(description="description for the study Subgroup Level")
    ] = None

    subgroup_factor_uid: Annotated[
        str | None,
        Field(
            description="UID of the study Subgroup Factor the level belongs to. Omit to keep the existing link.",
        ),
    ] = None

    data_response_value_uid: Annotated[
        str | None,
        Field(
            description="UID of the term to use as data response value. It must be "
            "one of the terms of the activity items of the activity instance "
            "measuring the subgroup factor. Omit to keep the existing value, "
            "pass null to remove it.",
            json_schema_extra={"nullable": True},
        ),
    ] = None


class StudySelectionSubgroupLevelNewOrder(PatchInputModel):
    new_order: Annotated[
        int,
        Field(
            description="new order of the selected Subgroup Level",
            gt=-settings.max_int_neo4j,
            lt=settings.max_int_neo4j,
        ),
    ]
