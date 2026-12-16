from neomodel import RelationshipFrom, RelationshipTo, ZeroOrMore, ZeroOrOne

from clinical_mdr_api.domain_repositories.models.generic import (
    ClinicalMdrNode,
    ClinicalMdrNodeWithUID,
    ClinicalMdrRel,
    VersionRelationship,
    ZonedDateTimeProperty,
)
from clinical_mdr_api.domain_repositories.models.study_audit_trail import StudyAction
from clinical_mdr_api.domain_repositories.models.study_field import (
    StudyArrayField,
    StudyBooleanField,
    StudyIntField,
    StudyProjectField,
    StudyTextField,
    StudyTimeField,
)
from clinical_mdr_api.domain_repositories.models.study_selections import (
    AuditTrailMixin,
    HasProtocolSoACellRel,
    HasProtocolSoAFootnoteRel,
    StudyActivity,
    StudyActivityGroup,
    StudyActivityInstance,
    StudyActivityInstruction,
    StudyActivitySchedule,
    StudyActivitySubGroup,
    StudyArm,
    StudyBranchArm,
    StudyCohort,
    StudyCompound,
    StudyCompoundDosing,
    StudyCriteria,
    StudyDataSupplier,
    StudyDefinitionDocument,
    StudyDesignCell,
    StudyElement,
    StudyEndpoint,
    StudyObjective,
    StudySelection,
    StudySoAFootnote,
    StudySoAGroup,
    StudyStratificationFactor,
    StudyStratificationLevel,
    StudySubgroupFactor,
    StudySubgroupLevel,
    StudyVersion,
)
from common.neomodel import StringProperty


class StudySoASnapshot(ClinicalMdrNode):
    """
    Pre-rendered SoA of a locked or released study version.

    Besides the declared properties, the node carries the `docx` and `xlsx` renderings
    as byte arrays, which are written and read with raw Cypher by StudySoARepository.
    """

    layout = StringProperty()
    html = StringProperty()
    json = StringProperty()
    time_unit = StringProperty()
    created_at = ZonedDateTimeProperty()


class StudyValue(ClinicalMdrNode, AuditTrailMixin):
    """
    Represents the data for a given version of the compound in the graph.
    Version information is stored on the relationship between the
    Compound Root and this node.
    """

    study_number = StringProperty()
    subpart_id = StringProperty()
    study_acronym = StringProperty()
    study_subpart_acronym = StringProperty()
    study_id_prefix = StringProperty()
    description = StringProperty()

    has_study_subpart = RelationshipTo(
        "StudyValue", "HAS_STUDY_SUBPART", model=ClinicalMdrRel
    )
    belongs_to_study_parent_part = RelationshipFrom(
        "StudyValue", "HAS_STUDY_SUBPART", model=ClinicalMdrRel
    )

    has_project = RelationshipTo(StudyProjectField, "HAS_PROJECT", model=ClinicalMdrRel)
    has_time_field = RelationshipTo(
        StudyTimeField, "HAS_TIME_FIELD", model=ClinicalMdrRel
    )
    has_text_field = RelationshipTo(
        StudyTextField, "HAS_TEXT_FIELD", model=ClinicalMdrRel
    )
    has_int_field = RelationshipTo(StudyIntField, "HAS_INT_FIELD", model=ClinicalMdrRel)
    has_array_field = RelationshipTo(
        StudyArrayField, "HAS_ARRAY_FIELD", model=ClinicalMdrRel
    )
    has_boolean_field = RelationshipTo(
        StudyBooleanField, "HAS_BOOLEAN_FIELD", model=ClinicalMdrRel
    )

    has_study_data_supplier = RelationshipTo(
        StudyDataSupplier,
        "HAS_STUDY_DATA_SUPPLIER",
        model=ClinicalMdrRel,
        cardinality=ZeroOrMore,
    )
    has_study_objective = RelationshipTo(
        StudyObjective,
        "HAS_STUDY_OBJECTIVE",
        model=ClinicalMdrRel,
        cardinality=ZeroOrMore,
    )
    has_study_endpoint = RelationshipTo(
        StudyEndpoint,
        "HAS_STUDY_ENDPOINT",
        model=ClinicalMdrRel,
        cardinality=ZeroOrMore,
    )
    has_study_compound = RelationshipTo(
        StudyCompound, "HAS_STUDY_COMPOUND", model=ClinicalMdrRel
    )
    has_study_compound_dosing = RelationshipTo(
        StudyCompoundDosing, "HAS_STUDY_COMPOUND_DOSING", model=ClinicalMdrRel
    )
    has_study_criteria = RelationshipTo(
        StudyCriteria, "HAS_STUDY_CRITERIA", model=ClinicalMdrRel
    )
    has_study_epoch = RelationshipTo(
        ".study_epoch.StudyEpoch", "HAS_STUDY_EPOCH", model=ClinicalMdrRel
    )
    has_study_visit = RelationshipTo(
        ".study_visit.StudyVisit", "HAS_STUDY_VISIT", model=ClinicalMdrRel
    )
    has_study_activity = RelationshipTo(
        StudyActivity, "HAS_STUDY_ACTIVITY", model=ClinicalMdrRel
    )
    has_study_soa_group = RelationshipTo(
        StudySoAGroup, "HAS_STUDY_SOA_GROUP", model=ClinicalMdrRel
    )
    has_study_activity_subgroup = RelationshipTo(
        StudyActivitySubGroup, "HAS_STUDY_ACTIVITY_SUBGROUP", model=ClinicalMdrRel
    )
    has_study_activity_group = RelationshipTo(
        StudyActivityGroup, "HAS_STUDY_ACTIVITY_GROUP", model=ClinicalMdrRel
    )
    has_study_activity_instance = RelationshipTo(
        StudyActivityInstance, "HAS_STUDY_ACTIVITY_INSTANCE", model=ClinicalMdrRel
    )
    has_study_activity_schedule = RelationshipTo(
        StudyActivitySchedule, "HAS_STUDY_ACTIVITY_SCHEDULE", model=ClinicalMdrRel
    )
    has_study_activity_instruction = RelationshipTo(
        StudyActivityInstruction, "HAS_STUDY_ACTIVITY_INSTRUCTION", model=ClinicalMdrRel
    )
    has_study_design_cell = RelationshipTo(
        StudyDesignCell, "HAS_STUDY_DESIGN_CELL", model=ClinicalMdrRel
    )

    has_study_arm = RelationshipTo(StudyArm, "HAS_STUDY_ARM", model=ClinicalMdrRel)

    has_study_element = RelationshipTo(
        StudyElement, "HAS_STUDY_ELEMENT", model=ClinicalMdrRel
    )

    has_study_branch_arm = RelationshipTo(
        StudyBranchArm, "HAS_STUDY_BRANCH_ARM", model=ClinicalMdrRel
    )

    has_study_cohort = RelationshipTo(
        StudyCohort, "HAS_STUDY_COHORT", model=ClinicalMdrRel
    )

    has_study_subgroup_factor = RelationshipTo(
        StudySubgroupFactor, "HAS_STUDY_SUBGROUP_FACTOR", model=ClinicalMdrRel
    )

    has_study_subgroup_level = RelationshipTo(
        StudySubgroupLevel, "HAS_STUDY_SUBGROUP_LEVEL", model=ClinicalMdrRel
    )

    has_study_stratification_factor = RelationshipTo(
        StudyStratificationFactor,
        "HAS_STUDY_STRATIFICATION_FACTOR",
        model=ClinicalMdrRel,
    )

    has_study_stratification_level = RelationshipTo(
        StudyStratificationLevel,
        "HAS_STUDY_STRATIFICATION_LEVEL",
        model=ClinicalMdrRel,
    )

    has_study_auxiliary_device = RelationshipTo(
        ".study_auxiliary_device.StudyAuxiliaryDevice",
        "HAS_STUDY_AUXILIARY_DEVICE",
        model=ClinicalMdrRel,
    )
    has_study_disease_milestone = RelationshipTo(
        ".study_disease_milestone.StudyDiseaseMilestone",
        "HAS_STUDY_DISEASE_MILESTONE",
        model=ClinicalMdrRel,
    )
    has_study_standard_version = RelationshipTo(
        ".study_standard_version.StudyStandardVersion",
        "HAS_STUDY_STANDARD_VERSION",
        model=ClinicalMdrRel,
    )
    has_study_dictionary_selection = RelationshipTo(
        ".study_dictionary_selection.StudyDictionarySelection",
        "HAS_STUDY_DICTIONARY_SELECTION",
        model=ClinicalMdrRel,
    )
    has_study_version = RelationshipTo(
        StudyVersion,
        "HAS_STUDY_VERSION",
        model=ClinicalMdrRel,
        cardinality=ZeroOrOne,
    )
    has_study_definition_document = RelationshipTo(
        StudyDefinitionDocument,
        "HAS_STUDY_DEFINITION_DOCUMENT",
        model=ClinicalMdrRel,
        cardinality=ZeroOrOne,
    )
    has_study_footnote = RelationshipTo(
        StudySoAFootnote,
        "HAS_STUDY_FOOTNOTE",
        model=ClinicalMdrRel,
    )
    has_soa_snapshot = RelationshipTo(
        StudySoASnapshot,
        "HAS_SOA_SNAPSHOT",
        cardinality=ZeroOrMore,
        model=ClinicalMdrRel,
    )
    # LEGACY-SOA-SNAPSHOT (242942): only used by migration 024 to render pre-existing
    # locked/released versions from HAS_PROTOCOL_SOA_CELL refs. Remove in the next release.
    has_protocol_soa_cell = RelationshipTo(
        StudySelection,
        "HAS_PROTOCOL_SOA_CELL",
        cardinality=ZeroOrMore,
        model=HasProtocolSoACellRel,
    )
    has_protocol_soa_footnote = RelationshipTo(
        StudySelection,
        "HAS_PROTOCOL_SOA_FOOTNOTE",
        cardinality=ZeroOrMore,
        model=HasProtocolSoAFootnoteRel,
    )
    has_study_design_class = RelationshipTo(
        StudySelection,
        "HAS_STUDY_DESIGN_CLASS",
        cardinality=ZeroOrOne,
        model=ClinicalMdrRel,
    )
    has_study_design_population = RelationshipTo(
        StudySelection,
        "HAS_STUDY_DESIGN_POPULATION",
        cardinality=ZeroOrMore,
        model=ClinicalMdrRel,
    )
    has_study_source_variable = RelationshipTo(
        StudySelection,
        "HAS_STUDY_SOURCE_VARIABLE",
        cardinality=ZeroOrOne,
        model=ClinicalMdrRel,
    )
    latest_value = RelationshipFrom("StudyRoot", "LATEST", model=ClinicalMdrRel)

    has_version = RelationshipFrom(
        "StudyRoot", "HAS_VERSION", model=VersionRelationship
    )


class StudyRoot(ClinicalMdrNodeWithUID):
    """
    Represents the root object for a given compound in the graph.
    May have several compound values (versions) connected to it.
    """

    has_version = RelationshipTo(StudyValue, "HAS_VERSION", model=VersionRelationship)
    latest_value = RelationshipTo(StudyValue, "LATEST", model=ClinicalMdrRel)
    latest_locked = RelationshipTo(
        StudyValue, "LATEST_LOCKED", model=VersionRelationship
    )
    latest_draft = RelationshipTo(StudyValue, "LATEST_DRAFT", model=VersionRelationship)
    latest_released = RelationshipTo(
        StudyValue, "LATEST_RELEASED", model=VersionRelationship
    )
    audit_trail = RelationshipTo(StudyAction, "AUDIT_TRAIL", model=ClinicalMdrRel)
