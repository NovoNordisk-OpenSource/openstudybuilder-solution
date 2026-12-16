from collections.abc import Callable
from datetime import datetime
from typing import Annotated, Self, overload

from pydantic import ConfigDict, Field

from clinical_mdr_api.descriptions.general import CHANGES_FIELD_DESC
from clinical_mdr_api.domains.controlled_terminologies.ct_codelist_attributes import (
    CTCodelistAttributesAR,
)
from clinical_mdr_api.models.libraries.library import Library
from clinical_mdr_api.models.table_schema import (
    FilterKind,
    SearchRole,
    table_field,
)
from clinical_mdr_api.models.utils import BaseModel, PatchInputModel


class CTCodelistAttributes(BaseModel):
    @classmethod
    def from_ct_codelist_ar(cls, ct_codelist_ar: CTCodelistAttributesAR) -> Self:
        return cls(
            catalogue_names=ct_codelist_ar.ct_codelist_vo.catalogue_names,
            codelist_uid=ct_codelist_ar.uid,
            parent_codelist_uid=ct_codelist_ar.ct_codelist_vo.parent_codelist_uid,
            child_codelist_uids=ct_codelist_ar.ct_codelist_vo.child_codelist_uids,
            name=ct_codelist_ar.name,
            submission_value=ct_codelist_ar.ct_codelist_vo.submission_value,
            nci_preferred_name=ct_codelist_ar.ct_codelist_vo.preferred_term,
            definition=ct_codelist_ar.ct_codelist_vo.definition,
            extensible=ct_codelist_ar.ct_codelist_vo.extensible,
            library_name=Library.from_library_vo(ct_codelist_ar.library).name,
            start_date=ct_codelist_ar.item_metadata.start_date,
            end_date=ct_codelist_ar.item_metadata.end_date,
            status=ct_codelist_ar.item_metadata.status.value,
            version=ct_codelist_ar.item_metadata.version,
            change_description=ct_codelist_ar.item_metadata.change_description,
            author_username=ct_codelist_ar.item_metadata.author_username,
            possible_actions=sorted(
                [_.value for _ in ct_codelist_ar.get_possible_actions()]
            ),
        )

    @classmethod
    def from_ct_codelist_ar_without_common_codelist_fields(
        cls, ct_codelist_ar: CTCodelistAttributesAR
    ) -> Self:
        return cls(
            name=ct_codelist_ar.name,
            submission_value=ct_codelist_ar.ct_codelist_vo.submission_value,
            nci_preferred_name=ct_codelist_ar.ct_codelist_vo.preferred_term,
            definition=ct_codelist_ar.ct_codelist_vo.definition,
            extensible=ct_codelist_ar.ct_codelist_vo.extensible,
            start_date=ct_codelist_ar.item_metadata.start_date,
            end_date=ct_codelist_ar.item_metadata.end_date,
            status=ct_codelist_ar.item_metadata.status.value,
            version=ct_codelist_ar.item_metadata.version,
            change_description=ct_codelist_ar.item_metadata.change_description,
            author_username=ct_codelist_ar.item_metadata.author_username,
            possible_actions=sorted(
                [_.value for _ in ct_codelist_ar.get_possible_actions()]
            ),
        )

    catalogue_names: list[str] = Field(
        json_schema_extra={"remove_from_wildcard": True}, default_factory=list
    )

    codelist_uid: Annotated[str | None, Field(json_schema_extra={"nullable": True})] = (
        None
    )

    parent_codelist_uid: Annotated[
        str | None,
        Field(json_schema_extra={"nullable": True, "remove_from_wildcard": True}),
    ] = None

    child_codelist_uids: list[str] = Field(
        json_schema_extra={"remove_from_wildcard": True}, default_factory=list
    )

    name: Annotated[str, Field(json_schema_extra=table_field(search=SearchRole.OPT_IN))]

    submission_value: Annotated[
        str,
        Field(json_schema_extra=table_field(search=SearchRole.OPT_IN, fulltext=True)),
    ]

    nci_preferred_name: Annotated[
        str | None,
        Field(
            json_schema_extra=table_field(
                search=SearchRole.DEFAULT, fulltext=True, nullable=True
            )
        ),
    ] = None

    definition: Annotated[
        str, Field(json_schema_extra=table_field(search=SearchRole.OPT_IN))
    ]

    extensible: Annotated[
        bool, Field(json_schema_extra=table_field(filter=FilterKind.FACET))
    ]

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
            "Holds those actions that can be performed on the CTCodelistAttributes. "
            "Actions are: 'approve', 'edit', 'new_version'."
        ),
        default_factory=list,
    )


class CTCodelistAttributesSimpleModel(BaseModel):
    model_config = ConfigDict(extra="allow")

    @overload
    @classmethod
    def from_codelist_uid(
        cls,
        uid: str,
        find_codelist_attribute_by_codelist_uid: Callable[
            [str], CTCodelistAttributesAR | None
        ],
        **kwargs,
    ) -> Self: ...
    @overload
    @classmethod
    def from_codelist_uid(
        cls,
        uid: None,
        find_codelist_attribute_by_codelist_uid: Callable[
            [str], CTCodelistAttributesAR | None
        ],
        **kwargs,
    ) -> None: ...
    @classmethod
    def from_codelist_uid(
        cls,
        uid: str | None,
        find_codelist_attribute_by_codelist_uid: Callable[
            [str], CTCodelistAttributesAR | None
        ],
        **kwargs,
    ) -> Self | None:
        if uid is not None:
            codelist_attribute = find_codelist_attribute_by_codelist_uid(uid)

            if codelist_attribute is not None:
                return cls(
                    uid=uid,
                    name=codelist_attribute._ct_codelist_attributes_vo.name,
                    version=codelist_attribute.item_metadata.version,
                    submission_value=codelist_attribute._ct_codelist_attributes_vo.submission_value,
                    preferred_term=codelist_attribute._ct_codelist_attributes_vo.preferred_term,
                    **kwargs,
                )

            return cls(
                uid=uid,
                name=None,
                version=None,
                submission_value=None,
                preferred_term=None,
                **kwargs,
            )

        return None

    uid: Annotated[str, Field()]
    name: Annotated[str | None, Field(json_schema_extra={"nullable": True})] = None
    version: Annotated[str | None, Field(json_schema_extra={"nullable": True})] = None
    submission_value: Annotated[
        str | None, Field(json_schema_extra={"nullable": True})
    ] = None
    preferred_term: Annotated[
        str | None, Field(json_schema_extra={"nullable": True})
    ] = None


class CTCodelistAttributesVersion(CTCodelistAttributes):
    """
    Class for storing CTCodelistAttributes and calculation of differences
    """

    changes: list[str] = Field(description=CHANGES_FIELD_DESC, default_factory=list)


class CTCodelistAttributesEditInput(PatchInputModel):
    name: Annotated[str | None, Field(min_length=1)] = None
    submission_value: Annotated[str | None, Field(min_length=1)] = None
    nci_preferred_name: Annotated[str | None, Field(min_length=1)] = None
    definition: Annotated[str | None, Field(min_length=1)] = None
    extensible: Annotated[bool | None, Field()] = None
    change_description: Annotated[str, Field(min_length=1)]
