"""Sponsor Model import router"""

from typing import Annotated, BinaryIO

from fastapi import APIRouter, BackgroundTasks, File, Form, UploadFile
from pydantic import TypeAdapter, ValidationError as PydanticValidationError

from clinical_mdr_api.models.jobs.job import JobResponse
from clinical_mdr_api.models.standard_data_models.sponsor_model_import import (
    SponsorModelImportAnalysis,
    SponsorModelImportInfo,
    SponsorModelImportNewField,
)
from clinical_mdr_api.routers import _generic_descriptions
from clinical_mdr_api.services.standard_data_models.sponsor_model_import import (
    SponsorModelImportService,
)
from common.auth import rbac
from common.auth.dependencies import security
from common.config import settings
from common.exceptions import ValidationException
from common.models.error import ErrorResponse

# Prefixed with "/standards/sponsor-models/imports"
router = APIRouter()

_NEW_FIELDS_ADAPTER = TypeAdapter(list[SponsorModelImportNewField])

MODEL_INFO_DESCRIPTION = (
    "JSON object with the model info: `ig_uid` (default `SDTMIG`), `ig_version_number`, "
    "`sponsor_model_version_number`, `library_name` (default the sponsor library) and "
    "optionally `name_qualifier`. Other keys are rejected."
)
NEW_FIELDS_DESCRIPTION = (
    "JSON array defining the schema fields for CSV columns the latest schema does not "
    "declare; each item has `entity`, `source_field`, `api_field`, `type` and optionally "
    "`default`, `column_title`, `default_visible`, `order`."
)
DATASETS_FILE_DESCRIPTION = "CSV file with the datasets (the layout of `ReferenceTables.csv`), UTF-8, comma delimited."
VARIABLES_FILE_DESCRIPTION = (
    "CSV file with the dataset variables (the layout of `ReferenceColumns.csv`), "
    "UTF-8, comma delimited."
)


def _read_csv_upload(upload: UploadFile, description: str) -> bytes:
    max_bytes = settings.sponsor_model_import_max_file_bytes
    stream: BinaryIO = upload.file
    content = stream.read(max_bytes + 1)
    ValidationException.raise_if(
        len(content) > max_bytes,
        msg=f"The {description} file is larger than the allowed {max_bytes} bytes.",
    )
    return content


def _parse_model_info(raw: str) -> SponsorModelImportInfo:
    try:
        return SponsorModelImportInfo.model_validate_json(raw)
    except PydanticValidationError as exc:
        raise ValidationException(
            msg=f"Invalid model_info: {_first_error(exc)}"
        ) from exc


def _parse_new_fields(raw: str | None) -> list[SponsorModelImportNewField]:
    if not raw:
        return []
    try:
        return _NEW_FIELDS_ADAPTER.validate_json(raw)
    except PydanticValidationError as exc:
        raise ValidationException(
            msg=f"Invalid new_fields: {_first_error(exc)}"
        ) from exc


def _first_error(exc: PydanticValidationError) -> str:
    error = exc.errors()[0]
    location = ".".join(str(part) for part in error["loc"])
    return f"{location}: {error['msg']}" if location else error["msg"]


@router.post(
    "/analysis",
    dependencies=[security, rbac.LIBRARY_IMPORT_WRITE],
    summary="Analyse the files of a new sponsor model version without importing them",
    description="""
Requires the `Library.Import` role.

Reads nothing into the database. Maps the two CSV files the way the `import_sponsor_data` script does,
and reports what an import would do.

Business logic:
- The columns of both files are checked against the latest sponsor model schema version of the library.
  Columns it does not declare are listed in `undeclared_columns` with a suggested definition; give a
  definition for each in `new_fields` and a new schema version containing them is published by the import.
- The files are compared with the previous version of the model (same Implementation Guide version,
  name qualifier and library, highest version number below this one) and the new, changed, removed and
  reordered datasets and variables are returned.
- `errors` block the import, `warnings` do not. `can_commit` is true when there are no errors and every
  undeclared column is defined.

Send the returned `analysis_fingerprint` with the import.
    """,
    status_code=200,
    responses={
        403: _generic_descriptions.ERROR_403,
        400: {
            "model": ErrorResponse,
            "description": "Validation - The model info or the definitions are malformed, or a file is too large.",
        },
    },
)
def analyze_sponsor_model_import(
    model_info: Annotated[str, Form(description=MODEL_INFO_DESCRIPTION)],
    datasets_file: Annotated[UploadFile, File(description=DATASETS_FILE_DESCRIPTION)],
    variables_file: Annotated[UploadFile, File(description=VARIABLES_FILE_DESCRIPTION)],
    new_fields: Annotated[str | None, Form(description=NEW_FIELDS_DESCRIPTION)] = None,
) -> SponsorModelImportAnalysis:
    return SponsorModelImportService().analyze(
        info=_parse_model_info(model_info),
        datasets_csv=_read_csv_upload(datasets_file, "datasets"),
        variables_csv=_read_csv_upload(variables_file, "variables"),
        new_fields=_parse_new_fields(new_fields),
    )


@router.post(
    "",
    dependencies=[security, rbac.LIBRARY_IMPORT_WRITE],
    summary="Import a new sponsor model version from CSV files",
    description="""
Requires the `Library.Import` role.

Starts a background job and returns it; poll `GET /jobs/{uid}` for the outcome.

The files are analysed again first, so the request is refused (400) when the analysis has errors or an
undeclared column has no definition in `new_fields`, and (409) when `analysis_fingerprint` is not the one
of the current analysis.

The job does everything in a single transaction, so it either completes in full or leaves nothing behind:
- publishes the next schema version when `new_fields` were given;
- creates the sponsor model (named after the model info), following that schema version;
- creates its datasets, and the Domain terms (codelist C66734) of the datasets that are not basic standard
  and have none yet;
- creates its dataset variables, referencing the codelists and terms their CSV rows name.

The job response holds the model name, the schema version used and the counts.
    """,
    status_code=202,
    responses={
        202: {
            "description": "Accepted - the import job was started. Poll GET /jobs/{uid} for status and result."
        },
        403: _generic_descriptions.ERROR_403,
        400: {
            "model": ErrorResponse,
            "description": "BusinessLogicException - Reasons include e.g.: \n"
            "- The analysis has errors.\n"
            "- A CSV column is not declared in the schema and has no definition.\n"
            "- The model info or the definitions are malformed.",
        },
        409: {
            "model": ErrorResponse,
            "description": "Conflict - The analysis is stale, e.g. the files or the published schemas changed since it was made.",
        },
    },
)
def start_sponsor_model_import(
    background_tasks: BackgroundTasks,
    model_info: Annotated[str, Form(description=MODEL_INFO_DESCRIPTION)],
    datasets_file: Annotated[UploadFile, File(description=DATASETS_FILE_DESCRIPTION)],
    variables_file: Annotated[UploadFile, File(description=VARIABLES_FILE_DESCRIPTION)],
    analysis_fingerprint: Annotated[
        str,
        Form(
            description="The `analysis_fingerprint` of the analysis the user approved."
        ),
    ],
    new_fields: Annotated[str | None, Form(description=NEW_FIELDS_DESCRIPTION)] = None,
) -> JobResponse:
    # The files are read here: the UploadFile must not outlive the request.
    return SponsorModelImportService().start_import(
        info=_parse_model_info(model_info),
        datasets_csv=_read_csv_upload(datasets_file, "datasets"),
        variables_csv=_read_csv_upload(variables_file, "variables"),
        new_fields=_parse_new_fields(new_fields),
        analysis_fingerprint=analysis_fingerprint,
        background_tasks=background_tasks,
    )
