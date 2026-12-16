from typing import Annotated

from pydantic import ConfigDict, Field

from clinical_mdr_api.models.utils import BaseModel
from common.config import settings

_NAME_PATTERN = r"^[A-Za-z0-9._-]+$"


class SponsorModelImportInfo(BaseModel):
    """The values of `model_info.json` that identify the sponsor model to import."""

    model_config = ConfigDict(extra="forbid")

    ig_uid: Annotated[
        str,
        Field(
            description="Uid of the Implementation Guide the model is based on.",
            pattern=_NAME_PATTERN,
            max_length=100,
        ),
    ] = "SDTMIG"
    ig_version_number: Annotated[
        str,
        Field(
            description="Version of the Implementation Guide, e.g. '3.3'.",
            pattern=_NAME_PATTERN,
            max_length=100,
        ),
    ]
    sponsor_model_version_number: Annotated[
        str,
        Field(
            description="Version number of the sponsor model (an integer, e.g. '4' for NN04).",
            pattern=r"^[0-9]{1,6}$",
        ),
    ]
    library_name: Annotated[
        str,
        Field(
            description="Library the sponsor model, its datasets and variables belong to.",
            pattern=_NAME_PATTERN,
            max_length=100,
        ),
    ] = settings.sponsor_library_name
    name_qualifier: Annotated[
        str | None,
        Field(
            description="Optional qualifier that is part of the generated model name.",
            pattern=_NAME_PATTERN,
            max_length=100,
            json_schema_extra={"nullable": True},
        ),
    ] = None


class SponsorModelImportNewField(BaseModel):
    """Definition of a schema field for a CSV column the latest schema does not declare."""

    model_config = ConfigDict(extra="forbid")

    entity: Annotated[
        str,
        Field(description="`dataset` or `dataset_variable`.", max_length=50),
    ]
    source_field: Annotated[
        str,
        Field(
            description="Header of the CSV column, exactly as it appears in the file.",
            min_length=1,
            max_length=200,
        ),
    ]
    ignore: Annotated[
        bool,
        Field(
            description="Do not import this column at all. It is then listed in the "
            "schema's `ignored` list and the other options are not used."
        ),
    ] = False
    api_field: Annotated[
        str,
        Field(
            description="Name of the field in the API; snake_case and unique in the entity. "
            "Not used when the column is ignored.",
            max_length=100,
        ),
    ] = ""
    type: Annotated[
        str,
        Field(
            description="One of `string`, `boolean`, `reverse_boolean`, `integer`, "
            "`date` (YYYY-MM-DD), `list_space_separated`, `list_comma_separated`.",
            max_length=50,
        ),
    ] = "string"
    default: Annotated[
        str | int | bool | None,
        Field(
            description="Value used when the cell is empty (a date as YYYY-MM-DD). "
            "Not allowed for list types.",
            json_schema_extra={"nullable": True},
        ),
    ] = None
    column_title: Annotated[
        str | None,
        Field(
            description="Translation key for the column title in the UI; when it has no "
            "translation the humanized field name is shown.",
            max_length=200,
            json_schema_extra={"nullable": True},
        ),
    ] = None
    default_visible: Annotated[
        bool, Field(description="Whether the column is shown by default.")
    ] = False
    order: Annotated[
        int | None,
        Field(
            description="Display order of the column; defaults to after the last one.",
            ge=0,
            json_schema_extra={"nullable": True},
        ),
    ] = None


class SponsorModelImportIssue(BaseModel):
    code: Annotated[str, Field(description="Machine readable kind of the issue.")]
    severity: Annotated[str, Field(description="`error` or `warning`.")]
    message: str
    entity: Annotated[
        str | None,
        Field(
            description="`dataset` or `dataset_variable` when tied to one of the files.",
            json_schema_extra={"nullable": True},
        ),
    ] = None
    row: Annotated[
        int | None,
        Field(
            description="Line number in the CSV file (the header is line 1).",
            json_schema_extra={"nullable": True},
        ),
    ] = None
    column: Annotated[str | None, Field(json_schema_extra={"nullable": True})] = None


class SponsorModelImportUndeclaredColumn(BaseModel):
    entity: str
    header: str
    default_api_field: str
    suggested_type: str
    samples: list[str]


class SponsorModelImportIgnoredColumn(BaseModel):
    entity: str
    header: str


class SponsorModelImportFieldChange(BaseModel):
    field: str
    old: Annotated[str | None, Field(json_schema_extra={"nullable": True})] = None
    new: Annotated[str | None, Field(json_schema_extra={"nullable": True})] = None


class SponsorModelImportDiffItem(BaseModel):
    key: Annotated[
        list[str],
        Field(
            description="`[dataset_uid]` for datasets, `[dataset_uid, dataset_variable_uid]` for variables."
        ),
    ]
    label: Annotated[str | None, Field(json_schema_extra={"nullable": True})] = None
    changes: Annotated[
        list[SponsorModelImportFieldChange],
        Field(description="Only filled for changed and reordered items."),
    ] = Field(default_factory=list)


class SponsorModelImportEntityDiff(BaseModel):
    new_count: int
    changed_count: int
    removed_count: int
    reordered_count: int
    unchanged_count: int
    new_items: list[SponsorModelImportDiffItem]
    changed_items: list[SponsorModelImportDiffItem]
    removed_items: list[SponsorModelImportDiffItem]
    reordered_items: list[SponsorModelImportDiffItem]
    added_fields: Annotated[
        list[str],
        Field(description="Fields the new version has and the previous one lacked."),
    ]
    removed_fields: Annotated[
        list[str],
        Field(description="Fields the previous version had and the new one lacks."),
    ]


class SponsorModelImportDiff(BaseModel):
    previous_model_name: Annotated[
        str | None,
        Field(
            description="Null when this is the first version for the Implementation Guide version.",
            json_schema_extra={"nullable": True},
        ),
    ] = None
    previous_version_number: Annotated[
        int | None, Field(json_schema_extra={"nullable": True})
    ] = None
    datasets: SponsorModelImportEntityDiff
    dataset_variables: SponsorModelImportEntityDiff


class SponsorModelImportAnalysis(BaseModel):
    sponsor_model_name: Annotated[
        str, Field(description="Name the imported model will get.")
    ]
    model_exists: Annotated[
        bool, Field(description="A model with that name exists; blocks the import.")
    ]
    library_name: str
    latest_schema_version: Annotated[
        int | None,
        Field(
            description="Highest schema version published for the library; the CSV columns are checked against it.",
            json_schema_extra={"nullable": True},
        ),
    ] = None
    target_schema_version: Annotated[
        int | None,
        Field(
            description="Schema version the imported model will follow.",
            json_schema_extra={"nullable": True},
        ),
    ] = None
    creates_new_schema_version: Annotated[
        bool,
        Field(description="Whether the import publishes a new schema version."),
    ] = False
    dataset_count: int = 0
    variable_count: int = 0
    domain_terms_to_create: Annotated[
        int,
        Field(
            description="Domain terms (codelist C66734) created for non-basic datasets."
        ),
    ] = 0
    domain_terms_existing: int = 0
    errors: list[SponsorModelImportIssue]
    warnings: list[SponsorModelImportIssue]
    undeclared_columns: list[SponsorModelImportUndeclaredColumn]
    ignored_columns: Annotated[
        list[SponsorModelImportIgnoredColumn],
        Field(
            description="Columns of the files that are not imported: the ones the schema "
            "ignores plus the ones the user chose to ignore."
        ),
    ]
    uncovered_columns: Annotated[
        list[SponsorModelImportUndeclaredColumn],
        Field(
            description="Undeclared columns that still need a definition in `new_fields`."
        ),
    ]
    diff: Annotated[
        SponsorModelImportDiff | None, Field(json_schema_extra={"nullable": True})
    ] = None
    can_commit: Annotated[
        bool,
        Field(
            description="True when there are no errors and every undeclared column is defined."
        ),
    ]
    analysis_fingerprint: Annotated[
        str | None,
        Field(
            description="Send back with the import to prove the analysed inputs are the imported ones.",
            json_schema_extra={"nullable": True},
        ),
    ] = None


class SponsorModelImportResult(BaseModel):
    """The `response` of the finished import job."""

    sponsor_model_name: str
    schema_version: int
    created_schema_version: bool
    dataset_count: int
    variable_count: int
    domain_terms_created: int
    warning_count: int
    warnings: Annotated[list[str], Field(description="The first warnings, as text.")]
