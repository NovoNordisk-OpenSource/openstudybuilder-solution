from typing import Annotated

from fastapi import Body, Path, Request

from clinical_mdr_api.models.study_selections import study_dictionary_selection
from clinical_mdr_api.routers import (
    _generic_descriptions,
    decorators,
    study_router as router,
)
from clinical_mdr_api.services.studies.study_dictionary_selection import (
    StudyDictionarySelectionService,
)
from common.auth import rbac
from common.auth.dependencies import security
from common.models.error import ErrorResponse

studyUID = Path(description="The unique id of the study.")

study_dictionary_selection_uid_description = Path(
    description="The unique id of the study dictionary selection."
)


"""
    API endpoints to study dictionary selections
"""


@router.get(
    "/studies/{study_uid}/study-dictionary-selections",
    dependencies=[security, rbac.STUDY_READ],
    summary="List all study dictionary selections currently selected for the study.",
    description="""
State before:
 - Study must exist.

Business logic:
 - By default (no study status is provided) list all study dictionary selections for the study uid in status draft. If the study not exist in status draft then return the
   study dictionary selections for the study in status released. If the study uid only exist as deleted then this is returned.
 - If the locked study status parameter is requested then a study version should also be provided, and then the study dictionary selections for the specific locked study version are returned.

State after:
 - no change.

Possible errors:
 - Invalid study-uid.
""",
    response_model_exclude_unset=True,
    status_code=200,
    responses={
        403: _generic_descriptions.ERROR_403,
        404: _generic_descriptions.ERROR_404,
    },
)
@decorators.allow_exports(
    {
        "defaults": [
            "uid",
            "dictionary_term",
            "study_uid",
            "study_version",
        ],
        "formats": [
            "text/csv",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            "text/xml",
            "application/json",
        ],
    }
)
def get_all(
    request: Request,  # request is actually required by the allow_exports decorator
    study_uid: Annotated[str, studyUID],
    study_value_version: Annotated[
        str | None, _generic_descriptions.STUDY_VALUE_VERSION_QUERY
    ] = None,
) -> list[study_dictionary_selection.StudyDictionarySelection]:
    service = StudyDictionarySelectionService()
    return service.get_dictionary_selections_in_study(
        study_uid=study_uid, study_value_version=study_value_version
    )


@router.get(
    "/studies/{study_uid}/study-dictionary-selections/audit-trail",
    dependencies=[security, rbac.STUDY_READ],
    summary="List audit trail related to all study dictionary selections within the specified study-uid",
    description="""
State before:
 - Study must exist.

Business logic:
 - List all study dictionary selection audit trail within the specified study-uid.

State after:
 - no change.

Possible errors:
 - Invalid study-uid.
     """,
    response_model_exclude_unset=True,
    status_code=200,
    responses={
        403: _generic_descriptions.ERROR_403,
        404: {
            "model": ErrorResponse,
            "description": "Not Found - there exist no selection of the provided study.",
        },
    },
)
def get_study_dictionary_selections_all_audit_trail(
    study_uid: Annotated[str, studyUID],
) -> list[study_dictionary_selection.StudyDictionarySelectionVersion]:
    service = StudyDictionarySelectionService()
    return service.audit_trail_all_dictionary_selections(study_uid)


@router.get(
    "/studies/{study_uid}/study-dictionary-selections/{study_dictionary_selection_uid}",
    dependencies=[security, rbac.STUDY_READ],
    summary="List all definitions for a specific study dictionary selection",
    description="""
State before:
 - Study and study dictionary selection must exist

Business logic:
 - By default (no study status is provided) return the study dictionary selection for the study uid in status draft. If the study not exist in status draft then return it for
   the study in status released. If the study uid only exist as deleted then this is returned.
 - If the locked study status parameter is requested then a study version should also be provided, and then the specified study dictionary selection for the specific locked study version is returned.

State after:
 - no change

Possible errors:
 - Invalid study-uid or study_dictionary_selection_uid.
    """,
    response_model_exclude_unset=True,
    status_code=200,
    responses={
        403: _generic_descriptions.ERROR_403,
        404: {
            "model": ErrorResponse,
            "description": "Not Found - there exist no dictionary selection for the study provided.",
        },
    },
)
def get_study_dictionary_selection(
    study_uid: Annotated[str, studyUID],
    study_dictionary_selection_uid: Annotated[
        str, study_dictionary_selection_uid_description
    ],
    study_value_version: Annotated[
        str | None, _generic_descriptions.STUDY_VALUE_VERSION_QUERY
    ] = None,
) -> study_dictionary_selection.StudyDictionarySelection:
    service = StudyDictionarySelectionService()
    return service.find_by_uid(
        study_uid=study_uid,
        study_dictionary_selection_uid=study_dictionary_selection_uid,
        study_value_version=study_value_version,
    )


@router.get(
    "/studies/{study_uid}/study-dictionary-selections/{study_dictionary_selection_uid}/audit-trail",
    dependencies=[security, rbac.STUDY_READ],
    summary="List audit trail related to definition of a specific study dictionary selection",
    description="""
State before:
 - Study and study dictionary selection must exist.

Business logic:
 - List the audit trail entries related to the specified study dictionary selection for the specified study-uid.

State after:
 - no change.

Possible errors:
 - Invalid study-uid.
     """,
    response_model_exclude_unset=True,
    status_code=200,
    responses={
        403: _generic_descriptions.ERROR_403,
        404: {
            "model": ErrorResponse,
            "description": "Not Found - there exist no selection of the dictionary selection provided for the study provided.",
        },
    },
)
def get_study_dictionary_selection_audit_trail(
    study_uid: Annotated[str, studyUID],
    study_dictionary_selection_uid: Annotated[
        str, study_dictionary_selection_uid_description
    ],
) -> list[study_dictionary_selection.StudyDictionarySelectionVersion]:
    service = StudyDictionarySelectionService()
    return service.audit_trail(
        study_uid=study_uid,
        study_dictionary_selection_uid=study_dictionary_selection_uid,
    )


@router.post(
    "/studies/{study_uid}/study-dictionary-selections",
    dependencies=[security, rbac.STUDY_WRITE],
    summary="Add a study dictionary selection to a study",
    description="""
State before:
 - Study must exist and study status must be in draft.
 - The study must not already have a dictionary selection selected for the same dictionary codelist.

Business logic:
 - Add a study dictionary selection to a study based on selection of a dictionary term.

State after:
 - dictionary selection is added to the study.
 - Added new entry in the audit trail for the creation of the study dictionary selection.

Possible errors:
 - Invalid study-uid or dictionary term uid.
 - The study contains already a selected dictionary selection for the dictionary codelist of the term.
    """,
    response_model_exclude_unset=True,
    status_code=201,
    responses={
        403: _generic_descriptions.ERROR_403,
        404: {
            "model": ErrorResponse,
            "description": "Not Found - Study or dictionary term is not found with the passed uid.",
        },
        409: {
            "model": ErrorResponse,
            "description": "Conflict - A dictionary selection is already selected for the dictionary codelist of the term.",
        },
    },
)
@decorators.validate_if_study_is_not_locked("study_uid")
def post_new_dictionary_selection_create(
    study_uid: Annotated[str, studyUID],
    selection: Annotated[
        study_dictionary_selection.StudyDictionarySelectionInput,
        Body(description="Related parameters of the selection that shall be created."),
    ],
) -> study_dictionary_selection.StudyDictionarySelection:
    service = StudyDictionarySelectionService()
    return service.create(
        study_uid=study_uid, study_dictionary_selection_input=selection
    )


@router.delete(
    "/studies/{study_uid}/study-dictionary-selections/{study_dictionary_selection_uid}",
    dependencies=[security, rbac.STUDY_WRITE],
    summary="Delete a study dictionary selection.",
    description="""
State before:
 - Study must exist and study status must be in draft.
 - study-dictionary-selection-uid must exist.

Business logic:
 - Remove specified study dictionary selection from the study.
 - Reference to the study dictionary selection should still exist in the audit trail.

State after:
 - Study dictionary selection deleted from the study, but still exist as a node in the database with a reference from the audit trail.
 - Added new entry in the audit trail for the deletion of the study dictionary selection.

Possible errors:
 - Invalid study-uid or study_dictionary_selection_uid.
    """,
    status_code=204,
    responses={
        403: _generic_descriptions.ERROR_403,
        204: {"description": "No Content - The selection was successfully deleted."},
        404: {
            "model": ErrorResponse,
            "description": "Not Found - the study or dictionary selection doesn't exist.",
        },
    },
)
@decorators.validate_if_study_is_not_locked("study_uid")
def delete_study_dictionary_selection(
    study_uid: Annotated[str, studyUID],
    study_dictionary_selection_uid: Annotated[
        str, study_dictionary_selection_uid_description
    ],
):
    service = StudyDictionarySelectionService()
    service.delete(
        study_uid=study_uid,
        study_dictionary_selection_uid=study_dictionary_selection_uid,
    )


@router.patch(
    "/studies/{study_uid}/study-dictionary-selections/{study_dictionary_selection_uid}",
    dependencies=[security, rbac.STUDY_WRITE],
    summary="Edit a study dictionary selection",
    description="""
State before:
 - Study must exist and study status must be in draft.

Business logic:
 - Same logic applies as for creating a study dictionary selection (see POST /study-dictionary-selections).
 - Only the provided properties are updated.

State after:
 - Study dictionary selection is updated.
 - Added new entry in the audit trail for the update of the study dictionary selection.

Possible errors:
 - Invalid study-uid, study_dictionary_selection_uid or dictionary term uid.
 - The study contains already a selected dictionary selection for the dictionary codelist of the new term.
    """,
    response_model_exclude_unset=True,
    status_code=200,
    responses={
        403: _generic_descriptions.ERROR_403,
        404: {
            "model": ErrorResponse,
            "description": "Not Found - There exist no study, dictionary selection or dictionary term.",
        },
        409: {
            "model": ErrorResponse,
            "description": "Conflict - A dictionary selection is already selected for the dictionary codelist of the term.",
        },
    },
)
@decorators.validate_if_study_is_not_locked("study_uid")
def patch_update_dictionary_selection(
    study_uid: Annotated[str, studyUID],
    study_dictionary_selection_uid: Annotated[
        str, study_dictionary_selection_uid_description
    ],
    selection: Annotated[
        study_dictionary_selection.StudyDictionarySelectionEditInput,
        Body(description="Related parameters of the selection that shall be updated."),
    ],
) -> study_dictionary_selection.StudyDictionarySelection:
    service = StudyDictionarySelectionService()
    return service.edit(
        study_uid=study_uid,
        study_dictionary_selection_uid=study_dictionary_selection_uid,
        study_dictionary_selection_input=selection,
    )
