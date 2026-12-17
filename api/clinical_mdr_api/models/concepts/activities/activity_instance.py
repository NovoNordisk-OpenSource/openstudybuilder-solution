from collections.abc import Callable
from datetime import datetime
from typing import Annotated, Any, Self

from pydantic import ConfigDict, Field

from clinical_mdr_api.descriptions.general import CHANGES_FIELD_DESC
from clinical_mdr_api.domains.concepts.activities.activity import ActivityAR
from clinical_mdr_api.domains.concepts.activities.activity_group import ActivityGroupAR
from clinical_mdr_api.domains.concepts.activities.activity_instance import (
    ActivityInstanceAR,
    ActivityInstanceAttributesAR,
    ActivityInstanceGroupingsAR,
)
from clinical_mdr_api.domains.concepts.activities.activity_item import (
    CTCodelistItem,
    CTTermItem,
    sdtmig_version_sort_key,
)
from clinical_mdr_api.domains.concepts.activities.activity_sub_group import (
    ActivitySubGroupAR,
)
from clinical_mdr_api.models.biomedical_concepts.activity_instance_class import (
    CompactActivityInstanceClass,
)
from clinical_mdr_api.models.concepts.activities.activity import (
    ActivityBase,
    ActivityGrouping,
    ActivityHierarchySimpleModel,
    SimpleActivityGrouping,
    SimpleActivityInstance,
    SimpleActivityInstanceClassForActivity,
)
from clinical_mdr_api.models.concepts.activities.activity_item import (
    ActivityItem,
    ActivityItemCreateInput,
    CompactActivityItemClassForActivityItem,
    CompactActivityItemCTTerm,
    CompactCodelist,
    CompactUnitDefinition,
)
from clinical_mdr_api.models.concepts.concept import (
    ExtendedConceptPatchInput,
    ExtendedConceptPostInput,
)
from clinical_mdr_api.models.libraries.library import Library
from clinical_mdr_api.models.table_schema import (
    FilterKind,
    SearchRole,
    table_field,
)
from clinical_mdr_api.models.utils import BaseModel, PatchInputModel
from common.utils import convert_to_datetime


def _ct_term_sort_key(
    term: CompactActivityItemCTTerm | CTTermItem,
) -> tuple[tuple[int, ...], str]:
    return sdtmig_version_sort_key(term.from_sdtmig_version), term.uid or ""


class ActivityInstanceHierarchySimpleModel(BaseModel):
    activity: Annotated[ActivityHierarchySimpleModel, Field()]
    activity_subgroup: Annotated[ActivityHierarchySimpleModel, Field()]
    activity_group: Annotated[ActivityHierarchySimpleModel, Field()]


class ActivityInstanceGrouping(ActivityGrouping):
    activity_uid: Annotated[str, Field()]


class ActivityInstanceAttributes(ActivityBase):
    nci_concept_id: Annotated[
        str | None, Field(json_schema_extra={"nullable": True})
    ] = None
    nci_concept_name: Annotated[
        str | None, Field(json_schema_extra={"nullable": True})
    ] = None

    topic_code: Annotated[str | None, Field(json_schema_extra={"nullable": True})] = (
        None
    )
    adam_param_code: Annotated[
        str | None, Field(json_schema_extra={"nullable": True})
    ] = None
    is_research_lab: Annotated[bool, Field()] = False
    molecular_weight: Annotated[
        float | None, Field(json_schema_extra={"nullable": True})
    ] = None
    is_required_for_activity: Annotated[bool, Field()] = False
    is_default_selected_for_activity: Annotated[bool, Field()] = False
    is_data_sharing: Annotated[bool, Field()] = False
    is_legacy_usage: Annotated[bool, Field()] = False
    is_derived: Annotated[bool, Field()] = False
    legacy_description: Annotated[
        str | None, Field(json_schema_extra={"nullable": True})
    ] = None
    default_number_of_decimals: Annotated[
        int | None, Field(json_schema_extra={"nullable": True})
    ] = None
    adam_param: Annotated[str | None, Field(json_schema_extra={"nullable": True})] = (
        None
    )
    adam_conv_unit_param_code: Annotated[
        str | None, Field(json_schema_extra={"nullable": True})
    ] = None
    adam_conv_unit_param: Annotated[
        str | None, Field(json_schema_extra={"nullable": True})
    ] = None
    conv_unit_topic_code: Annotated[
        str | None, Field(json_schema_extra={"nullable": True})
    ] = None
    derivation_specification: Annotated[
        str | None, Field(json_schema_extra={"nullable": True})
    ] = None
    derivation_data_model_catalogue: Annotated[
        str | None, Field(json_schema_extra={"nullable": True})
    ] = None
    derived_from_activity_instance_uids: Annotated[
        list[str] | None, Field(json_schema_extra={"nullable": True})
    ] = None
    activity_instance_class: Annotated[
        CompactActivityInstanceClass,
        Field(description="The uid and the name of the linked activity instance class"),
    ]
    activity_items: Annotated[
        list[ActivityItem] | None,
        Field(
            description="List of activity items",
        ),
    ] = None
    start_date: Annotated[datetime | None, Field()] = None
    end_date: Annotated[
        datetime | None, Field(json_schema_extra={"nullable": True})
    ] = None
    status: Annotated[str | None, Field()] = None
    version: Annotated[str | None, Field()] = None
    change_description: Annotated[str | None, Field()] = None
    author_username: Annotated[
        str | None,
        Field(
            json_schema_extra={"nullable": True},
        ),
    ] = None
    possible_actions: Annotated[
        list[str] | None,
        Field(
            description=(
                "Holds those actions that can be performed on the ActivityInstances. "
                "Actions are: 'approve', 'edit', 'new_version'."
            ),
        ),
    ] = None

    @classmethod
    def from_activity_ar(
        cls,
        activity_ar: ActivityInstanceAttributesAR,
    ) -> Self:
        activity_items = []
        for activity_item in activity_ar.concept_vo.activity_items:
            ct_terms = []
            unit_definitions = []
            for unit in activity_item.unit_definitions:
                unit_definitions.append(
                    CompactUnitDefinition(
                        uid=unit.uid, name=unit.name, dimension_name=unit.dimension_name
                    )
                )
            unit_definitions.sort(key=lambda x: x.uid or "")
            for term in activity_item.ct_terms:
                ct_terms.append(
                    CompactActivityItemCTTerm(
                        uid=term.uid,
                        name=term.name,
                        submission_value=term.submission_value,
                        from_sdtmig_version=term.from_sdtmig_version,
                        to_sdtmig_version=term.to_sdtmig_version,
                        codelist_uid=term.codelist_uid,
                    )
                )
            ct_terms.sort(key=_ct_term_sort_key)

            activity_items.append(
                ActivityItem(
                    activity_item_class=CompactActivityItemClassForActivityItem(
                        uid=activity_item.activity_item_class_uid,
                        name=activity_item.activity_item_class_name,
                    ),
                    ct_terms=ct_terms,
                    unit_definitions=unit_definitions,
                    is_adam_param_specific=activity_item.is_adam_param_specific,
                    is_activity_instance_id_specific=activity_item.is_activity_instance_id_specific,
                )
            )

        return cls(
            uid=activity_ar.uid,
            nci_concept_id=activity_ar.concept_vo.nci_concept_id,
            nci_concept_name=activity_ar.concept_vo.nci_concept_name,
            name=activity_ar.name,
            name_sentence_case=activity_ar.concept_vo.name_sentence_case,
            definition=activity_ar.concept_vo.definition,
            abbreviation=activity_ar.concept_vo.abbreviation,
            topic_code=activity_ar.concept_vo.topic_code,
            is_research_lab=activity_ar.concept_vo.is_research_lab,
            molecular_weight=activity_ar.concept_vo.molecular_weight,
            adam_param_code=activity_ar.concept_vo.adam_param_code,
            is_required_for_activity=activity_ar.concept_vo.is_required_for_activity,
            is_default_selected_for_activity=activity_ar.concept_vo.is_default_selected_for_activity,
            is_data_sharing=activity_ar.concept_vo.is_data_sharing,
            is_legacy_usage=activity_ar.concept_vo.is_legacy_usage,
            is_derived=activity_ar.concept_vo.is_derived,
            legacy_description=activity_ar.concept_vo.legacy_description,
            default_number_of_decimals=activity_ar.concept_vo.default_number_of_decimals,
            adam_param=activity_ar.concept_vo.adam_param,
            adam_conv_unit_param_code=activity_ar.concept_vo.adam_conv_unit_param_code,
            adam_conv_unit_param=activity_ar.concept_vo.adam_conv_unit_param,
            conv_unit_topic_code=activity_ar.concept_vo.conv_unit_topic_code,
            derivation_specification=activity_ar.concept_vo.derivation_specification,
            derivation_data_model_catalogue=activity_ar.concept_vo.derivation_data_model_catalogue,
            derived_from_activity_instance_uids=activity_ar.concept_vo.derived_from_activity_instance_uids,
            activity_instance_class=CompactActivityInstanceClass(
                uid=activity_ar.concept_vo.activity_instance_class_uid,
                name=activity_ar.concept_vo.activity_instance_class_name,
            ),
            activity_items=activity_items,
            library_name=Library.from_library_vo(activity_ar.library).name,
            start_date=activity_ar.item_metadata.start_date,
            end_date=activity_ar.item_metadata.end_date,
            status=activity_ar.item_metadata.status.value,
            version=activity_ar.item_metadata.version,
            change_description=activity_ar.item_metadata.change_description,
            author_username=activity_ar.item_metadata.author_username,
            possible_actions=sorted(
                [_.value for _ in activity_ar.get_possible_actions()]
            ),
        )

    @classmethod
    def from_activity_instance_ar_objects(
        cls, activity_instance_ar: ActivityInstanceAttributesAR
    ) -> Self:
        activity_items = []
        for activity_item in activity_instance_ar.concept_vo.activity_items:
            unit_definitions = sorted(
                [
                    CompactUnitDefinition(uid=unit.uid, name=unit.name)
                    for unit in activity_item.unit_definitions
                ],
                key=lambda x: x.uid or "",
            )

            ct_terms = sorted(
                [
                    CompactActivityItemCTTerm(
                        uid=term.uid,
                        name=term.name,
                        submission_value=term.submission_value,
                        from_sdtmig_version=term.from_sdtmig_version,
                        to_sdtmig_version=term.to_sdtmig_version,
                    )
                    for term in activity_item.ct_terms
                ],
                key=_ct_term_sort_key,
            )

            activity_items.append(
                ActivityItem(
                    activity_item_class=CompactActivityItemClassForActivityItem(
                        uid=activity_item.activity_item_class_uid,
                        name=activity_item.activity_item_class_name,
                    ),
                    ct_terms=ct_terms,
                    unit_definitions=unit_definitions,
                    is_adam_param_specific=activity_item.is_adam_param_specific,
                    is_activity_instance_id_specific=activity_item.is_activity_instance_id_specific,
                )
            )

        return cls(
            uid=activity_instance_ar.uid,
            nci_concept_id=activity_instance_ar.concept_vo.nci_concept_id,
            nci_concept_name=activity_instance_ar.concept_vo.nci_concept_name,
            name=activity_instance_ar.name,
            name_sentence_case=activity_instance_ar.concept_vo.name_sentence_case,
            definition=activity_instance_ar.concept_vo.definition,
            abbreviation=activity_instance_ar.concept_vo.abbreviation,
            topic_code=activity_instance_ar.concept_vo.topic_code,
            is_research_lab=activity_instance_ar.concept_vo.is_research_lab,
            molecular_weight=activity_instance_ar.concept_vo.molecular_weight,
            adam_param_code=activity_instance_ar.concept_vo.adam_param_code,
            is_required_for_activity=activity_instance_ar.concept_vo.is_required_for_activity,
            is_default_selected_for_activity=activity_instance_ar.concept_vo.is_default_selected_for_activity,
            is_data_sharing=activity_instance_ar.concept_vo.is_data_sharing,
            is_legacy_usage=activity_instance_ar.concept_vo.is_legacy_usage,
            is_derived=activity_instance_ar.concept_vo.is_derived,
            legacy_description=activity_instance_ar.concept_vo.legacy_description,
            default_number_of_decimals=activity_instance_ar.concept_vo.default_number_of_decimals,
            adam_param=activity_instance_ar.concept_vo.adam_param,
            adam_conv_unit_param_code=activity_instance_ar.concept_vo.adam_conv_unit_param_code,
            adam_conv_unit_param=activity_instance_ar.concept_vo.adam_conv_unit_param,
            conv_unit_topic_code=activity_instance_ar.concept_vo.conv_unit_topic_code,
            derivation_specification=activity_instance_ar.concept_vo.derivation_specification,
            derivation_data_model_catalogue=activity_instance_ar.concept_vo.derivation_data_model_catalogue,
            derived_from_activity_instance_uids=activity_instance_ar.concept_vo.derived_from_activity_instance_uids,
            activity_instance_class=CompactActivityInstanceClass(
                uid=activity_instance_ar.concept_vo.activity_instance_class_uid,
                name=activity_instance_ar.concept_vo.activity_instance_class_name,
            ),
            activity_items=activity_items,
            library_name=Library.from_library_vo(activity_instance_ar.library).name,
            start_date=activity_instance_ar.item_metadata.start_date,
            end_date=activity_instance_ar.item_metadata.end_date,
            status=activity_instance_ar.item_metadata.status.value,
            version=activity_instance_ar.item_metadata.version,
            change_description=activity_instance_ar.item_metadata.change_description,
            author_username=activity_instance_ar.item_metadata.author_username,
            possible_actions=sorted(
                [_.value for _ in activity_instance_ar.get_possible_actions()]
            ),
        )


# ActivityInstance is a complete view of an Activity Instance
# that combines both the instance attributes and the groupings.
class ActivityInstanceGroupings(BaseModel):
    start_date: Annotated[datetime | None, Field()] = None
    end_date: Annotated[
        datetime | None, Field(json_schema_extra={"nullable": True})
    ] = None
    status: Annotated[str | None, Field()] = None
    version: Annotated[str | None, Field()] = None
    change_description: Annotated[str | None, Field()] = None
    author_username: Annotated[
        str | None,
        Field(
            json_schema_extra={"nullable": True},
        ),
    ] = None
    possible_actions: Annotated[
        list[str] | None,
        Field(
            description=(
                "Holds those actions that can be performed on the ActivityInstances. "
                "Actions are: 'approve', 'edit', 'new_version'."
            ),
        ),
    ] = None

    # These properties are related to the separately versioned activity instance groupings
    activity_groupings: Annotated[
        list[ActivityInstanceHierarchySimpleModel] | None, Field()
    ] = None
    activity_name: Annotated[
        str | None, Field(json_schema_extra={"nullable": True})
    ] = None

    @classmethod
    def from_activity_ar(
        cls,
        activity_ar: ActivityInstanceGroupingsAR,
        find_activity_hierarchy_by_uid: Callable[[str], ActivityAR | None],
        find_activity_subgroup_by_uid: Callable[[str], ActivitySubGroupAR | None],
        find_activity_group_by_uid: Callable[[str], ActivityGroupAR | None],
    ) -> Self:

        activity_groupings = []
        for activity_grouping in activity_ar.concept_vo.activity_groupings:
            if activity_grouping.activity_name:
                # Activity name is there, it means we are building for a GET query
                translation = ActivityInstanceHierarchySimpleModel(
                    activity_group=ActivityHierarchySimpleModel(
                        uid=activity_grouping.activity_group_uid,
                        name=activity_grouping.activity_group_name,
                        version=activity_grouping.activity_group_version,
                    ),
                    activity_subgroup=ActivityHierarchySimpleModel(
                        uid=activity_grouping.activity_subgroup_uid,
                        name=activity_grouping.activity_subgroup_name,
                        version=activity_grouping.activity_subgroup_version,
                    ),
                    activity=ActivityHierarchySimpleModel(
                        uid=activity_grouping.activity_uid or "",
                        name=activity_grouping.activity_name,
                        version=activity_grouping.activity_version,
                    ),
                )
            else:
                translation = ActivityInstanceHierarchySimpleModel(
                    activity_group=ActivityHierarchySimpleModel.from_activity_uid(
                        uid=activity_grouping.activity_group_uid,
                        find_activity_by_uid=find_activity_group_by_uid,
                        version=activity_grouping.activity_group_version,
                    ),
                    activity_subgroup=ActivityHierarchySimpleModel.from_activity_uid(
                        uid=activity_grouping.activity_subgroup_uid,
                        find_activity_by_uid=find_activity_subgroup_by_uid,
                        version=activity_grouping.activity_subgroup_version,
                    ),
                    activity=ActivityHierarchySimpleModel.from_activity_uid(
                        uid=activity_grouping.activity_uid or "",
                        find_activity_by_uid=find_activity_hierarchy_by_uid,
                        version=activity_grouping.activity_version,
                    ),
                )
            activity_groupings.append(translation)

        return cls(
            activity_groupings=activity_groupings,
            activity_name=activity_ar.concept_vo.activity_name,
            start_date=activity_ar.item_metadata.start_date,
            end_date=activity_ar.item_metadata.end_date,
            status=activity_ar.item_metadata.status.value,
            version=activity_ar.item_metadata.version,
            change_description=activity_ar.item_metadata.change_description,
            author_username=activity_ar.item_metadata.author_username,
            possible_actions=sorted(
                [_.value for _ in activity_ar.get_possible_actions()]
            ),
        )

    @classmethod
    def from_activity_instance_ar_objects(
        cls, activity_instance_ar: ActivityInstanceAR
    ) -> Self:

        activity_instance_groupings = [
            ActivityInstanceHierarchySimpleModel(
                activity_group=ActivityHierarchySimpleModel(
                    uid=activity_instance_grouping_vo.activity_group_uid,
                    name=activity_instance_grouping_vo.activity_group_name,
                    version=activity_instance_grouping_vo.activity_group_version,
                ),
                activity_subgroup=ActivityHierarchySimpleModel(
                    uid=activity_instance_grouping_vo.activity_subgroup_uid,
                    name=activity_instance_grouping_vo.activity_subgroup_name,
                    version=activity_instance_grouping_vo.activity_subgroup_version,
                ),
                activity=ActivityHierarchySimpleModel(
                    uid=activity_instance_grouping_vo.activity_uid or "",
                    name=activity_instance_grouping_vo.activity_name,
                    version=activity_instance_grouping_vo.activity_version,
                ),
            )
            for activity_instance_grouping_vo in activity_instance_ar.concept_vo.activity_groupings
        ]

        return cls(
            activity_groupings=sorted(
                activity_instance_groupings,
                key=lambda item: (
                    item.activity_subgroup.name,
                    item.activity_group.name,
                    item.activity.name,
                ),
            ),
            activity_name=activity_instance_ar.concept_vo.activity_name,
            start_date=activity_instance_ar.item_metadata.start_date,
            end_date=activity_instance_ar.item_metadata.end_date,
            status=activity_instance_ar.item_metadata.status.value,
            version=activity_instance_ar.item_metadata.version,
            change_description=activity_instance_ar.item_metadata.change_description,
            author_username=activity_instance_ar.item_metadata.author_username,
            possible_actions=sorted(
                [_.value for _ in activity_instance_ar.get_possible_actions()]
            ),
        )


def _extract_sdtm_domain(activity_items: list[ActivityItem]) -> str | None:
    """Return the SDTM domain name from the 'domain' activity item, if present."""
    for activity_item in activity_items:
        if (
            activity_item.activity_item_class.name == "domain"
            and activity_item.ct_terms
        ):
            return activity_item.ct_terms[0].name
    return None


# ActivityInstance is a complete view of an Activity Instance
# that combines both the instance attributes and the groupings.
class ActivityInstance(ActivityBase):
    name: Annotated[
        str | None,
        Field(
            description="The name or the actual value. E.g. 'Systolic Blood Pressure', 'Body Temperature', 'Metformin', ...",
            json_schema_extra=table_field(
                search=SearchRole.DEFAULT,
                fulltext=True,
                source="has_latest_value.name",
            ),
        ),
    ] = None
    name_sentence_case: Annotated[
        str | None,
        Field(
            json_schema_extra=table_field(
                search=SearchRole.OPT_IN,
                source="has_latest_value.name_sentence_case",
                nullable=True,
            )
        ),
    ] = None
    definition: Annotated[
        str | None,
        Field(
            json_schema_extra=table_field(
                search=SearchRole.OPT_IN,
                source="has_latest_value.definition",
                nullable=True,
            )
        ),
    ] = None
    abbreviation: Annotated[
        str | None,
        Field(
            json_schema_extra=table_field(
                search=SearchRole.OPT_IN,
                source="has_latest_value.abbreviation",
                nullable=True,
            )
        ),
    ] = None
    library_name: Annotated[
        str,
        Field(
            json_schema_extra=table_field(
                filter=FilterKind.FACET, source="has_library.name"
            )
        ),
    ]
    nci_concept_id: Annotated[
        str | None,
        Field(json_schema_extra=table_field(search=SearchRole.OPT_IN, nullable=True)),
    ] = None
    nci_concept_name: Annotated[
        str | None,
        Field(json_schema_extra=table_field(search=SearchRole.OPT_IN, nullable=True)),
    ] = None

    topic_code: Annotated[
        str | None,
        Field(json_schema_extra=table_field(search=SearchRole.OPT_IN, nullable=True)),
    ] = None
    adam_param_code: Annotated[
        str | None,
        Field(json_schema_extra=table_field(search=SearchRole.OPT_IN, nullable=True)),
    ] = None
    is_research_lab: Annotated[
        bool, Field(json_schema_extra=table_field(filter=FilterKind.FACET))
    ] = False
    molecular_weight: Annotated[
        float | None, Field(json_schema_extra={"nullable": True})
    ] = None
    is_required_for_activity: Annotated[
        bool, Field(json_schema_extra=table_field(filter=FilterKind.FACET))
    ] = False
    is_default_selected_for_activity: Annotated[
        bool, Field(json_schema_extra=table_field(filter=FilterKind.FACET))
    ] = False
    is_data_sharing: Annotated[
        bool, Field(json_schema_extra=table_field(filter=FilterKind.FACET))
    ] = False
    is_legacy_usage: Annotated[
        bool, Field(json_schema_extra=table_field(filter=FilterKind.FACET))
    ] = False
    is_derived: Annotated[bool, Field()] = False
    legacy_description: Annotated[
        str | None,
        Field(json_schema_extra=table_field(search=SearchRole.OPT_IN, nullable=True)),
    ] = None
    default_number_of_decimals: Annotated[
        int | None, Field(json_schema_extra={"nullable": True})
    ] = None
    adam_param: Annotated[str | None, Field(json_schema_extra={"nullable": True})] = (
        None
    )
    adam_conv_unit_param_code: Annotated[
        str | None, Field(json_schema_extra={"nullable": True})
    ] = None
    adam_conv_unit_param: Annotated[
        str | None, Field(json_schema_extra={"nullable": True})
    ] = None
    conv_unit_topic_code: Annotated[
        str | None, Field(json_schema_extra={"nullable": True})
    ] = None
    derivation_specification: Annotated[
        str | None, Field(json_schema_extra={"nullable": True})
    ] = None
    derivation_data_model_catalogue: Annotated[
        str | None, Field(json_schema_extra={"nullable": True})
    ] = None
    derived_from_activity_instance_uids: Annotated[
        list[str] | None, Field(json_schema_extra={"nullable": True})
    ] = None
    # The "Activity" and "Activity instance class" grouping of an instance are picked from a
    # short, known list: a facet filter suits them, not free-text search.
    activity_instance_class: Annotated[
        CompactActivityInstanceClass,
        Field(
            description="The uid and the name of the linked activity instance class",
            json_schema_extra=table_field(filter=FilterKind.FACET),
        ),
    ]
    activity_items: Annotated[
        list[ActivityItem] | None,
        Field(
            description="List of activity items",
        ),
    ] = None
    start_date: Annotated[
        datetime | None, Field(json_schema_extra=table_field(filter=FilterKind.RANGE))
    ] = None
    end_date: Annotated[
        datetime | None, Field(json_schema_extra={"nullable": True})
    ] = None
    status: Annotated[
        str | None, Field(json_schema_extra=table_field(filter=FilterKind.FACET))
    ] = None
    version: Annotated[
        str | None, Field(json_schema_extra=table_field(filter=FilterKind.FACET))
    ] = None
    change_description: Annotated[str | None, Field()] = None
    author_username: Annotated[
        str | None,
        Field(json_schema_extra=table_field(filter=FilterKind.FACET, nullable=True)),
    ] = None
    possible_actions: Annotated[
        list[str] | None,
        Field(
            description=(
                "Holds those actions that can be performed on the ActivityInstances. "
                "Actions are: 'approve', 'edit', 'new_version'."
            ),
        ),
    ] = None

    # These properties are related to the separately versioned activity instance groupings
    activity_groupings: Annotated[
        list[ActivityInstanceHierarchySimpleModel] | None, Field()
    ] = None
    activity_name: Annotated[
        str | None,
        Field(json_schema_extra=table_field(filter=FilterKind.FACET, nullable=True)),
    ] = None
    sdtm_domain: Annotated[
        str | None,
        Field(
            description="Name of the SDTM domain linked via the 'domain' activity item",
            json_schema_extra=table_field(filter=FilterKind.FACET, nullable=True),
        ),
    ] = None
    groupings_status: Annotated[
        str | None,
        Field(
            json_schema_extra=table_field(
                filter=FilterKind.FACET, remove_from_wildcard=True
            )
        ),
    ] = None
    groupings_version: Annotated[
        str | None, Field(json_schema_extra={"remove_from_wildcard": True})
    ] = None
    groupings_start_date: Annotated[
        datetime | None,
        Field(
            json_schema_extra=table_field(
                filter=FilterKind.RANGE, remove_from_wildcard=True
            )
        ),
    ] = None
    groupings_end_date: Annotated[
        datetime | None,
        Field(json_schema_extra={"nullable": True, "remove_from_wildcard": True}),
    ] = None
    groupings_change_description: Annotated[
        str | None, Field(json_schema_extra={"remove_from_wildcard": True})
    ] = None
    groupings_author_username: Annotated[
        str | None,
        Field(
            json_schema_extra={"nullable": True, "remove_from_wildcard": True},
        ),
    ] = None
    groupings_possible_actions: Annotated[
        list[str] | None,
        Field(
            description=(
                "Holds those actions that can be performed on the ActivityInstance groupings. "
                "Actions are: 'approve', 'edit', 'new_version'."
            ),
            json_schema_extra={"remove_from_wildcard": True},
        ),
    ] = None

    @classmethod
    def from_activity_ar(
        cls,
        activity_ar: ActivityInstanceAR,
        find_activity_hierarchy_by_uid: Callable[[str], ActivityAR | None],
        find_activity_subgroup_by_uid: Callable[[str], ActivitySubGroupAR | None],
        find_activity_group_by_uid: Callable[[str], ActivityGroupAR | None],
    ) -> Self:
        attrs = activity_ar.concept_vo.activity_instance_attributes
        activity_items = []
        for activity_item in attrs.activity_items:
            ct_terms = []
            unit_definitions = []
            for unit in activity_item.unit_definitions:
                unit_definitions.append(
                    CompactUnitDefinition(
                        uid=unit.uid, name=unit.name, dimension_name=unit.dimension_name
                    )
                )
            unit_definitions.sort(key=lambda x: x.uid or "")
            for term in activity_item.ct_terms:
                ct_terms.append(
                    CompactActivityItemCTTerm(
                        uid=term.uid,
                        name=term.name,
                        submission_value=term.submission_value,
                        from_sdtmig_version=term.from_sdtmig_version,
                        to_sdtmig_version=term.to_sdtmig_version,
                        codelist_uid=term.codelist_uid,
                    )
                )
            ct_terms.sort(key=_ct_term_sort_key)

            ct_codelist = (
                CompactCodelist(
                    uid=activity_item.ct_codelist.uid,
                    name=activity_item.ct_codelist.name,
                )
                if activity_item.ct_codelist is not None
                else None
            )

            activity_items.append(
                ActivityItem(
                    activity_item_class=CompactActivityItemClassForActivityItem(
                        uid=activity_item.activity_item_class_uid,
                        name=activity_item.activity_item_class_name,
                    ),
                    ct_codelist=ct_codelist,
                    ct_terms=ct_terms,
                    unit_definitions=unit_definitions,
                    is_adam_param_specific=activity_item.is_adam_param_specific,
                    is_activity_instance_id_specific=activity_item.is_activity_instance_id_specific,
                    text_value=activity_item.text_value,
                )
            )

        activity_groupings = []
        for activity_grouping in activity_ar.concept_vo.activity_groupings:
            if activity_grouping.activity_name:
                # Activity name is there, it means we are building for a GET query
                translation = ActivityInstanceHierarchySimpleModel(
                    activity_group=ActivityHierarchySimpleModel(
                        uid=activity_grouping.activity_group_uid,
                        name=activity_grouping.activity_group_name,
                        version=activity_grouping.activity_group_version,
                    ),
                    activity_subgroup=ActivityHierarchySimpleModel(
                        uid=activity_grouping.activity_subgroup_uid,
                        name=activity_grouping.activity_subgroup_name,
                        version=activity_grouping.activity_subgroup_version,
                    ),
                    activity=ActivityHierarchySimpleModel(
                        uid=activity_grouping.activity_uid or "",
                        name=activity_grouping.activity_name,
                        version=activity_grouping.activity_version,
                    ),
                )
            else:
                translation = ActivityInstanceHierarchySimpleModel(
                    activity_group=ActivityHierarchySimpleModel.from_activity_uid(
                        uid=activity_grouping.activity_group_uid,
                        find_activity_by_uid=find_activity_group_by_uid,
                        version=activity_grouping.activity_group_version,
                    ),
                    activity_subgroup=ActivityHierarchySimpleModel.from_activity_uid(
                        uid=activity_grouping.activity_subgroup_uid,
                        find_activity_by_uid=find_activity_subgroup_by_uid,
                        version=activity_grouping.activity_subgroup_version,
                    ),
                    activity=ActivityHierarchySimpleModel.from_activity_uid(
                        uid=activity_grouping.activity_uid or "",
                        find_activity_by_uid=find_activity_hierarchy_by_uid,
                        version=activity_grouping.activity_version,
                    ),
                )
            activity_groupings.append(translation)

        sdtm_domain = _extract_sdtm_domain(activity_items)

        return cls(
            uid=activity_ar.uid,
            nci_concept_id=attrs.nci_concept_id,
            nci_concept_name=attrs.nci_concept_name,
            name=activity_ar.name,
            name_sentence_case=attrs.name_sentence_case,
            definition=attrs.definition,
            abbreviation=attrs.abbreviation,
            topic_code=attrs.topic_code,
            is_research_lab=attrs.is_research_lab,
            molecular_weight=attrs.molecular_weight,
            adam_param_code=attrs.adam_param_code,
            is_required_for_activity=attrs.is_required_for_activity,
            is_default_selected_for_activity=attrs.is_default_selected_for_activity,
            is_data_sharing=attrs.is_data_sharing,
            is_legacy_usage=attrs.is_legacy_usage,
            is_derived=attrs.is_derived,
            legacy_description=attrs.legacy_description,
            default_number_of_decimals=attrs.default_number_of_decimals,
            adam_param=attrs.adam_param,
            adam_conv_unit_param_code=attrs.adam_conv_unit_param_code,
            adam_conv_unit_param=attrs.adam_conv_unit_param,
            conv_unit_topic_code=attrs.conv_unit_topic_code,
            derivation_specification=attrs.derivation_specification,
            derivation_data_model_catalogue=attrs.derivation_data_model_catalogue,
            derived_from_activity_instance_uids=attrs.derived_from_activity_instance_uids,
            activity_groupings=activity_groupings,
            activity_name=activity_ar.concept_vo.activity_name,
            sdtm_domain=sdtm_domain,
            activity_instance_class=CompactActivityInstanceClass(
                uid=attrs.activity_instance_class_uid,
                name=attrs.activity_instance_class_name,
            ),
            activity_items=activity_items,
            library_name=Library.from_library_vo(activity_ar.library).name,
            start_date=activity_ar.item_metadata.start_date,
            end_date=activity_ar.item_metadata.end_date,
            status=activity_ar.item_metadata.status.value,
            version=activity_ar.item_metadata.version,
            change_description=activity_ar.item_metadata.change_description,
            author_username=activity_ar.item_metadata.author_username,
            possible_actions=sorted(
                [_.value for _ in activity_ar.get_possible_actions()]
            ),
            groupings_status=activity_ar.groupings_item_metadata.status.value,
            groupings_version=activity_ar.groupings_item_metadata.version,
            groupings_start_date=activity_ar.groupings_item_metadata.start_date,
            groupings_end_date=activity_ar.groupings_item_metadata.end_date,
            groupings_change_description=activity_ar.groupings_item_metadata.change_description,
            groupings_author_username=activity_ar.groupings_item_metadata.author_username,
            groupings_possible_actions=sorted(
                [_.value for _ in activity_ar.get_groupings_possible_actions()]
            ),
        )

    @classmethod
    def from_activity_instance_ar_objects(
        cls, activity_instance_ar: ActivityInstanceAR
    ) -> Self:
        attrs = activity_instance_ar.concept_vo.activity_instance_attributes
        activity_items = []
        for activity_item in attrs.activity_items:
            unit_definitions = sorted(
                [
                    CompactUnitDefinition(uid=unit.uid, name=unit.name)
                    for unit in activity_item.unit_definitions
                ],
                key=lambda x: x.uid or "",
            )

            ct_terms = sorted(
                [
                    CompactActivityItemCTTerm(
                        uid=term.uid,
                        name=term.name,
                        submission_value=term.submission_value,
                        from_sdtmig_version=term.from_sdtmig_version,
                        to_sdtmig_version=term.to_sdtmig_version,
                    )
                    for term in activity_item.ct_terms
                ],
                key=_ct_term_sort_key,
            )

            activity_items.append(
                ActivityItem(
                    activity_item_class=CompactActivityItemClassForActivityItem(
                        uid=activity_item.activity_item_class_uid,
                        name=activity_item.activity_item_class_name,
                    ),
                    ct_terms=ct_terms,
                    unit_definitions=unit_definitions,
                    is_adam_param_specific=activity_item.is_adam_param_specific,
                    is_activity_instance_id_specific=activity_item.is_activity_instance_id_specific,
                    text_value=activity_item.text_value,
                )
            )

        activity_instance_groupings = [
            ActivityInstanceHierarchySimpleModel(
                activity_group=ActivityHierarchySimpleModel(
                    uid=activity_instance_grouping_vo.activity_group_uid,
                    name=activity_instance_grouping_vo.activity_group_name,
                    version=activity_instance_grouping_vo.activity_group_version,
                ),
                activity_subgroup=ActivityHierarchySimpleModel(
                    uid=activity_instance_grouping_vo.activity_subgroup_uid,
                    name=activity_instance_grouping_vo.activity_subgroup_name,
                    version=activity_instance_grouping_vo.activity_subgroup_version,
                ),
                activity=ActivityHierarchySimpleModel(
                    uid=activity_instance_grouping_vo.activity_uid or "",
                    name=activity_instance_grouping_vo.activity_name,
                    version=activity_instance_grouping_vo.activity_version,
                ),
            )
            for activity_instance_grouping_vo in activity_instance_ar.concept_vo.activity_groupings
        ]

        return cls(
            uid=activity_instance_ar.uid,
            nci_concept_id=attrs.nci_concept_id,
            nci_concept_name=attrs.nci_concept_name,
            name=activity_instance_ar.name,
            name_sentence_case=attrs.name_sentence_case,
            definition=attrs.definition,
            abbreviation=attrs.abbreviation,
            topic_code=attrs.topic_code,
            is_research_lab=attrs.is_research_lab,
            molecular_weight=attrs.molecular_weight,
            adam_param_code=attrs.adam_param_code,
            is_required_for_activity=attrs.is_required_for_activity,
            is_default_selected_for_activity=attrs.is_default_selected_for_activity,
            is_data_sharing=attrs.is_data_sharing,
            is_legacy_usage=attrs.is_legacy_usage,
            is_derived=attrs.is_derived,
            legacy_description=attrs.legacy_description,
            default_number_of_decimals=attrs.default_number_of_decimals,
            adam_param=attrs.adam_param,
            adam_conv_unit_param_code=attrs.adam_conv_unit_param_code,
            adam_conv_unit_param=attrs.adam_conv_unit_param,
            conv_unit_topic_code=attrs.conv_unit_topic_code,
            derivation_specification=attrs.derivation_specification,
            derivation_data_model_catalogue=attrs.derivation_data_model_catalogue,
            derived_from_activity_instance_uids=attrs.derived_from_activity_instance_uids,
            activity_groupings=sorted(
                activity_instance_groupings,
                key=lambda item: (
                    item.activity_subgroup.name,
                    item.activity_group.name,
                    item.activity.name,
                ),
            ),
            activity_name=activity_instance_ar.concept_vo.activity_name,
            activity_instance_class=CompactActivityInstanceClass(
                uid=attrs.activity_instance_class_uid,
                name=attrs.activity_instance_class_name,
            ),
            activity_items=activity_items,
            library_name=Library.from_library_vo(activity_instance_ar.library).name,
            start_date=activity_instance_ar.item_metadata.start_date,
            end_date=activity_instance_ar.item_metadata.end_date,
            status=activity_instance_ar.item_metadata.status.value,
            version=activity_instance_ar.item_metadata.version,
            change_description=activity_instance_ar.item_metadata.change_description,
            author_username=activity_instance_ar.item_metadata.author_username,
            possible_actions=sorted(
                [_.value for _ in activity_instance_ar.get_possible_actions()]
            ),
        )


class ActivityInstanceCreateInput(ExtendedConceptPostInput):
    name: Annotated[str | None, Field(min_length=1)] = None
    name_sentence_case: Annotated[str | None, Field(min_length=1)] = None
    nci_concept_id: Annotated[str | None, Field(min_length=1)] = None
    nci_concept_name: Annotated[str | None, Field(min_length=1)] = None
    topic_code: Annotated[str | None, Field(min_length=1)] = None
    is_research_lab: Annotated[bool, Field()] = False
    molecular_weight: Annotated[float | None, Field()] = None
    adam_param_code: Annotated[str | None, Field(min_length=1)] = None
    is_required_for_activity: Annotated[bool, Field()] = False
    is_default_selected_for_activity: Annotated[bool, Field()] = False
    is_data_sharing: Annotated[bool, Field()] = False
    is_legacy_usage: Annotated[bool, Field()] = False
    is_derived: Annotated[bool, Field()] = False
    legacy_description: Annotated[str | None, Field(min_length=1)] = None
    default_number_of_decimals: Annotated[int | None, Field(ge=0)] = None
    adam_param: Annotated[str | None, Field(min_length=1)] = None
    adam_conv_unit_param_code: Annotated[str | None, Field(min_length=1)] = None
    adam_conv_unit_param: Annotated[str | None, Field(min_length=1)] = None
    conv_unit_topic_code: Annotated[str | None, Field(min_length=1)] = None
    derivation_specification: Annotated[str | None, Field(min_length=1)] = None
    derivation_data_model_catalogue: Annotated[str | None, Field(min_length=1)] = None
    derived_from_activity_instance_uids: list[str] | None = None
    activity_groupings: Annotated[list[ActivityInstanceGrouping] | None, Field()] = None
    activity_instance_class_uid: Annotated[str, Field(min_length=1)]
    activity_items: Annotated[list[ActivityItemCreateInput] | None, Field()] = None
    library_name: Annotated[str, Field(min_length=1)]
    strict_mode: Annotated[
        bool,
        Field(
            description="If True, enforces strict validation for parent mandatory activity item classes. Defaults to False (relaxed mode)."
        ),
    ] = False


class ActivityInstancePreviewInput(ActivityInstanceCreateInput):
    name: Annotated[
        str | None,
        Field(
            description="The name or the actual value. E.g. 'Systolic Blood Pressure', 'Body Temperature', 'Metformin', ...",
            min_length=1,
        ),
    ] = None


class ActivityInstanceListItem(ActivityInstance):
    """An item of the activity instances listing, which can also be searched."""

    score: Annotated[
        float | None,
        Field(
            description="Relevance of the activity instance to the search string, only returned by the ranked "
            "search modes (`fulltext`) which order the instances by decreasing score. "
            "A score without upper bound, only comparable within one response.",
            json_schema_extra={"nullable": True},
        ),
    ] = None


class ActivityInstanceEditInput(ExtendedConceptPatchInput):
    nci_concept_id: Annotated[str | None, Field(min_length=1)] = None
    nci_concept_name: Annotated[str | None, Field(min_length=1)] = None
    topic_code: Annotated[str | None, Field(min_length=1)] = None
    is_research_lab: Annotated[bool, Field()] = False
    molecular_weight: Annotated[float | None, Field()] = None
    adam_param_code: Annotated[str | None, Field(min_length=1)] = None
    is_required_for_activity: Annotated[bool | None, Field()] = None
    is_default_selected_for_activity: Annotated[bool | None, Field()] = None
    is_data_sharing: Annotated[bool | None, Field()] = None
    is_legacy_usage: Annotated[bool | None, Field()] = None
    is_derived: Annotated[bool | None, Field()] = None
    legacy_description: Annotated[str | None, Field(min_length=1)] = None
    default_number_of_decimals: Annotated[int | None, Field(ge=0)] = None
    adam_param: Annotated[str | None, Field(min_length=1)] = None
    adam_conv_unit_param_code: Annotated[str | None, Field(min_length=1)] = None
    adam_conv_unit_param: Annotated[str | None, Field(min_length=1)] = None
    conv_unit_topic_code: Annotated[str | None, Field(min_length=1)] = None
    derivation_specification: Annotated[str | None, Field(min_length=1)] = None
    derivation_data_model_catalogue: Annotated[str | None, Field(min_length=1)] = None
    derived_from_activity_instance_uids: list[str] | None = None
    activity_instance_class_uid: Annotated[str | None, Field(min_length=1)] = None
    activity_groupings: Annotated[list[ActivityInstanceGrouping] | None, Field()] = None
    activity_items: Annotated[list[ActivityItemCreateInput] | None, Field()] = None
    strict_mode: Annotated[
        bool | None,
        Field(
            description="If True, enforces strict validation for parent mandatory activity item classes. Defaults to False (relaxed mode) when not provided."
        ),
    ] = None
    change_description: Annotated[str, Field(min_length=1)]


class ActivityInstanceAttributesEditInput(ExtendedConceptPatchInput):
    nci_concept_id: Annotated[str | None, Field(min_length=1)] = None
    nci_concept_name: Annotated[str | None, Field(min_length=1)] = None
    topic_code: Annotated[str | None, Field(min_length=1)] = None
    is_research_lab: Annotated[bool, Field()] = False
    molecular_weight: Annotated[float | None, Field()] = None
    adam_param_code: Annotated[str | None, Field(min_length=1)] = None
    is_required_for_activity: Annotated[bool | None, Field()] = None
    is_default_selected_for_activity: Annotated[bool | None, Field()] = None
    is_data_sharing: Annotated[bool | None, Field()] = None
    is_legacy_usage: Annotated[bool | None, Field()] = None
    is_derived: Annotated[bool | None, Field()] = None
    legacy_description: Annotated[str | None, Field(min_length=1)] = None
    default_number_of_decimals: Annotated[int | None, Field(ge=0)] = None
    adam_param: Annotated[str | None, Field(min_length=1)] = None
    adam_conv_unit_param_code: Annotated[str | None, Field(min_length=1)] = None
    adam_conv_unit_param: Annotated[str | None, Field(min_length=1)] = None
    conv_unit_topic_code: Annotated[str | None, Field(min_length=1)] = None
    derivation_specification: Annotated[str | None, Field(min_length=1)] = None
    derivation_data_model_catalogue: Annotated[str | None, Field(min_length=1)] = None
    derived_from_activity_instance_uids: list[str] | None = None
    activity_instance_class_uid: Annotated[str | None, Field(min_length=1)] = None
    activity_items: Annotated[list[ActivityItemCreateInput] | None, Field()] = None
    strict_mode: Annotated[
        bool | None,
        Field(
            description="If True, enforces strict validation for parent mandatory activity item classes. Defaults to False (relaxed mode) when not provided."
        ),
    ] = None
    change_description: Annotated[str, Field(min_length=1)]


class ActivityInstanceGroupingsEditInput(PatchInputModel):
    activity_groupings: Annotated[list[ActivityInstanceGrouping] | None, Field()] = None
    change_description: Annotated[str, Field(min_length=1)]


class ActivityInstanceGroupingsBatchItem(BaseModel):
    """A single item in the batch groupings update: specifies which instance to update and the new groupings."""

    activity_instance_uid: Annotated[
        str, Field(description="The unique ID of the activity instance to update.")
    ]
    activity_groupings: Annotated[
        list[ActivityInstanceGrouping],
        Field(description="The new groupings for this instance."),
    ]


class ActivityInstanceGroupingsBatchInput(BaseModel):
    """Input for batch-updating groupings for multiple activity instances in a single transaction."""

    items: Annotated[
        list[ActivityInstanceGroupingsBatchItem],
        Field(min_length=1, description="List of instance groupings to update."),
    ]
    change_description: Annotated[
        str,
        Field(
            min_length=1,
            description="Description of the change applied to all instances.",
        ),
    ]


class ActivityInstanceVersion(ActivityInstance):
    """
    Class for storing ActivityInstance and calculation of differences
    """

    changes: list[str] = Field(description=CHANGES_FIELD_DESC, default_factory=list)


class ActivityInstanceAttributesVersion(ActivityInstanceAttributes):
    """
    Class for storing ActivityInstanceAttributes and calculation of differences
    """

    changes: list[str] = Field(description=CHANGES_FIELD_DESC, default_factory=list)


class ActivityInstanceGroupingsVersion(ActivityInstanceGroupings):
    """
    Class for storing ActivityInstanceGroupings and calculation of differences
    """

    changes: list[str] = Field(description=CHANGES_FIELD_DESC, default_factory=list)


class SimpleActivityForActivityInstance(BaseModel):
    uid: Annotated[str, Field()]
    nci_concept_id: Annotated[
        str | None, Field(json_schema_extra={"nullable": True})
    ] = None
    nci_concept_name: Annotated[
        str | None, Field(json_schema_extra={"nullable": True})
    ] = None
    name: Annotated[str | None, Field(json_schema_extra={"nullable": True})] = None
    definition: Annotated[str | None, Field(json_schema_extra={"nullable": True})] = (
        None
    )
    synonyms: Annotated[list[str], Field()]
    is_data_collected: Annotated[
        bool,
        Field(
            description="Boolean flag indicating whether data is collected for this activity",
        ),
    ] = False
    is_multiple_selection_allowed: Annotated[
        bool,
        Field(
            description="Boolean flag indicating whether multiple selections are allowed for this activity",
        ),
    ] = True
    library_name: Annotated[str | None, Field(json_schema_extra={"nullable": True})] = (
        None
    )
    version: Annotated[str | None, Field(json_schema_extra={"nullable": True})] = None
    status: Annotated[str | None, Field(json_schema_extra={"nullable": True})] = None


class SimpleActivityItemClassForActivityInstance(BaseModel):
    uid: Annotated[str, Field()]
    name: Annotated[str, Field()]
    order: Annotated[int, Field()]
    role_name: Annotated[str, Field()]
    data_type_name: Annotated[str, Field()]


class SimplifiedActivityItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    ct_codelist: Annotated[CTCodelistItem | None, Field()] = None
    ct_terms: list[CTTermItem] = Field(default_factory=list)
    unit_definitions: list[CompactUnitDefinition] = Field(default_factory=list)
    activity_item_class: Annotated[SimpleActivityItemClassForActivityInstance, Field()]
    is_adam_param_specific: Annotated[bool, Field()]
    is_activity_instance_id_specific: Annotated[bool | None, Field()] = None
    text_value: Annotated[str | None, Field()] = None


class SimpleActivityInstanceGrouping(SimpleActivityGrouping):
    activity: Annotated[SimpleActivityForActivityInstance, Field()]


class DerivedFromActivityInstance(BaseModel):
    uid: Annotated[str, Field()]
    name: Annotated[str | None, Field(json_schema_extra={"nullable": True})] = None
    version: Annotated[str | None, Field(json_schema_extra={"nullable": True})] = None
    status: Annotated[str | None, Field(json_schema_extra={"nullable": True})] = None


# Derivation details are only needed on the instance overview,
# not on the instances listed by the activity overview
class OverviewActivityInstance(SimpleActivityInstance):
    default_number_of_decimals: Annotated[
        int | None, Field(json_schema_extra={"nullable": True})
    ] = None
    adam_param: Annotated[str | None, Field(json_schema_extra={"nullable": True})] = (
        None
    )
    adam_conv_unit_param_code: Annotated[
        str | None, Field(json_schema_extra={"nullable": True})
    ] = None
    adam_conv_unit_param: Annotated[
        str | None, Field(json_schema_extra={"nullable": True})
    ] = None
    conv_unit_topic_code: Annotated[
        str | None, Field(json_schema_extra={"nullable": True})
    ] = None
    derivation_specification: Annotated[
        str | None, Field(json_schema_extra={"nullable": True})
    ] = None
    derivation_data_model_catalogue: Annotated[
        str | None, Field(json_schema_extra={"nullable": True})
    ] = None
    derived_from: Annotated[list[DerivedFromActivityInstance], Field()]


class ActivityInstanceOverview(BaseModel):
    activity_groupings_versions: Annotated[list[str], Field()]
    activity_instance: Annotated[OverviewActivityInstance, Field()]
    activity_items: Annotated[list[SimplifiedActivityItem], Field()]
    all_versions: Annotated[list[str], Field()]

    @classmethod
    def from_repository_input(cls, overview: dict[str, Any]):
        activity_items = []
        for activity_item in overview.get("activity_items"):
            units = sorted(
                [
                    CompactUnitDefinition(
                        name=unit.get("name"),
                        uid=unit.get("uid"),
                        dimension_name=unit.get("dimension_name"),
                    )
                    for unit in activity_item.get("unit_definitions", {})
                ],
                key=lambda x: x.uid or "",
            )
            terms = sorted(
                [
                    CTTermItem(
                        name=term.get("name"),
                        uid=term.get("uid"),
                        codelist_uid=term.get("codelist_uid"),
                        submission_value=term.get("submission_value"),
                        from_sdtmig_version=term.get("from_sdtmig_version"),
                        to_sdtmig_version=term.get("to_sdtmig_version"),
                    )
                    for term in activity_item.get("ct_terms", {})
                ],
                key=_ct_term_sort_key,
            )
            # Extract activity_item_class handling Neo4j node format
            aic = activity_item.get("activity_item_class", {})
            if "properties" in aic:
                aic_name = aic["properties"].get("name", "")
                aic_order = aic["properties"].get("order", 0)
                if isinstance(aic_order, dict):
                    aic_order = aic_order.get("low", 0)
            else:
                aic_name = aic.get("name", "")
                aic_order = aic.get("order", 0)

            if ct_codelist := activity_item.get("ct_codelist"):
                ct_codelist = CTCodelistItem(
                    uid=ct_codelist.get("uid"),
                    name=ct_codelist.get("name"),
                )
            else:
                ct_codelist = None

            activity_items.append(
                SimplifiedActivityItem(
                    ct_codelist=ct_codelist,
                    ct_terms=terms,
                    unit_definitions=units,
                    activity_item_class=SimpleActivityItemClassForActivityInstance(
                        uid=activity_item["activity_item_class_uid"],
                        name=aic_name,
                        order=aic_order,
                        role_name=activity_item.get("activity_item_class_role"),
                        data_type_name=activity_item.get(
                            "activity_item_class_data_type"
                        ),
                    ),
                    is_adam_param_specific=activity_item.get(
                        "is_adam_param_specific", False
                    ),
                    is_activity_instance_id_specific=activity_item.get(
                        "is_activity_instance_id_specific"
                    ),
                    text_value=activity_item.get("text_value"),
                )
            )

        return cls(
            activity_groupings_versions=overview["groupings_versions"],
            activity_instance=OverviewActivityInstance(
                uid=overview.get("activity_instance_root").get("uid"),
                name=overview.get("activity_instance_value").get("name"),
                name_sentence_case=overview.get("activity_instance_value").get(
                    "name_sentence_case"
                ),
                abbreviation=overview.get("activity_instance_value").get(
                    "abbreviation"
                ),
                definition=overview.get("activity_instance_value").get("definition"),
                nci_concept_id=overview.get("activity_instance_value").get(
                    "nci_concept_id"
                ),
                nci_concept_name=overview.get("activity_instance_value").get(
                    "nci_concept_name"
                ),
                adam_param_code=overview.get("activity_instance_value").get(
                    "adam_param_code"
                ),
                is_required_for_activity=overview.get("activity_instance_value").get(
                    "is_required_for_activity", False
                ),
                is_default_selected_for_activity=overview.get(
                    "activity_instance_value"
                ).get("is_default_selected_for_activity", False),
                is_data_sharing=overview.get("activity_instance_value").get(
                    "is_data_sharing", False
                ),
                is_legacy_usage=overview.get("activity_instance_value").get(
                    "is_legacy_usage", False
                ),
                is_derived=overview.get("activity_instance_value").get(
                    "is_derived", False
                ),
                topic_code=overview.get("activity_instance_value").get("topic_code"),
                is_research_lab=overview.get("activity_instance_value").get(
                    "is_research_lab", False
                ),
                molecular_weight=overview.get("activity_instance_value").get(
                    "molecular_weight"
                ),
                default_number_of_decimals=overview.get("activity_instance_value").get(
                    "default_number_of_decimals"
                ),
                adam_param=overview.get("activity_instance_value").get("adam_param"),
                adam_conv_unit_param_code=overview.get("activity_instance_value").get(
                    "adam_conv_unit_param_code"
                ),
                adam_conv_unit_param=overview.get("activity_instance_value").get(
                    "adam_conv_unit_param"
                ),
                conv_unit_topic_code=overview.get("activity_instance_value").get(
                    "conv_unit_topic_code"
                ),
                derivation_specification=overview.get("activity_instance_value").get(
                    "derivation_specification"
                ),
                derivation_data_model_catalogue=overview.get(
                    "derivation_data_model_catalogue"
                ),
                derived_from=[
                    DerivedFromActivityInstance(**source)
                    for source in overview.get("derived_from") or []
                ],
                library_name=overview["instance_library_name"],
                activity_instance_class=SimpleActivityInstanceClassForActivity(
                    name=overview.get("activity_instance_class").get("name")
                ),
                status=overview.get("has_version", {}).get("status"),
                version=overview.get("has_version", {}).get("version"),
                start_date=convert_to_datetime(
                    overview.get("has_version", {}).get("start_date")
                ),
                end_date=convert_to_datetime(
                    overview.get("has_version", {}).get("end_date")
                ),
                author_username=overview.get("has_version", {}).get("author_username"),
            ),
            activity_items=activity_items,
            all_versions=overview["all_versions"],
        )


class ActivityInstanceDetail(BaseModel):
    """Model for activity instance detail information with pagination support."""

    uid: Annotated[str, Field()]
    name: Annotated[str | None, Field(json_schema_extra={"nullable": True})] = None
    definition: Annotated[str | None, Field(json_schema_extra={"nullable": True})] = (
        None
    )
    abbreviation: Annotated[str | None, Field(json_schema_extra={"nullable": True})] = (
        None
    )
    version: Annotated[str, Field()]
    status: Annotated[str, Field()]
    activity_instance_class: Annotated[
        SimpleActivityInstanceClassForActivity | None, Field()
    ] = None
    start_date: Annotated[
        datetime | None, Field(json_schema_extra={"nullable": True})
    ] = None
    is_required_for_activity: Annotated[bool, Field()] = False
    is_default_selected_for_activity: Annotated[bool, Field()] = False
    topic_code: Annotated[str | None, Field(json_schema_extra={"nullable": True})] = (
        None
    )
    adam_param_code: Annotated[
        str | None, Field(json_schema_extra={"nullable": True})
    ] = None
    children: Annotated[list[dict[Any, Any]] | None, Field()] = None
