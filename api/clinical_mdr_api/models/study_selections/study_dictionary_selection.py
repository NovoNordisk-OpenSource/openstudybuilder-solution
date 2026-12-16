from datetime import datetime
from typing import Annotated, Self

from pydantic import ConfigDict, Field, field_validator

from clinical_mdr_api.domains.study_definition_aggregates.study_metadata import (
    StudyStatus,
)
from clinical_mdr_api.domains.study_selections.study_selection_dictionary import (
    StudyDictionarySelectionVO,
)
from clinical_mdr_api.domains.user_info import UserInfoService
from clinical_mdr_api.models.utils import (
    BaseModel,
    PatchInputModel,
    PostInputModel,
    get_latest_on_datetime_str,
)


class StudyDictionarySelectionInput(PostInputModel):
    dictionary_term_uid: Annotated[
        str, Field(description="Dictionary term uid to select for the study")
    ]
    description: Annotated[
        str | None, Field(description="Description of the study dictionary selection")
    ] = None


class StudyDictionarySelectionEditInput(PatchInputModel):
    dictionary_term_uid: Annotated[
        str | None,
        Field(description="Updated dictionary term uid to select for the study"),
    ] = None
    description: Annotated[
        str | None,
        Field(description="Updated description of the study dictionary selection"),
    ] = None


class StudyDictionarySelectionOGM(BaseModel, StudyDictionarySelectionVO):
    model_config = ConfigDict(from_attributes=True)

    uid: Annotated[
        str,
        Field(
            description="Uid of the StudyDictionarySelection",
            json_schema_extra={"source": "uid"},
        ),
    ]
    study_uid: Annotated[
        str,
        Field(
            description="Uid of the study",
            json_schema_extra={"source": "has_after.audit_trail.uid"},
        ),
    ]

    study_status: Annotated[StudyStatus, Field(json_schema_extra={"source": "status"})]

    @field_validator("study_status", mode="before")
    @classmethod
    def instantiate_study_status(cls, value):
        return StudyStatus[value]

    start_date: Annotated[
        datetime,
        Field(
            description="The most recent point in time when the study dictionary selection was edited."
            "The format is ISO 8601 in UTC±0, e.g.: '2020-10-31T16:00:00+00:00' for October 31, 2020 at 6pm in UTC+2 timezone.",
            json_schema_extra={"source": "has_after.date"},
        ),
    ]
    author_id: Annotated[
        str,
        Field(
            description="ID of user that created last modification",
            json_schema_extra={"source": "has_after.author_id", "nullable": True},
        ),
    ]

    dictionary_term_uid: Annotated[
        str,
        Field(
            description="Dictionary term uid selected for the study",
            json_schema_extra={"source": "has_dictionary_term.uid"},
        ),
    ]
    description: Annotated[
        str | None,
        Field(
            description="Description of the study dictionary selection",
            json_schema_extra={"source": "description", "nullable": True},
        ),
    ] = None
    automatically_created: Annotated[
        bool,
        Field(
            description="Boolean to register the way the StudyDictionarySelection was created, if true means that it was created automatically",
            json_schema_extra={"source": "automatically_created"},
        ),
    ] = False


class StudyDictionarySelectionOGMVer(StudyDictionarySelectionOGM):
    study_uid: Annotated[
        str,
        Field(
            description="Uid of the study",
            json_schema_extra={"source": "has_after.audit_trail.uid"},
        ),
    ]
    change_type: Annotated[
        str,
        Field(
            description="type of action",
            json_schema_extra={"source": "has_after.__label__"},
        ),
    ]
    end_date: Annotated[
        datetime | None,
        Field(
            description="The last point in time when the study dictionary selection was modified."
            "The format is ISO 8601 in UTC±0, e.g.: '2020-10-31T16:00:00+00:00' for October 31, 2020 at 6pm in UTC+2 timezone.",
            json_schema_extra={"source": "has_before.date", "nullable": True},
        ),
    ] = None


class StudyDictionaryTerm(BaseModel):
    uid: Annotated[str, Field(description="Uid of the dictionary term")]
    name: Annotated[str, Field(description="Name of the dictionary term")]
    dictionary_id: Annotated[
        str, Field(description="Identifier of the term within its dictionary")
    ]
    codelist_uid: Annotated[
        str, Field(description="Uid of the dictionary codelist of the term")
    ]
    codelist_name: Annotated[
        str, Field(description="Name of the dictionary codelist of the term")
    ]


class StudyDictionarySelection(BaseModel):
    uid: Annotated[str, Field(description="Uid of the StudyDictionarySelection")]
    study_uid: Annotated[str, Field(description="Uid of the Study")]
    study_version: Annotated[
        str | None,
        Field(
            description="Study version number, if specified, otherwise None.",
            json_schema_extra={"nullable": True},
        ),
    ]
    dictionary_term: Annotated[
        StudyDictionaryTerm | None,
        Field(json_schema_extra={"nullable": True}),
    ]
    description: Annotated[
        str | None,
        Field(
            description="Description of the study dictionary selection",
            json_schema_extra={"nullable": True},
        ),
    ]
    automatically_created: Annotated[
        bool,
        Field(
            description="Boolean to register the way the StudyDictionarySelection was created, if true means that it was created automatically",
        ),
    ] = False
    start_date: Annotated[
        datetime,
        Field(description="Study dictionary selection last modification date"),
    ]
    end_date: Annotated[
        datetime | None,
        Field(
            description="Study dictionary selection last modification date",
            json_schema_extra={"nullable": True},
        ),
    ] = None
    study_status: Annotated[str, Field(description="Study dictionary selection status")]
    author_username: Annotated[
        str | None, Field(json_schema_extra={"nullable": True})
    ] = None
    change_type: Annotated[
        str | None,
        Field(description="Type of Action", json_schema_extra={"nullable": True}),
    ] = None

    @classmethod
    def from_study_dictionary_selection_vo(
        cls,
        study_dictionary_selection_vo: StudyDictionarySelectionVO,
        dictionary_term: StudyDictionaryTerm | None,
        study_value_version: str | None = None,
    ) -> Self:
        return cls(
            uid=study_dictionary_selection_vo.uid or "",
            study_uid=study_dictionary_selection_vo.study_uid,
            study_version=study_value_version or get_latest_on_datetime_str(),
            dictionary_term=dictionary_term,
            description=study_dictionary_selection_vo.description,
            author_username=UserInfoService.get_author_username_from_id(
                study_dictionary_selection_vo.author_id
            ),
            start_date=study_dictionary_selection_vo.start_date,
            end_date=study_dictionary_selection_vo.end_date,
            study_status=study_dictionary_selection_vo.study_status.name,
            automatically_created=study_dictionary_selection_vo.automatically_created,
        )


class StudyDictionarySelectionVersion(StudyDictionarySelection):
    changes: Annotated[list[str], Field()]
