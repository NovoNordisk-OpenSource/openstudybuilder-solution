from datetime import datetime
from typing import Annotated, Self

from pydantic import Field

from clinical_mdr_api.descriptions.general import CHANGES_FIELD_DESC
from clinical_mdr_api.domains.controlled_terminologies.ct_term_attributes import (
    CTTermAttributesAR,
)
from clinical_mdr_api.models.libraries.library import Library
from clinical_mdr_api.models.table_schema import (
    FilterKind,
    SearchRole,
    table_field,
)
from clinical_mdr_api.models.utils import BaseModel


class CTTermAttributes(BaseModel):
    @classmethod
    def from_ct_term_ar(cls, ct_term_attributes_ar: CTTermAttributesAR) -> Self:
        return cls(
            term_uid=ct_term_attributes_ar.uid,
            catalogue_names=ct_term_attributes_ar.ct_term_vo.catalogue_names,
            concept_id=ct_term_attributes_ar.ct_term_vo.concept_id,
            nci_preferred_name=ct_term_attributes_ar.ct_term_vo.preferred_term,
            definition=ct_term_attributes_ar.ct_term_vo.definition,
            synonyms=ct_term_attributes_ar.ct_term_vo.synonyms,
            algorithm=ct_term_attributes_ar.ct_term_vo.algorithm,
            library_name=Library.from_library_vo(ct_term_attributes_ar.library).name,
            possible_actions=sorted(
                [_.value for _ in ct_term_attributes_ar.get_possible_actions()]
            ),
            start_date=ct_term_attributes_ar.item_metadata.start_date,
            end_date=ct_term_attributes_ar.item_metadata.end_date,
            status=ct_term_attributes_ar.item_metadata.status.value,
            version=ct_term_attributes_ar.item_metadata.version,
            change_description=ct_term_attributes_ar.item_metadata.change_description,
            author_username=ct_term_attributes_ar.item_metadata.author_username,
        )

    @classmethod
    def from_ct_term_ar_without_common_term_fields(
        cls, ct_term_attributes_ar: CTTermAttributesAR
    ) -> Self:
        return cls(
            concept_id=ct_term_attributes_ar.ct_term_vo.concept_id,
            nci_preferred_name=ct_term_attributes_ar.ct_term_vo.preferred_term,
            definition=ct_term_attributes_ar.ct_term_vo.definition,
            synonyms=ct_term_attributes_ar.ct_term_vo.synonyms,
            algorithm=ct_term_attributes_ar.ct_term_vo.algorithm,
            possible_actions=sorted(
                [_.value for _ in ct_term_attributes_ar.get_possible_actions()]
            ),
            start_date=ct_term_attributes_ar.item_metadata.start_date,
            end_date=ct_term_attributes_ar.item_metadata.end_date,
            status=ct_term_attributes_ar.item_metadata.status.value,
            version=ct_term_attributes_ar.item_metadata.version,
            change_description=ct_term_attributes_ar.item_metadata.change_description,
            author_username=ct_term_attributes_ar.item_metadata.author_username,
        )

    term_uid: Annotated[str, Field()] = ""

    catalogue_names: list[str] = Field(
        default_factory=list, json_schema_extra={"remove_from_wildcard": True}
    )

    concept_id: Annotated[
        str | None,
        Field(
            json_schema_extra=table_field(
                search=SearchRole.OPT_IN, fulltext=True, nullable=True
            )
        ),
    ] = None

    nci_preferred_name: Annotated[
        str | None,
        Field(
            json_schema_extra=table_field(
                search=SearchRole.DEFAULT, fulltext=True, nullable=True
            )
        ),
    ] = None

    synonyms: Annotated[
        list[str],
        Field(
            description="Alternative names of the term, as imported from CDISC.",
            json_schema_extra=table_field(
                search=SearchRole.DEFAULT, fulltext=True, remove_from_wildcard=True
            ),
        ),
    ] = Field(default_factory=list)

    definition: Annotated[
        str,
        Field(
            json_schema_extra=table_field(
                search=SearchRole.OPT_IN, fulltext=True, remove_from_wildcard=True
            )
        ),
    ]

    algorithm: Annotated[
        str | None,
        Field(
            description="SDTM algorithm text read by SAS programs",
            json_schema_extra={"nullable": True, "remove_from_wildcard": True},
        ),
    ] = None

    library_name: Annotated[str | None, Field(json_schema_extra={"nullable": True})] = (
        None
    )
    start_date: Annotated[
        datetime | None,
        Field(json_schema_extra=table_field(filter=FilterKind.RANGE, nullable=True)),
    ] = None
    end_date: Annotated[
        datetime | None, Field(json_schema_extra={"nullable": True})
    ] = None
    status: Annotated[
        str | None,
        Field(json_schema_extra=table_field(filter=FilterKind.FACET, nullable=True)),
    ] = None
    version: Annotated[str | None, Field(json_schema_extra={"nullable": True})] = None
    change_description: Annotated[
        str | None, Field(json_schema_extra={"nullable": True})
    ] = None
    author_username: Annotated[
        str | None, Field(json_schema_extra={"nullable": True})
    ] = None
    possible_actions: list[str] = Field(
        description=(
            "Holds those actions that can be performed on the CTTermAttributes. "
            "Actions are: 'approve', 'edit', 'new_version'."
        ),
        default_factory=list,
    )


class CTTermAttributesVersion(CTTermAttributes):
    """
    Class for storing CTTermAttributes and calculation of differences
    """

    changes: list[str] = Field(description=CHANGES_FIELD_DESC, default_factory=list)


class CTTermAttributesInput(BaseModel):
    concept_id: Annotated[str | None, Field(json_schema_extra={"nullable": True})] = (
        None
    )

    nci_preferred_name: Annotated[
        str | None,
        Field(json_schema_extra={"nullable": True}),
    ] = None

    definition: Annotated[str | None, Field(json_schema_extra={"nullable": True})] = (
        None
    )

    algorithm: Annotated[str | None, Field(json_schema_extra={"nullable": True})] = None


class CTTermAttributesEditInput(CTTermAttributesInput):
    change_description: Annotated[str | None, Field(min_length=1)] = None
