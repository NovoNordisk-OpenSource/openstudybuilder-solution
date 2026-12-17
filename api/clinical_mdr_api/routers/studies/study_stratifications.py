"""API endpoints for study stratification factors and study stratification levels"""

from typing import Annotated

from fastapi import Body, Path, Query, Request

from clinical_mdr_api.models.controlled_terminologies.ct_term import SimpleTermModel
from clinical_mdr_api.models.generic_models import ClearedDataResponseValue
from clinical_mdr_api.models.study_selections.study_stratification import (
    StudySelectionStratificationFactor,
    StudySelectionStratificationFactorCreateInput,
    StudySelectionStratificationFactorEditInput,
    StudySelectionStratificationFactorNewOrder,
    StudySelectionStratificationFactorVersion,
    StudySelectionStratificationLevel,
    StudySelectionStratificationLevelCreateInput,
    StudySelectionStratificationLevelEditInput,
    StudySelectionStratificationLevelNewOrder,
    StudySelectionStratificationLevelVersion,
)
from clinical_mdr_api.models.utils import CustomPage
from clinical_mdr_api.repositories._utils import FilterOperator
from clinical_mdr_api.routers import (
    _generic_descriptions,
    decorators,
    study_router as router,
)
from clinical_mdr_api.routers.studies import utils
from clinical_mdr_api.services.studies.study_stratification_factor_selection import (
    StudyStratificationFactorSelectionService,
)
from clinical_mdr_api.services.studies.study_stratification_level_selection import (
    StudyStratificationLevelSelectionService,
)
from common.auth import rbac
from common.auth.dependencies import security
from common.config import settings
from common.models.error import ErrorResponse

study_stratification_factor_uid_path = Path(
    description="The unique id of the study stratification factor."
)
study_stratification_level_uid_path = Path(
    description="The unique id of the study stratification level."
)

# API Study-Stratification-Factors endpoints


@router.post(
    "/studies/{study_uid}/study-stratification-factors",
    dependencies=[security, rbac.STUDY_WRITE],
    summary="Creating a study stratification factor selection based on the input data",
    response_model_exclude_unset=True,
    status_code=201,
    responses={
        400: _generic_descriptions.ERROR_400,
        403: _generic_descriptions.ERROR_403,
        404: _generic_descriptions.ERROR_404,
    },
)
@decorators.validate_if_study_is_not_locked("study_uid")
def post_new_stratification_factor_selection_create(
    study_uid: Annotated[str, utils.studyUID],
    selection: Annotated[
        StudySelectionStratificationFactorCreateInput,
        Body(description="Related parameters of the selection that shall be created."),
    ],
) -> StudySelectionStratificationFactor:
    service = StudyStratificationFactorSelectionService()
    return service.make_selection(study_uid=study_uid, selection_create_input=selection)


@router.get(
    "/studies/{study_uid}/study-stratification-factors",
    dependencies=[security, rbac.STUDY_READ],
    summary="List all study stratification factors currently selected for the study",
    description=f"""
State before:
- Study must exist.

Business logic:
- List all study stratification factors of the study. If a study value version is
  provided, the stratification factors of that released or locked study version are returned.

State after:
- no change.

Possible errors:
- Invalid study-uid.

{_generic_descriptions.DATA_EXPORTS_HEADER}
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
            "uid=stratification_factor_uid",
            "name",
            "short_name",
            "code",
            "description",
            "activity_instance_uid",
            "stratification_level_name=stratification_levels.name",
            "stratification_level_short_name=stratification_levels.short_name",
            "start_date",
            "author_username",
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
def get_all_selected_stratification_factors(
    request: Request,  # request is actually required by the allow_exports decorator
    study_uid: Annotated[str, utils.studyUID],
    sort_by: _generic_descriptions.SORT_BY_QUERY = None,
    page_number: _generic_descriptions.PAGE_NUMBER_QUERY = settings.default_page_number,
    page_size: _generic_descriptions.PAGE_SIZE_QUERY = settings.default_page_size,
    filters: _generic_descriptions.FILTERS_QUERY = None,
    operator: _generic_descriptions.FILTER_OPERATOR_QUERY = settings.default_filter_operator,
    total_count: _generic_descriptions.TOTAL_COUNT_QUERY = False,
    study_value_version: Annotated[
        str | None, _generic_descriptions.STUDY_VALUE_VERSION_QUERY
    ] = None,
) -> CustomPage[StudySelectionStratificationFactor]:
    service = StudyStratificationFactorSelectionService()
    all_selections = service.get_all_selection(
        study_uid=study_uid,
        sort_by=sort_by,
        page_number=page_number,
        page_size=page_size,
        filter_by=filters,
        filter_operator=FilterOperator.from_str(operator),
        total_count=total_count,
        study_value_version=study_value_version,
    )
    return CustomPage(
        items=all_selections.items,
        total=all_selections.total,
        page=page_number,
        size=page_size,
    )


@router.get(
    "/studies/{study_uid}/study-stratification-factors/audit-trail",
    dependencies=[security, rbac.STUDY_READ],
    summary="List audit trail related to all study stratification factors of the study.",
    response_model_exclude_unset=True,
    status_code=200,
    responses={
        403: _generic_descriptions.ERROR_403,
        404: _generic_descriptions.ERROR_404,
    },
)
def get_all_stratification_factor_audit_trail(
    study_uid: Annotated[str, utils.studyUID],
) -> list[StudySelectionStratificationFactorVersion]:
    service = StudyStratificationFactorSelectionService()
    return service.get_all_selection_audit_trail(study_uid=study_uid)


@router.get(
    "/studies/{study_uid}/study-stratification-factors/{study_stratification_factor_uid}",
    dependencies=[security, rbac.STUDY_READ],
    summary="Returns specific study stratification factor",
    response_model_exclude_unset=True,
    status_code=200,
    responses={
        403: _generic_descriptions.ERROR_403,
        404: {
            "model": ErrorResponse,
            "description": "Not Found - there exists no selection of the stratification factor for the study provided.",
        },
    },
)
def get_selected_stratification_factor(
    study_uid: Annotated[str, utils.studyUID],
    study_stratification_factor_uid: Annotated[
        str, study_stratification_factor_uid_path
    ],
    study_value_version: Annotated[
        str | None, _generic_descriptions.STUDY_VALUE_VERSION_QUERY
    ] = None,
) -> StudySelectionStratificationFactor:
    service = StudyStratificationFactorSelectionService()
    return service.get_specific_selection(
        study_uid=study_uid,
        study_selection_uid=study_stratification_factor_uid,
        study_value_version=study_value_version,
    )


@router.patch(
    "/studies/{study_uid}/study-stratification-factors/{study_stratification_factor_uid}",
    dependencies=[security, rbac.STUDY_WRITE],
    summary="Edit a study stratification factor",
    description="""
State before:
- Study must exist and be in status draft.

Business logic:
- Changing the activity instance measuring the factor is rejected if the
  data response value of one of the levels of the factor would no longer be offered.

State after:
- Added new entry in the audit trail for the update of the study stratification factor.""",
    response_model_exclude_unset=True,
    status_code=200,
    responses={
        400: _generic_descriptions.ERROR_400,
        403: _generic_descriptions.ERROR_403,
        404: {
            "model": ErrorResponse,
            "description": "Not Found - There exists no selection between the study and stratification factor.",
        },
    },
)
@decorators.validate_if_study_is_not_locked("study_uid")
def patch_update_stratification_factor_selection(
    study_uid: Annotated[str, utils.studyUID],
    study_stratification_factor_uid: Annotated[
        str, study_stratification_factor_uid_path
    ],
    selection: Annotated[
        StudySelectionStratificationFactorEditInput,
        Body(description="Related parameters of the selection that shall be updated."),
    ],
    clear_data_response_values: Annotated[
        bool,
        Query(
            description="Confirms that changing the activity instance removes the "
            "Data Response Value of the levels the new instance does not offer."
        ),
    ] = False,
) -> StudySelectionStratificationFactor:
    service = StudyStratificationFactorSelectionService()
    return service.patch_selection(
        study_uid=study_uid,
        study_selection_uid=study_stratification_factor_uid,
        selection_update_input=selection,
        clear_data_response_values=clear_data_response_values,
    )


@router.get(
    "/studies/{study_uid}/study-stratification-factors/{study_stratification_factor_uid}/data-response-values",
    dependencies=[security, rbac.STUDY_READ],
    summary="Return the terms selectable as Data Response Value by a Study Stratification Level of the Study Stratification Factor.",
    description="""
State before:
 - Study and study stratification factor must exist.

Business logic:
 - Returns the terms of the activity items of the activity instance linked to the study stratification factor, restricted to the valid codelists for items of the activity item class.
 - Returns an empty list when the study stratification factor has no activity instance.

State after:
 - No change.

Possible errors:
 - Invalid study-uid or study-stratification-factor-uid.
""",
    response_model_exclude_unset=True,
    status_code=200,
    responses={
        403: _generic_descriptions.ERROR_403,
        404: _generic_descriptions.ERROR_404,
    },
)
def get_study_stratification_factor_data_response_values(
    study_uid: Annotated[str, utils.studyUID],
    study_stratification_factor_uid: Annotated[
        str, study_stratification_factor_uid_path
    ],
) -> list[SimpleTermModel]:
    return StudyStratificationFactorSelectionService().get_data_response_values(
        study_uid=study_uid, study_selection_uid=study_stratification_factor_uid
    )


@router.get(
    "/studies/{study_uid}/study-stratification-factors/{study_stratification_factor_uid}/data-response-value-conflicts",
    dependencies=[security, rbac.STUDY_READ],
    summary="Return the levels that would lose their Data Response Value if the activity instance of the factor changed.",
    description="""
Business logic:
 - Returns the levels of the factor whose Data Response Value is not one of the terms of the given activity instance.
 - Passing the factor's own activity instance checks the update to its latest version.

State after:
 - No change.
""",
    response_model_exclude_unset=True,
    status_code=200,
    responses={
        403: _generic_descriptions.ERROR_403,
        404: _generic_descriptions.ERROR_404,
    },
)
def get_study_stratification_factor_data_response_value_conflicts(
    study_uid: Annotated[str, utils.studyUID],
    study_stratification_factor_uid: Annotated[
        str, study_stratification_factor_uid_path
    ],
    activity_instance_uid: Annotated[
        str | None,
        Query(description="UID of the new activity instance, if any."),
    ] = None,
) -> list[ClearedDataResponseValue]:
    return (
        StudyStratificationFactorSelectionService().get_data_response_value_conflicts(
            study_uid=study_uid,
            study_selection_uid=study_stratification_factor_uid,
            activity_instance_uid=activity_instance_uid,
        )
    )


@router.get(
    "/studies/{study_uid}/study-stratification-factors/{study_stratification_factor_uid}/audit-trail",
    dependencies=[security, rbac.STUDY_READ],
    summary="List audit trail related to definition of a specific study stratification factor.",
    response_model_exclude_unset=True,
    status_code=200,
    responses={
        403: _generic_descriptions.ERROR_403,
        404: {
            "model": ErrorResponse,
            "description": "Not Found - there exists no selection of the stratification factor for the study provided.",
        },
    },
)
def get_selected_stratification_factor_audit_trail(
    study_uid: Annotated[str, utils.studyUID],
    study_stratification_factor_uid: Annotated[
        str, study_stratification_factor_uid_path
    ],
) -> list[StudySelectionStratificationFactorVersion]:
    service = StudyStratificationFactorSelectionService()
    return service.get_specific_selection_audit_trail(
        study_uid=study_uid, study_selection_uid=study_stratification_factor_uid
    )


@router.delete(
    "/studies/{study_uid}/study-stratification-factors/{study_stratification_factor_uid}",
    dependencies=[security, rbac.STUDY_WRITE],
    summary="Delete a study stratification factor",
    description="""
Business logic:
- A study stratification factor that still has study stratification levels cannot be deleted.""",
    status_code=204,
    responses={
        400: _generic_descriptions.ERROR_400,
        403: _generic_descriptions.ERROR_403,
        204: {"description": "No Content - The selection was successfully deleted."},
        404: {
            "model": ErrorResponse,
            "description": "Not Found - there exists no selection of the stratification factor and the study provided.",
        },
    },
)
@decorators.validate_if_study_is_not_locked("study_uid")
def delete_selected_stratification_factor(
    study_uid: Annotated[str, utils.studyUID],
    study_stratification_factor_uid: Annotated[
        str, study_stratification_factor_uid_path
    ],
):
    service = StudyStratificationFactorSelectionService()
    service.delete_selection(
        study_uid=study_uid, study_selection_uid=study_stratification_factor_uid
    )


@router.patch(
    "/studies/{study_uid}/study-stratification-factors/{study_stratification_factor_uid}/order",
    dependencies=[security, rbac.STUDY_WRITE],
    summary="Change the order of a study stratification factor",
    response_model_exclude_unset=True,
    status_code=200,
    responses={
        403: _generic_descriptions.ERROR_403,
        404: {
            "model": ErrorResponse,
            "description": "Not Found - There exists no selection between the study and stratification factor to reorder.",
        },
    },
)
@decorators.validate_if_study_is_not_locked("study_uid")
def patch_new_stratification_factor_selection_order(
    study_uid: Annotated[str, utils.studyUID],
    study_stratification_factor_uid: Annotated[
        str, study_stratification_factor_uid_path
    ],
    new_order_input: Annotated[
        StudySelectionStratificationFactorNewOrder,
        Body(description="New value to set for the order property of the selection"),
    ],
) -> StudySelectionStratificationFactor:
    service = StudyStratificationFactorSelectionService()
    return service.set_new_order(
        study_uid=study_uid,
        study_selection_uid=study_stratification_factor_uid,
        new_order=new_order_input.new_order,
    )


# API Study-Stratification-Levels endpoints


@router.post(
    "/studies/{study_uid}/study-stratification-levels",
    dependencies=[security, rbac.STUDY_WRITE],
    summary="Creating a study stratification level selection based on the input data",
    description="""
Business logic:
- A level may belong to a study stratification factor.
- A data response value requires a stratification factor, and must be one of the terms
  of the activity items of the activity instance measuring the factor.""",
    response_model_exclude_unset=True,
    status_code=201,
    responses={
        400: _generic_descriptions.ERROR_400,
        403: _generic_descriptions.ERROR_403,
        404: _generic_descriptions.ERROR_404,
    },
)
@decorators.validate_if_study_is_not_locked("study_uid")
def post_new_stratification_level_selection_create(
    study_uid: Annotated[str, utils.studyUID],
    selection: Annotated[
        StudySelectionStratificationLevelCreateInput,
        Body(description="Related parameters of the selection that shall be created."),
    ],
) -> StudySelectionStratificationLevel:
    service = StudyStratificationLevelSelectionService()
    return service.make_selection(study_uid=study_uid, selection_create_input=selection)


@router.get(
    "/studies/{study_uid}/study-stratification-levels",
    dependencies=[security, rbac.STUDY_READ],
    summary="List all study stratification levels currently selected for the study",
    description=f"""
State before:
- Study must exist.

Business logic:
- List all study stratification levels of the study, optionally of a given stratification factor.
  If a study value version is provided, the stratification levels of that released or
  locked study version are returned.

State after:
- no change.

Possible errors:
- Invalid study-uid.

{_generic_descriptions.DATA_EXPORTS_HEADER}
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
            "uid=stratification_level_uid",
            "name",
            "short_name",
            "code",
            "description",
            "stratification_factor_uid",
            "data_response_value_name",
            "start_date",
            "author_username",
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
def get_all_selected_stratification_levels(
    request: Request,  # request is actually required by the allow_exports decorator
    study_uid: Annotated[str, utils.studyUID],
    sort_by: _generic_descriptions.SORT_BY_QUERY = None,
    page_number: _generic_descriptions.PAGE_NUMBER_QUERY = settings.default_page_number,
    page_size: _generic_descriptions.PAGE_SIZE_QUERY = settings.default_page_size,
    filters: _generic_descriptions.FILTERS_QUERY = None,
    operator: _generic_descriptions.FILTER_OPERATOR_QUERY = settings.default_filter_operator,
    total_count: _generic_descriptions.TOTAL_COUNT_QUERY = False,
    stratification_factor_uid: Annotated[
        str | None,
        Query(
            description="The unique id of the study stratification factor for which the study stratification levels should be returned",
        ),
    ] = None,
    study_value_version: Annotated[
        str | None, _generic_descriptions.STUDY_VALUE_VERSION_QUERY
    ] = None,
) -> CustomPage[StudySelectionStratificationLevel]:
    service = StudyStratificationLevelSelectionService()
    all_selections = service.get_all_selection(
        study_uid=study_uid,
        sort_by=sort_by,
        page_number=page_number,
        page_size=page_size,
        filter_by=filters,
        filter_operator=FilterOperator.from_str(operator),
        total_count=total_count,
        stratification_factor_uid=stratification_factor_uid,
        study_value_version=study_value_version,
    )
    return CustomPage(
        items=all_selections.items,
        total=all_selections.total,
        page=page_number,
        size=page_size,
    )


@router.get(
    "/studies/{study_uid}/study-stratification-levels/audit-trail",
    dependencies=[security, rbac.STUDY_READ],
    summary="List audit trail related to all study stratification levels of the study.",
    response_model_exclude_unset=True,
    status_code=200,
    responses={
        403: _generic_descriptions.ERROR_403,
        404: _generic_descriptions.ERROR_404,
    },
)
def get_all_stratification_level_audit_trail(
    study_uid: Annotated[str, utils.studyUID],
) -> list[StudySelectionStratificationLevelVersion]:
    service = StudyStratificationLevelSelectionService()
    return service.get_all_selection_audit_trail(study_uid=study_uid)


@router.get(
    "/studies/{study_uid}/study-stratification-levels/{study_stratification_level_uid}",
    dependencies=[security, rbac.STUDY_READ],
    summary="Returns specific study stratification level",
    response_model_exclude_unset=True,
    status_code=200,
    responses={
        403: _generic_descriptions.ERROR_403,
        404: {
            "model": ErrorResponse,
            "description": "Not Found - there exists no selection of the stratification level for the study provided.",
        },
    },
)
def get_selected_stratification_level(
    study_uid: Annotated[str, utils.studyUID],
    study_stratification_level_uid: Annotated[str, study_stratification_level_uid_path],
    study_value_version: Annotated[
        str | None, _generic_descriptions.STUDY_VALUE_VERSION_QUERY
    ] = None,
) -> StudySelectionStratificationLevel:
    service = StudyStratificationLevelSelectionService()
    return service.get_specific_selection(
        study_uid=study_uid,
        study_selection_uid=study_stratification_level_uid,
        study_value_version=study_value_version,
    )


@router.patch(
    "/studies/{study_uid}/study-stratification-levels/{study_stratification_level_uid}",
    dependencies=[security, rbac.STUDY_WRITE],
    summary="Edit a study stratification level",
    description="""
State before:
- Study must exist and be in status draft.

State after:
- Added new entry in the audit trail for the update of the study stratification level.""",
    response_model_exclude_unset=True,
    status_code=200,
    responses={
        400: _generic_descriptions.ERROR_400,
        403: _generic_descriptions.ERROR_403,
        404: {
            "model": ErrorResponse,
            "description": "Not Found - There exists no selection between the study and stratification level.",
        },
    },
)
@decorators.validate_if_study_is_not_locked("study_uid")
def patch_update_stratification_level_selection(
    study_uid: Annotated[str, utils.studyUID],
    study_stratification_level_uid: Annotated[str, study_stratification_level_uid_path],
    selection: Annotated[
        StudySelectionStratificationLevelEditInput,
        Body(description="Related parameters of the selection that shall be updated."),
    ],
) -> StudySelectionStratificationLevel:
    service = StudyStratificationLevelSelectionService()
    return service.patch_selection(
        study_uid=study_uid,
        study_selection_uid=study_stratification_level_uid,
        selection_update_input=selection,
    )


@router.get(
    "/studies/{study_uid}/study-stratification-levels/{study_stratification_level_uid}/audit-trail",
    dependencies=[security, rbac.STUDY_READ],
    summary="List audit trail related to definition of a specific study stratification level.",
    response_model_exclude_unset=True,
    status_code=200,
    responses={
        403: _generic_descriptions.ERROR_403,
        404: {
            "model": ErrorResponse,
            "description": "Not Found - there exists no selection of the stratification level for the study provided.",
        },
    },
)
def get_selected_stratification_level_audit_trail(
    study_uid: Annotated[str, utils.studyUID],
    study_stratification_level_uid: Annotated[str, study_stratification_level_uid_path],
) -> list[StudySelectionStratificationLevelVersion]:
    service = StudyStratificationLevelSelectionService()
    return service.get_specific_selection_audit_trail(
        study_uid=study_uid, study_selection_uid=study_stratification_level_uid
    )


@router.delete(
    "/studies/{study_uid}/study-stratification-levels/{study_stratification_level_uid}",
    dependencies=[security, rbac.STUDY_WRITE],
    summary="Delete a study stratification level",
    status_code=204,
    responses={
        403: _generic_descriptions.ERROR_403,
        204: {"description": "No Content - The selection was successfully deleted."},
        404: {
            "model": ErrorResponse,
            "description": "Not Found - there exists no selection of the stratification level and the study provided.",
        },
    },
)
@decorators.validate_if_study_is_not_locked("study_uid")
def delete_selected_stratification_level(
    study_uid: Annotated[str, utils.studyUID],
    study_stratification_level_uid: Annotated[str, study_stratification_level_uid_path],
):
    service = StudyStratificationLevelSelectionService()
    service.delete_selection(
        study_uid=study_uid, study_selection_uid=study_stratification_level_uid
    )


@router.patch(
    "/studies/{study_uid}/study-stratification-levels/{study_stratification_level_uid}/order",
    dependencies=[security, rbac.STUDY_WRITE],
    summary="Change the order of a study stratification level",
    response_model_exclude_unset=True,
    status_code=200,
    responses={
        403: _generic_descriptions.ERROR_403,
        404: {
            "model": ErrorResponse,
            "description": "Not Found - There exists no selection between the study and stratification level to reorder.",
        },
    },
)
@decorators.validate_if_study_is_not_locked("study_uid")
def patch_new_stratification_level_selection_order(
    study_uid: Annotated[str, utils.studyUID],
    study_stratification_level_uid: Annotated[str, study_stratification_level_uid_path],
    new_order_input: Annotated[
        StudySelectionStratificationLevelNewOrder,
        Body(description="New value to set for the order property of the selection"),
    ],
) -> StudySelectionStratificationLevel:
    service = StudyStratificationLevelSelectionService()
    return service.set_new_order(
        study_uid=study_uid,
        study_selection_uid=study_stratification_level_uid,
        new_order=new_order_input.new_order,
    )
