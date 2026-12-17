"""Pydantic models for study design populations."""

from datetime import datetime
from typing import Annotated

from pydantic import Field, model_validator

from clinical_mdr_api.domains.study_selections.study_design_population import (
    StudyDesignPopulationType,
)
from clinical_mdr_api.models.generic_models import (
    SimpleNameModel,
)
from clinical_mdr_api.models.utils import BaseModel, PatchInputModel, PostInputModel
from common.config import settings


class StudyDesignPopulationInput(PostInputModel):
    group_id: Annotated[
        str | None,
        Field(
            description="Group identifier for the study design population.",
            json_schema_extra={"nullable": True},
        ),
    ] = None
    name: Annotated[
        str | None,
        Field(
            description="The name of the study design population.",
            json_schema_extra={"nullable": True},
        ),
    ] = None
    definition: Annotated[
        str | None,
        Field(
            description="Definition of the study design population.",
            json_schema_extra={"nullable": True},
        ),
    ] = None
    notes: Annotated[
        str | None,
        Field(
            description="Optional notes for the study design population.",
            json_schema_extra={"nullable": True},
        ),
    ] = None
    population_type: Annotated[
        StudyDesignPopulationType,
        Field(description="The type of the study design population."),
    ] = StudyDesignPopulationType.GENERAL
    activity_instance_uid: Annotated[
        str | None,
        Field(
            description="UID of the (Final) activity instance (data collection "
            "activity instance) linked to this population. Must be of class "
            "CategoricFindings.",
            json_schema_extra={"nullable": True},
        ),
    ] = None

    @model_validator(mode="after")
    def validate_at_least_one_field_is_set(self):
        if not any([self.group_id, self.name, self.definition, self.notes]):
            raise ValueError(
                "At least one of 'group_id', 'name', 'definition' or 'notes' must be provided."
            )
        return self


class StudyDesignPopulationPatchInput(PatchInputModel):
    group_id: Annotated[
        str | None,
        Field(
            description="Group identifier for the study design population.",
            json_schema_extra={"nullable": True},
        ),
    ] = None
    name: Annotated[
        str | None,
        Field(
            description="The name of the study design population.",
            json_schema_extra={"nullable": True},
        ),
    ] = None
    definition: Annotated[
        str | None,
        Field(
            description="Definition of the study design population.",
            json_schema_extra={"nullable": True},
        ),
    ] = None
    notes: Annotated[
        str | None,
        Field(
            description="Optional notes for the study design population.",
            json_schema_extra={"nullable": True},
        ),
    ] = None
    population_type: Annotated[
        StudyDesignPopulationType | None,
        Field(
            description="The type of the study design population.",
            json_schema_extra={"nullable": True},
        ),
    ] = None
    activity_instance_uid: Annotated[
        str | None,
        Field(
            description="UID of the (Final) activity instance (data collection "
            "activity instance) linked to this population. Must be of class "
            "CategoricFindings. Omit to keep the existing link, pass null to "
            "remove it.",
            json_schema_extra={"nullable": True},
        ),
    ] = None


class StudyDesignPopulationCriteria(BaseModel):
    study_criteria_uid: Annotated[str, Field(description="UID of the study criteria.")]
    order: Annotated[
        int | None,
        Field(
            description="Order of the criteria within its criteria type.",
            json_schema_extra={"nullable": True},
        ),
    ] = None
    name_plain: Annotated[
        str | None,
        Field(
            description="Plain text of the criteria (or of its template).",
            json_schema_extra={"nullable": True},
        ),
    ] = None


class StudyDesignPopulation(BaseModel):
    uid: Annotated[
        str, Field(description="The unique identifier of the study design population.")
    ]
    group_id: Annotated[
        str | None,
        Field(
            description="Group identifier for the study design population.",
            json_schema_extra={"nullable": True},
        ),
    ] = None
    name: Annotated[
        str | None,
        Field(
            description="The name of the study design population.",
            json_schema_extra={"nullable": True},
        ),
    ] = None
    definition: Annotated[
        str | None,
        Field(
            description="Definition of the study design population.",
            json_schema_extra={"nullable": True},
        ),
    ] = None
    notes: Annotated[
        str | None,
        Field(
            description="Optional notes for the study design population.",
            json_schema_extra={"nullable": True},
        ),
    ] = None
    population_type: Annotated[
        StudyDesignPopulationType,
        Field(description="The type of the study design population."),
    ] = StudyDesignPopulationType.GENERAL
    study_cohorts: list[SimpleNameModel] = Field(
        default_factory=list,
        description="UID and name of the study cohorts linked to this population.",
    )
    inclusion_criteria: list[StudyDesignPopulationCriteria] = Field(
        default_factory=list,
        description="Inclusion criteria linked to this population. Only "
        "populated when listing or reading populations.",
    )
    exclusion_criteria: list[StudyDesignPopulationCriteria] = Field(
        default_factory=list,
        description="Exclusion criteria linked to this population. Only "
        "populated when listing or reading populations.",
    )
    activity_instance: Annotated[
        SimpleNameModel | None,
        Field(
            description="The (Final) activity instance (data collection activity "
            "instance) linked to this population.",
            json_schema_extra={"nullable": True},
        ),
    ] = None
    is_activity_instance_updated: Annotated[
        bool,
        Field(
            description="True when a newer Final version of the linked activity "
            "instance exists than the one this population is pinned to."
        ),
    ] = False
    order: Annotated[
        int | None,
        Field(
            description="The ordering of the selection.",
            json_schema_extra={"nullable": True},
        ),
    ] = None
    start_date: Annotated[
        datetime | None,
        Field(
            description="The point in time when this version was created.",
            json_schema_extra={"nullable": True},
        ),
    ] = None
    author_username: Annotated[
        str | None, Field(json_schema_extra={"nullable": True})
    ] = None


class StudyDesignPopulationVersion(StudyDesignPopulation):
    study_uid: Annotated[str, Field(description="The unique id of the study.")]
    study_version: Annotated[
        str | None,
        Field(
            description="Study version number, if specified, otherwise None.",
            json_schema_extra={"nullable": True},
        ),
    ] = None
    start_date: Annotated[
        datetime,
        Field(description="The point in time when this version was created."),
    ]
    end_date: Annotated[
        datetime | None,
        Field(
            description="The point in time when this version was superseded.",
            json_schema_extra={"nullable": True},
        ),
    ] = None
    status: Annotated[
        str | None,
        Field(
            description="Status of the study at the time of this version.",
            json_schema_extra={"nullable": True},
        ),
    ] = None
    author_username: Annotated[
        str | None, Field(json_schema_extra={"nullable": True})
    ] = None
    change_type: Annotated[str | None, Field(json_schema_extra={"nullable": True})] = (
        None
    )
    changes: Annotated[
        list[str],
        Field(
            description="List of changes between the current and the previous version."
        ),
    ]


class StudySelectionDesignPopulationNewOrder(BaseModel):
    new_order: Annotated[
        int,
        Field(
            description="new order of the selected study design population",
            gt=-settings.max_int_neo4j,
            lt=settings.max_int_neo4j,
        ),
    ]


class StudyCohortDataResponseValueConflict(BaseModel):
    cohort_uid: Annotated[str, Field(description="UID of the study cohort.")]
    cohort_name: Annotated[str, Field(description="Name of the study cohort.")]
    data_response_value_name: Annotated[
        str | None,
        Field(
            description="Name of the Data Response Value codelist term that would be cleared.",
            json_schema_extra={"nullable": True},
        ),
    ] = None
