from typing import Annotated

from pydantic import Field

from clinical_mdr_api.models.utils import BaseModel


class ClearedDataResponseValue(BaseModel):
    """A Data Response Value removed because the updated Activity Instance no
    longer offers it."""

    selection_uid: Annotated[str, Field(description="UID of the Level or Cohort.")]
    selection_name: Annotated[
        str | None,
        Field(
            description="Name of the Level or Cohort.",
            json_schema_extra={"nullable": True},
        ),
    ] = None
    data_response_value_name: Annotated[
        str | None,
        Field(
            description="Name of the removed Data Response Value.",
            json_schema_extra={"nullable": True},
        ),
    ] = None


class SimpleNameModel(BaseModel):
    uid: Annotated[str, Field()]
    name: Annotated[str | None, Field(json_schema_extra={"nullable": True})] = None
    name_sentence_case: Annotated[
        str | None, Field(json_schema_extra={"nullable": True})
    ] = None
