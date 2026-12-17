"""CTCatalogue router."""

from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Body, Query

from clinical_mdr_api.models.controlled_terminologies.ct_catalogue import (
    CTCatalogue,
    CTCatalogueChanges,
    CTCatalogueCreateInput,
)
from clinical_mdr_api.routers import _generic_descriptions
from clinical_mdr_api.services.controlled_terminologies.ct_catalogue import (
    CTCatalogueService,
)
from common.auth import rbac
from common.auth.dependencies import security
from common.models.error import ErrorResponse
from common.models.iso_dates import ISO_8601_DATETIME

# Prefixed with "/ct"
router = APIRouter()


@router.get(
    "/catalogues",
    dependencies=[security, rbac.LIBRARY_READ],
    summary="Returns all controlled terminology catalogues.",
    status_code=200,
    responses={
        403: _generic_descriptions.ERROR_403,
        404: _generic_descriptions.ERROR_404,
    },
)
def get_catalogues(
    library_name: Annotated[
        str | None,
        Query(
            description="If specified, only catalogues from given library are returned."
        ),
    ] = None,
) -> list[CTCatalogue]:
    ct_catalogue_service = CTCatalogueService()
    return ct_catalogue_service.get_all_ct_catalogues(library_name=library_name)


@router.get(
    "/catalogues/changes",
    dependencies=[security, rbac.LIBRARY_READ],
    summary="List changes between codelists and terms in CT Catalogues.",
    status_code=200,
    responses={
        403: _generic_descriptions.ERROR_403,
        404: _generic_descriptions.ERROR_404,
    },
)
def get_catalogues_changes(
    comparison_type: Annotated[
        str,
        Query(
            description="The type of the comparison.\nValid types are `attributes` or `sponsor`",
            openapi_examples={
                "attributes": {"value": "attributes"},
                "sponsor": {"value": "sponsor"},
            },
        ),
    ],
    start_datetime: Annotated[
        datetime,
        ISO_8601_DATETIME,
        Query(
            description="The start datetime to perform comparison (ISO 8601 format with UTC offset)",
            openapi_examples={
                "2023-03-26T00:00:00+00:00": {"value": "2023-03-26T00:00:00+00:00"}
            },
        ),
    ],
    library_name: Annotated[
        str | None,
        Query(
            description="If specified, only codelists and terms from given library_name are compared."
        ),
    ] = None,
    catalogue_name: Annotated[
        str | None,
        Query(
            description="If specified, only codelists and terms from given catalogue_name are compared."
        ),
    ] = None,
    end_datetime: Annotated[
        datetime | None,
        ISO_8601_DATETIME,
        Query(
            description="The end datetime to perform comparison (ISO 8601 format with UTC offset).\nIf it is not passed, then the current datetime is assigned.",
            openapi_examples={
                "2023-03-27T00:00:00+00:00": {"value": "2023-03-27T00:00:00+00:00"}
            },
        ),
    ] = None,
) -> CTCatalogueChanges:
    if end_datetime is None:
        end_datetime = datetime.now(UTC)
    ct_catalogue_service = CTCatalogueService()
    return ct_catalogue_service.get_ct_catalogues_changes(
        library_name=library_name,
        catalogue_name=catalogue_name,
        comparison_type=comparison_type,
        start_datetime=start_datetime,
        end_datetime=end_datetime,
    )


@router.post(
    "/catalogues",
    dependencies=[security, rbac.LIBRARY_WRITE],
    summary="Creates a new controlled terminology catalogue.",
    description="""The following nodes are created
* CTCatalogue

The catalogue is attached to the given library, which must be editable.""",
    status_code=201,
    responses={
        403: _generic_descriptions.ERROR_403,
        201: {"description": "Created - The catalogue was successfully created."},
        400: {
            "model": ErrorResponse,
            "description": "Forbidden - Reasons include e.g.: \n- The library doesn't exist.\n- The library doesn't allow to add new items.\n",
        },
        409: _generic_descriptions.ERROR_409,
    },
)
def create(
    catalogue_input: Annotated[
        CTCatalogueCreateInput,
        Body(description="Properties to create a CTCatalogue."),
    ],
) -> CTCatalogue:
    ct_catalogue_service = CTCatalogueService()
    return ct_catalogue_service.create(catalogue_input)
