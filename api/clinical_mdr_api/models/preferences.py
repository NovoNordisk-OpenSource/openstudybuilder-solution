from typing import Annotated, Any, Literal

from pydantic import Field, StrictBool, field_validator
from pydantic_core import PydanticCustomError

from clinical_mdr_api.models.utils import BaseModel, PatchInputModel
from common.config import settings


class PreferenceMetadata(BaseModel):
    type: Annotated[str, Field()]
    label: Annotated[str, Field()]
    description: Annotated[str, Field()]
    min: Annotated[int | None, Field(json_schema_extra={"nullable": True})] = None
    max: Annotated[int | None, Field(json_schema_extra={"nullable": True})] = None
    default: Annotated[int | bool | str, Field()]
    allowed_values: Annotated[
        list[str] | None, Field(json_schema_extra={"nullable": True})
    ] = None


class PreferencesResponse(BaseModel):
    preferences: Annotated[dict[str, int | bool | str], Field()]
    metadata: Annotated[dict[str, PreferenceMetadata], Field()]


class UserPreferencesResponse(BaseModel):
    preferences: Annotated[dict[str, int | bool | str], Field()]
    overrides: Annotated[dict[str, Any], Field()]
    metadata: Annotated[dict[str, PreferenceMetadata], Field()]


class PreferencesFields(PatchInputModel):
    language: Annotated[
        str | None,
        Field(description="One of the languages configured in SUPPORTED_LANGUAGES"),
    ] = None
    theme: Annotated[str | None, Field()] = None
    rows_per_page: Annotated[int | None, Field(ge=5, le=100)] = None
    sidebar_visible: Annotated[StrictBool | None, Field()] = None
    sidebar_auto_minimize: Annotated[StrictBool | None, Field()] = None
    default_search_mode: Annotated[
        Literal["contains", "word", "fulltext", "semantic"] | None, Field()
    ] = None
    semantic_search_max_results: Annotated[int | None, Field(ge=1, le=500)] = None
    fulltext_search_max_results: Annotated[int | None, Field(ge=1, le=1000)] = None

    @field_validator("language")
    @classmethod
    def validate_language(cls, value: str | None) -> str | None:
        supported = settings.supported_languages
        if value is not None and value not in supported:
            # Same error code as the former Literal type, so clients keep
            # rendering their translated "must be one of" message.
            raise PydanticCustomError(
                "literal_error",
                "Input should be {expected}",
                {"expected": ", ".join(repr(language) for language in supported)},
            )
        return value


class GlobalPreferencesPatchInput(PreferencesFields):
    pass


class UserPreferencesPatchInput(PreferencesFields):
    pass
