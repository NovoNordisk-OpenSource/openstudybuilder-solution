"""API endpoints for study subgroup factors and study subgroup levels"""

from typing import Annotated

from fastapi import Body, Path, Query, Request

from clinical_mdr_api.models.controlled_terminologies.ct_term import SimpleTermModel
from clinical_mdr_api.models.generic_models import ClearedDataResponseValue
from clinical_mdr_api.models.study_selections.study_subgroup import (
    StudySelectionSubgroupFactor,
    StudySelectionSubgroupFactorCreateInput,
    StudySelectionSubgroupFactorEditInput,
    StudySelectionSubgroupFactorNewOrder,
    StudySelectionSubgroupFactorVersion,
    StudySelectionSubgroupLevel,
    StudySelectionSubgroupLevelCreateInput,
    StudySelectionSubgroupLevelEditInput,
    StudySelectionSubgroupLevelNewOrder,
    StudySelectionSubgroupLevelVersion,
)
from clinical_mdr_api.models.utils import CustomPage
from clinical_mdr_api.repositories._utils import FilterOperator
from clinical_mdr_api.routers import (
    _generic_descriptions,
    decorators,
    study_router as router,
)
from clinical_mdr_api.routers.studies import utils
from clinical_mdr_api.services.studies.study_subgroup_factor_selection import (
    StudySubgroupFactorSelectionService,
)
from clinical_mdr_api.services.studies.study_subgroup_level_selection import (
    StudySubgroupLevelSelectionService,
)
from common.auth import rbac
from common.auth.dependencies import security
from common.config import settings
from common.models.error import ErrorResponse

study_subgroup_factor_uid_path = Path(
    description="The unique id of the study subgroup factor."
)
study_subgroup_level_uid_path = Path(
    description="The unique id of the study subgroup level."
)

# API Study-Subgroup-Factors endpoints


@router.post(
    "/studies/{study_uid}/study-subgroup-factors",
    dependencies=[security, rbac.STUDY_WRITE],
    summary="Creating a study subgroup factor selection based on the input data",
    response_model_exclude_unset=True,
    status_code=201,
    responses={
        400: _generic_descriptions.ERROR_400,
        403: _generic_descriptions.ERROR_403,
        404: _generic_descriptions.ERROR_404,
    },
)
@decorators.validate_if_study_is_not_locked("study_uid")
def post_new_subgroup_factor_selection_create(
    study_uid: Annotated[str, utils.studyUID],
    selection: Annotated[
        StudySelectionSubgroupFactorCreateInput,
        Body(description="Related parameters of the selection that shall be created."),
    ],
) -> StudySelectionSubgroupFactor:
    service = StudySubgroupFactorSelectionService()
    return service.make_selection(study_uid=study_uid, selection_create_input=selection)


@router.get(
    "/studies/{study_uid}/study-subgroup-factors",
    dependencies=[security, rbac.STUDY_READ],
    summary="List all study subgroup factors currently selected for the study",
    description=f"""
State before:
- Study must exist.

Business logic:
- List all study subgroup factors of the study. If a study value version is
  provided, the subgroup factors of that released or locked study version are returned.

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
            "uid=subgroup_factor_uid",
            "name",
            "short_name",
            "code",
            "description",
            "activity_instance_uid",
            "subgroup_level_name=subgroup_levels.name",
            "subgroup_level_short_name=subgroup_levels.short_name",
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
def get_all_selected_subgroup_factors(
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
) -> CustomPage[StudySelectionSubgroupFactor]:
    service = StudySubgroupFactorSelectionService()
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
    "/studies/{study_uid}/study-subgroup-factors/audit-trail",
    dependencies=[security, rbac.STUDY_READ],
    summary="List audit trail related to all study subgroup factors of the study.",
    response_model_exclude_unset=True,
    status_code=200,
    responses={
        403: _generic_descriptions.ERROR_403,
        404: _generic_descriptions.ERROR_404,
    },
)
def get_all_subgroup_factor_audit_trail(
    study_uid: Annotated[str, utils.studyUID],
) -> list[StudySelectionSubgroupFactorVersion]:
    service = StudySubgroupFactorSelectionService()
    return service.get_all_selection_audit_trail(study_uid=study_uid)


@router.get(
    "/studies/{study_uid}/study-subgroup-factors/{study_subgroup_factor_uid}",
    dependencies=[security, rbac.STUDY_READ],
    summary="Returns specific study subgroup factor",
    response_model_exclude_unset=True,
    status_code=200,
    responses={
        403: _generic_descriptions.ERROR_403,
        404: {
            "model": ErrorResponse,
            "description": "Not Found - there exists no selection of the subgroup factor for the study provided.",
        },
    },
)
def get_selected_subgroup_factor(
    study_uid: Annotated[str, utils.studyUID],
    study_subgroup_factor_uid: Annotated[str, study_subgroup_factor_uid_path],
    study_value_version: Annotated[
        str | None, _generic_descriptions.STUDY_VALUE_VERSION_QUERY
    ] = None,
) -> StudySelectionSubgroupFactor:
    service = StudySubgroupFactorSelectionService()
    return service.get_specific_selection(
        study_uid=study_uid,
        study_selection_uid=study_subgroup_factor_uid,
        study_value_version=study_value_version,
    )


@router.patch(
    "/studies/{study_uid}/study-subgroup-factors/{study_subgroup_factor_uid}",
    dependencies=[security, rbac.STUDY_WRITE],
    summary="Edit a study subgroup factor",
    description="""
State before:
- Study must exist and be in status draft.

Business logic:
- Changing the activity instance measuring the factor is rejected if the
  data response value of one of the levels of the factor would no longer be offered.

State after:
- Added new entry in the audit trail for the update of the study subgroup factor.""",
    response_model_exclude_unset=True,
    status_code=200,
    responses={
        400: _generic_descriptions.ERROR_400,
        403: _generic_descriptions.ERROR_403,
        404: {
            "model": ErrorResponse,
            "description": "Not Found - There exists no selection between the study and subgroup factor.",
        },
    },
)
@decorators.validate_if_study_is_not_locked("study_uid")
def patch_update_subgroup_factor_selection(
    study_uid: Annotated[str, utils.studyUID],
    study_subgroup_factor_uid: Annotated[str, study_subgroup_factor_uid_path],
    selection: Annotated[
        StudySelectionSubgroupFactorEditInput,
        Body(description="Related parameters of the selection that shall be updated."),
    ],
    clear_data_response_values: Annotated[
        bool,
        Query(
            description="Confirms that changing the activity instance removes the "
            "Data Response Value of the levels the new instance does not offer."
        ),
    ] = False,
) -> StudySelectionSubgroupFactor:
    service = StudySubgroupFactorSelectionService()
    return service.patch_selection(
        study_uid=study_uid,
        study_selection_uid=study_subgroup_factor_uid,
        selection_update_input=selection,
        clear_data_response_values=clear_data_response_values,
    )


@router.get(
    "/studies/{study_uid}/study-subgroup-factors/{study_subgroup_factor_uid}/data-response-values",
    dependencies=[security, rbac.STUDY_READ],
    summary="Return the terms selectable as Data Response Value by a Study Subgroup Level of the Study Subgroup Factor.",
    description="""
State before:
 - Study and study subgroup factor must exist.

Business logic:
 - Returns the terms of the activity items of the activity instance linked to the study subgroup factor, restricted to the valid codelists for items of the activity item class.
 - Returns an empty list when the study subgroup factor has no activity instance.

State after:
 - No change.

Possible errors:
 - Invalid study-uid or study-subgroup-factor-uid.
""",
    response_model_exclude_unset=True,
    status_code=200,
    responses={
        403: _generic_descriptions.ERROR_403,
        404: _generic_descriptions.ERROR_404,
    },
)
def get_study_subgroup_factor_data_response_values(
    study_uid: Annotated[str, utils.studyUID],
    study_subgroup_factor_uid: Annotated[str, study_subgroup_factor_uid_path],
) -> list[SimpleTermModel]:
    return StudySubgroupFactorSelectionService().get_data_response_values(
        study_uid=study_uid, study_selection_uid=study_subgroup_factor_uid
    )


@router.get(
    "/studies/{study_uid}/study-subgroup-factors/{study_subgroup_factor_uid}/data-response-value-conflicts",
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
def get_study_subgroup_factor_data_response_value_conflicts(
    study_uid: Annotated[str, utils.studyUID],
    study_subgroup_factor_uid: Annotated[str, study_subgroup_factor_uid_path],
    activity_instance_uid: Annotated[
        str | None,
        Query(description="UID of the new activity instance, if any."),
    ] = None,
) -> list[ClearedDataResponseValue]:
    return StudySubgroupFactorSelectionService().get_data_response_value_conflicts(
        study_uid=study_uid,
        study_selection_uid=study_subgroup_factor_uid,
        activity_instance_uid=activity_instance_uid,
    )


@router.get(
    "/studies/{study_uid}/study-subgroup-factors/{study_subgroup_factor_uid}/audit-trail",
    dependencies=[security, rbac.STUDY_READ],
    summary="List audit trail related to definition of a specific study subgroup factor.",
    response_model_exclude_unset=True,
    status_code=200,
    responses={
        403: _generic_descriptions.ERROR_403,
        404: {
            "model": ErrorResponse,
            "description": "Not Found - there exists no selection of the subgroup factor for the study provided.",
        },
    },
)
def get_selected_subgroup_factor_audit_trail(
    study_uid: Annotated[str, utils.studyUID],
    study_subgroup_factor_uid: Annotated[str, study_subgroup_factor_uid_path],
) -> list[StudySelectionSubgroupFactorVersion]:
    service = StudySubgroupFactorSelectionService()
    return service.get_specific_selection_audit_trail(
        study_uid=study_uid, study_selection_uid=study_subgroup_factor_uid
    )


@router.delete(
    "/studies/{study_uid}/study-subgroup-factors/{study_subgroup_factor_uid}",
    dependencies=[security, rbac.STUDY_WRITE],
    summary="Delete a study subgroup factor",
    description="""
Business logic:
- A study subgroup factor that still has study subgroup levels cannot be deleted.""",
    status_code=204,
    responses={
        400: _generic_descriptions.ERROR_400,
        403: _generic_descriptions.ERROR_403,
        204: {"description": "No Content - The selection was successfully deleted."},
        404: {
            "model": ErrorResponse,
            "description": "Not Found - there exists no selection of the subgroup factor and the study provided.",
        },
    },
)
@decorators.validate_if_study_is_not_locked("study_uid")
def delete_selected_subgroup_factor(
    study_uid: Annotated[str, utils.studyUID],
    study_subgroup_factor_uid: Annotated[str, study_subgroup_factor_uid_path],
):
    service = StudySubgroupFactorSelectionService()
    service.delete_selection(
        study_uid=study_uid, study_selection_uid=study_subgroup_factor_uid
    )


@router.patch(
    "/studies/{study_uid}/study-subgroup-factors/{study_subgroup_factor_uid}/order",
    dependencies=[security, rbac.STUDY_WRITE],
    summary="Change the order of a study subgroup factor",
    response_model_exclude_unset=True,
    status_code=200,
    responses={
        403: _generic_descriptions.ERROR_403,
        404: {
            "model": ErrorResponse,
            "description": "Not Found - There exists no selection between the study and subgroup factor to reorder.",
        },
    },
)
@decorators.validate_if_study_is_not_locked("study_uid")
def patch_new_subgroup_factor_selection_order(
    study_uid: Annotated[str, utils.studyUID],
    study_subgroup_factor_uid: Annotated[str, study_subgroup_factor_uid_path],
    new_order_input: Annotated[
        StudySelectionSubgroupFactorNewOrder,
        Body(description="New value to set for the order property of the selection"),
    ],
) -> StudySelectionSubgroupFactor:
    service = StudySubgroupFactorSelectionService()
    return service.set_new_order(
        study_uid=study_uid,
        study_selection_uid=study_subgroup_factor_uid,
        new_order=new_order_input.new_order,
    )


# API Study-Subgroup-Levels endpoints


@router.post(
    "/studies/{study_uid}/study-subgroup-levels",
    dependencies=[security, rbac.STUDY_WRITE],
    summary="Creating a study subgroup level selection based on the input data",
    description="""
Business logic:
- A level may belong to a study subgroup factor.
- A data response value requires a subgroup factor, and must be one of the terms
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
def post_new_subgroup_level_selection_create(
    study_uid: Annotated[str, utils.studyUID],
    selection: Annotated[
        StudySelectionSubgroupLevelCreateInput,
        Body(description="Related parameters of the selection that shall be created."),
    ],
) -> StudySelectionSubgroupLevel:
    service = StudySubgroupLevelSelectionService()
    return service.make_selection(study_uid=study_uid, selection_create_input=selection)


@router.get(
    "/studies/{study_uid}/study-subgroup-levels",
    dependencies=[security, rbac.STUDY_READ],
    summary="List all study subgroup levels currently selected for the study",
    description=f"""
State before:
- Study must exist.

Business logic:
- List all study subgroup levels of the study, optionally of a given subgroup factor.
  If a study value version is provided, the subgroup levels of that released or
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
            "uid=subgroup_level_uid",
            "name",
            "short_name",
            "code",
            "description",
            "subgroup_factor_uid",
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
def get_all_selected_subgroup_levels(
    request: Request,  # request is actually required by the allow_exports decorator
    study_uid: Annotated[str, utils.studyUID],
    sort_by: _generic_descriptions.SORT_BY_QUERY = None,
    page_number: _generic_descriptions.PAGE_NUMBER_QUERY = settings.default_page_number,
    page_size: _generic_descriptions.PAGE_SIZE_QUERY = settings.default_page_size,
    filters: _generic_descriptions.FILTERS_QUERY = None,
    operator: _generic_descriptions.FILTER_OPERATOR_QUERY = settings.default_filter_operator,
    total_count: _generic_descriptions.TOTAL_COUNT_QUERY = False,
    subgroup_factor_uid: Annotated[
        str | None,
        Query(
            description="The unique id of the study subgroup factor for which the study subgroup levels should be returned",
        ),
    ] = None,
    study_value_version: Annotated[
        str | None, _generic_descriptions.STUDY_VALUE_VERSION_QUERY
    ] = None,
) -> CustomPage[StudySelectionSubgroupLevel]:
    service = StudySubgroupLevelSelectionService()
    all_selections = service.get_all_selection(
        study_uid=study_uid,
        sort_by=sort_by,
        page_number=page_number,
        page_size=page_size,
        filter_by=filters,
        filter_operator=FilterOperator.from_str(operator),
        total_count=total_count,
        subgroup_factor_uid=subgroup_factor_uid,
        study_value_version=study_value_version,
    )
    return CustomPage(
        items=all_selections.items,
        total=all_selections.total,
        page=page_number,
        size=page_size,
    )


@router.get(
    "/studies/{study_uid}/study-subgroup-levels/audit-trail",
    dependencies=[security, rbac.STUDY_READ],
    summary="List audit trail related to all study subgroup levels of the study.",
    response_model_exclude_unset=True,
    status_code=200,
    responses={
        403: _generic_descriptions.ERROR_403,
        404: _generic_descriptions.ERROR_404,
    },
)
def get_all_subgroup_level_audit_trail(
    study_uid: Annotated[str, utils.studyUID],
) -> list[StudySelectionSubgroupLevelVersion]:
    service = StudySubgroupLevelSelectionService()
    return service.get_all_selection_audit_trail(study_uid=study_uid)


@router.get(
    "/studies/{study_uid}/study-subgroup-levels/{study_subgroup_level_uid}",
    dependencies=[security, rbac.STUDY_READ],
    summary="Returns specific study subgroup level",
    response_model_exclude_unset=True,
    status_code=200,
    responses={
        403: _generic_descriptions.ERROR_403,
        404: {
            "model": ErrorResponse,
            "description": "Not Found - there exists no selection of the subgroup level for the study provided.",
        },
    },
)
def get_selected_subgroup_level(
    study_uid: Annotated[str, utils.studyUID],
    study_subgroup_level_uid: Annotated[str, study_subgroup_level_uid_path],
    study_value_version: Annotated[
        str | None, _generic_descriptions.STUDY_VALUE_VERSION_QUERY
    ] = None,
) -> StudySelectionSubgroupLevel:
    service = StudySubgroupLevelSelectionService()
    return service.get_specific_selection(
        study_uid=study_uid,
        study_selection_uid=study_subgroup_level_uid,
        study_value_version=study_value_version,
    )


@router.patch(
    "/studies/{study_uid}/study-subgroup-levels/{study_subgroup_level_uid}",
    dependencies=[security, rbac.STUDY_WRITE],
    summary="Edit a study subgroup level",
    description="""
State before:
- Study must exist and be in status draft.

State after:
- Added new entry in the audit trail for the update of the study subgroup level.""",
    response_model_exclude_unset=True,
    status_code=200,
    responses={
        400: _generic_descriptions.ERROR_400,
        403: _generic_descriptions.ERROR_403,
        404: {
            "model": ErrorResponse,
            "description": "Not Found - There exists no selection between the study and subgroup level.",
        },
    },
)
@decorators.validate_if_study_is_not_locked("study_uid")
def patch_update_subgroup_level_selection(
    study_uid: Annotated[str, utils.studyUID],
    study_subgroup_level_uid: Annotated[str, study_subgroup_level_uid_path],
    selection: Annotated[
        StudySelectionSubgroupLevelEditInput,
        Body(description="Related parameters of the selection that shall be updated."),
    ],
) -> StudySelectionSubgroupLevel:
    service = StudySubgroupLevelSelectionService()
    return service.patch_selection(
        study_uid=study_uid,
        study_selection_uid=study_subgroup_level_uid,
        selection_update_input=selection,
    )


@router.get(
    "/studies/{study_uid}/study-subgroup-levels/{study_subgroup_level_uid}/audit-trail",
    dependencies=[security, rbac.STUDY_READ],
    summary="List audit trail related to definition of a specific study subgroup level.",
    response_model_exclude_unset=True,
    status_code=200,
    responses={
        403: _generic_descriptions.ERROR_403,
        404: {
            "model": ErrorResponse,
            "description": "Not Found - there exists no selection of the subgroup level for the study provided.",
        },
    },
)
def get_selected_subgroup_level_audit_trail(
    study_uid: Annotated[str, utils.studyUID],
    study_subgroup_level_uid: Annotated[str, study_subgroup_level_uid_path],
) -> list[StudySelectionSubgroupLevelVersion]:
    service = StudySubgroupLevelSelectionService()
    return service.get_specific_selection_audit_trail(
        study_uid=study_uid, study_selection_uid=study_subgroup_level_uid
    )


@router.delete(
    "/studies/{study_uid}/study-subgroup-levels/{study_subgroup_level_uid}",
    dependencies=[security, rbac.STUDY_WRITE],
    summary="Delete a study subgroup level",
    status_code=204,
    responses={
        403: _generic_descriptions.ERROR_403,
        204: {"description": "No Content - The selection was successfully deleted."},
        404: {
            "model": ErrorResponse,
            "description": "Not Found - there exists no selection of the subgroup level and the study provided.",
        },
    },
)
@decorators.validate_if_study_is_not_locked("study_uid")
def delete_selected_subgroup_level(
    study_uid: Annotated[str, utils.studyUID],
    study_subgroup_level_uid: Annotated[str, study_subgroup_level_uid_path],
):
    service = StudySubgroupLevelSelectionService()
    service.delete_selection(
        study_uid=study_uid, study_selection_uid=study_subgroup_level_uid
    )


@router.patch(
    "/studies/{study_uid}/study-subgroup-levels/{study_subgroup_level_uid}/order",
    dependencies=[security, rbac.STUDY_WRITE],
    summary="Change the order of a study subgroup level",
    response_model_exclude_unset=True,
    status_code=200,
    responses={
        403: _generic_descriptions.ERROR_403,
        404: {
            "model": ErrorResponse,
            "description": "Not Found - There exists no selection between the study and subgroup level to reorder.",
        },
    },
)
@decorators.validate_if_study_is_not_locked("study_uid")
def patch_new_subgroup_level_selection_order(
    study_uid: Annotated[str, utils.studyUID],
    study_subgroup_level_uid: Annotated[str, study_subgroup_level_uid_path],
    new_order_input: Annotated[
        StudySelectionSubgroupLevelNewOrder,
        Body(description="New value to set for the order property of the selection"),
    ],
) -> StudySelectionSubgroupLevel:
    service = StudySubgroupLevelSelectionService()
    return service.set_new_order(
        study_uid=study_uid,
        study_selection_uid=study_subgroup_level_uid,
        new_order=new_order_input.new_order,
    )
