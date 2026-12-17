"""
Contains all statements definining the db schema, such as:
 - CREATE INDEX ...
 - CREATE CONSTRAINT ...
"""

SCHEMA_CLEAR_QUERY = "CALL apoc.schema.assert({}, {})"
CONSTRAINT_TYPE_NODE_KEY = "NODE KEY"
CONSTRAINT_TYPE_UNIQUE = "UNIQUE"
CONSTRAINT_TYPE_NOT_NULL = "NOT NULL"

# array of indexes to create [label, property]
INDEXES = [
    ("StudyEpoch", "uid"),
    ("OrderedStudySelection", "uid"),
    ("StudySelection", "uid"),
    ("StudyVisit", "uid"),
    ("StudyArm", "uid"),
    ("StudyCohort", "uid"),
    ("StudyElement", "uid"),
    ("StudyDesignCell", "uid"),
    ("StudyActivity", "uid"),
    ("StudyCriteria", "uid"),
    ("StudyObjective", "uid"),
    ("StudyEndpoint", "uid"),
    ("StudyCompound", "uid"),
    ("StudyActivitySchedule", "uid"),
    ("StudyBranchArm", "uid"),
    ("StudyDiseaseMilestone", "uid"),
    ("StudyAuxiliaryDevice", "uid"),
    ("StudyVersion", "uid"),
    ("StudyDefinitionDocument", "uid"),
    ("StudySoAFootnote", "uid"),
    ("OrderedStudySelectionDiseaseMilestone", "uid"),
    ("TemplateParameterTermValue", "name"),
    ("CTCodelistAttributesValue", "name"),
    ("CTCodelistAttributesValue", "submission_value"),
    ("CTCodelistAttributesValue", "concept_id"),
    ("CTCodelistAttributesValue", "code_submission_value"),
    ("CTCodelistNameValue", "name"),
    ("CTTermAttributesValue", "concept_id"),
    ("CTTermNameValue", "name"),
    ("CTCodelistTerm", "submission_value"),
    ("DictionaryCodelistValue", "name"),
    ("SnomedTermValue", "name"),
    ("DictionaryTermValue", "name"),
    ("MEDRTTermValue", "name"),
    ("UCUMTermValue", "name"),
    ("MeddraTermValue", "name"),
    ("UNIITermValue", "name"),
    ("UnitDefinitionValue", "name"),
    ("ConceptValue", "name"),
    ("ActivityGroupValue", "name"),
    ("ActivitySubGroupValue", "name"),
    ("ActivityValue", "name"),
    ("ActivityInstanceValue", "name"),
    ("ActivityInstanceClassValue", "name"),
    ("ActivityItemClassValue", "name"),
    ("LagTimeValue", "name"),
    ("NumericValue", "name"),
    ("SimpleConceptValue", "name"),
    ("NumericValueWithUnitValue", "name"),
    ("CompoundValue", "name"),
    ("CompoundAliasValue", "name"),
    ("MedicinalProductValue", "name"),
    ("ActiveSubstanceValue", "analyte_number"),
    ("ActiveSubstanceValue", "inn"),
    ("OdmVendorNamespaceValue", "name"),
    ("OdmVendorAttributeValue", "name"),
    ("OdmTemplateValue", "name"),
    ("OdmFormValue", "name"),
    ("OdmItemGroupValue", "name"),
    ("OdmItemValue", "name"),
    ("OdmAlias", "name"),
    ("ObjectiveTemplateValue", "name"),
    ("ObjectiveValue", "name"),
    ("EndpointTemplateValue", "name"),
    ("EndpointValue", "name"),
    ("TimeframeTemplateValue", "name"),
    ("TimeframeValue", "name"),
    ("StudyDayValue", "name"),
    ("StudyDurationDaysValue", "name"),
    ("StudyDurationWeeksValue", "name"),
    ("StudyWeekValue", "name"),
    ("VisitNameValue", "name"),
    ("CriteriaTemplateValue", "name"),
    ("TimePointValue", "name"),
    ("CriteriaValue", "name"),
    ("ActivityInstructionTemplateValue", "name"),
    ("StudyField", "field_name"),
    ("DataModelVersion", "uid"),
    ("ActivityGrouping", "uid"),
    ("StudyActivityGroup", "uid"),
    ("StudyActivitySubGroup", "uid"),
    ("StudyActivityInstance", "uid"),
    ("StudyCompoundDosing", "uid"),
    ("StudySoAGroup", "uid"),
    ("SyntaxIndexingInstanceRoot", "uid"),
    ("SyntaxIndexingTemplateRoot", "uid"),
    ("SyntaxInstanceRoot", "uid"),
    ("SyntaxPreInstanceRoot", "uid"),
    ("SyntaxTemplateRoot", "uid"),
    ("CriteriaPreInstanceValue", "name"),
    ("FootnoteTemplateValue", "name"),
    ("FootnoteValue", "name"),
    ("OdmStudyEventValue", "name"),
    ("SyntaxIndexingInstanceValue", "name"),
    ("SyntaxIndexingTemplateValue", "name"),
    ("SyntaxInstanceValue", "name"),
    ("SyntaxPreInstanceValue", "name"),
    ("SyntaxTemplateValue", "name"),
    ("TemplateParameterValue", "name"),
    ("TextValue", "name"),
    ("WeekInStudyValue", "name"),
    ("StudyStandardVersion", "uid"),
    ("StudyDictionarySelection", "uid"),
    ("StudyVisitGroup", "uid"),
    ("StudyDesignClass", "uid"),
    ("ActivityInstructionValue", "name"),
    ("FeatureFlagValue", "name"),
    ("FootnotePreInstanceValue", "name"),
    ("OdmVendorElementValue", "name"),
    ("StudySourceVariable", "uid"),
    ("StudyDesignPopulation", "uid"),
    ("StudySubgroupFactor", "uid"),
    ("StudySubgroupLevel", "uid"),
    ("StudyStratificationFactor", "uid"),
    ("StudyStratificationLevel", "uid"),
    ("DataSupplierValue", "name"),
    ("MetaStudyField", "osb_field_name"),
]

# array of text indexes to create [label, property]
TEXT_INDEXES = [
    ("TemplateParameter", "name"),
    ("Library", "name"),
    ("CTCatalogue", "name"),
    ("CTPackage", "name"),
    ("ClinicalProgramme", "name"),
    ("Project", "name"),
    ("Brand", "name"),
    ("DatasetScenarioInstance", "label"),
    ("Notification", "title"),
]

# array of fulltext indexes to create [labels, properties, index_name, analyzer]
# The analyzer splits the text into the words that are indexed. None is the default of Neo4j (standard).
# `classic` removes the possessive ('s) and leaves out stop words (of, the, ...), without stemming:
# "Alzheimer's Disease" is indexed as alzheimer, disease, so that "Alzheimer" and "Alzeimer" (typo) find it.
# Changing the analyzer of an existing index requires to drop and recreate it, `IF NOT EXISTS` does not update it.
FULLTEXT_INDEXES = [
    # Full-text search of the codelists: the sponsor preferred name (CTCodelistNameValue.name),
    # the submission value and the NCI preferred name (CTCodelistAttributesValue)
    (
        ["CTCodelistAttributesValue", "CTCodelistNameValue"],
        ["name", "submission_value", "preferred_term"],
        "codelist_fulltext_index",
        "classic",
    ),
    # Full-text search of the terms: the sponsor preferred name (CTTermNameValue.name), the concept id,
    # NCI preferred name, synonyms and definition (CTTermAttributesValue), and the submission value of the term
    # in a codelist (CTCodelistTerm).
    (
        ["CTTermNameValue", "CTTermAttributesValue", "CTCodelistTerm"],
        [
            "name",
            "concept_id",
            "preferred_term",
            "synonyms",
            "definition",
            "submission_value",
        ],
        "term_fulltext_index",
        "classic",
    ),
    # Full-text search of the activities and the activity instances, on their name
    (["ActivityValue"], ["name"], "activity_fulltext_index", "classic"),
    (
        ["ActivityInstanceValue"],
        ["name"],
        "activity_instance_fulltext_index",
        "classic",
    ),
]

# array of vector indexes to create [label, property, index_name, dimensions, similarity_function]
# NeuML/pubmedbert-base-embeddings-matryoshka, truncated to 256 dimensions
# (must match embedding_dimensions in api/common/config.py)
VECTOR_INDEXES = [
    (
        "CTCodelistNameValue",
        "embedding",
        "codelist_name_embedding_index",
        256,
        "cosine",
    ),
    (
        "CTTermNameValue",
        "embedding",
        "term_name_embedding_index",
        256,
        "cosine",
    ),
]

# array of relation indexes to create [type, property]
REL_INDEXES = [
    ("CONTAINS_DATASET", "href"),
    ("CONTAINS_DATASET_CLASS", "href"),
    ("CONTAINS_VARIABLE_CLASS", "href"),
    ("CONTAINS_DATASET_VARIABLE", "href"),
    ("CONTAINS_DATASET_SCENARIO", "href"),
    ("HAS_VARIABLE_CLASS", "version_number"),
    ("HAS_DATASET_VARIABLE", "version_number"),
    ("HAS_VERSION", "start_date"),
    ("HAS_VERSION", "end_date"),
]

# array of constraints to create [label, property, type["NODE KEY", "UNIQUE", "NOT NULL"]]
CONSTRAINTS = [
    ("TemplateParameterTermRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("CTCodelistRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("CTTermRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("DictionaryCodelistRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("DictionaryTermRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("SnomedTermRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("MEDRTTermRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("UCUMTermRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("MeddraTermRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("UNIITermRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("CTConfigRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("ConceptRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("UnitDefinitionRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("ActivityGroupRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("ActivitySubGroupRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("ActivityRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("ActivityInstanceRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("ActivityInstanceClassRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("ActivityItemClassRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("ActivityInstructionRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("ActivityInstructionTemplateRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("NumericValueRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("LagTimeRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("SimpleConceptRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("NumericValueWithUnitRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("CompoundRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("CompoundAliasRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("ActiveSubstanceRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("PharmaceuticalProductRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("MedicinalProductRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("OdmTemplateRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("OdmFormRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("OdmItemGroupRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("OdmItemRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("StudyRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("FeatureFlagRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("ObjectiveTemplateRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("ObjectiveRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("EndpointTemplateRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("EndpointRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("TimeframeTemplateRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("TimeframeRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("StudyDayRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("StudyDurationDaysRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("StudyDurationWeeksRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("StudyWeekRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("VisitNameRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("CriteriaTemplateRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("TimePointRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("CriteriaRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("CTPackage", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("CTPackageCodelist", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("CTPackageTerm", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("ClinicalProgramme", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("Project", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("Counter", "counterId", CONSTRAINT_TYPE_NODE_KEY),
    ("Brand", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("OdmVendorAttributeRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("OdmVendorNamespaceRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("DataModelCatalogue", "name", CONSTRAINT_TYPE_NODE_KEY),
    ("DataModelPackage", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("DataModelVersion", "href", CONSTRAINT_TYPE_NODE_KEY),
    ("DataModelRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("DataModelIGRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("DataModelValue", "name", CONSTRAINT_TYPE_NODE_KEY),
    ("DataModelIGValue", "name", CONSTRAINT_TYPE_NODE_KEY),
    ("DatasetClass", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("Dataset", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("VariableClass", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("DatasetScenario", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("DatasetVariable", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("CommentTopic", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("CommentTopic", "topic_path", CONSTRAINT_TYPE_NODE_KEY),
    ("CommentThread", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("CommentReply", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("CriteriaPreInstanceRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("FootnoteRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("FootnoteTemplateRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("OdmStudyEventRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("TemplateParameterValueRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("TextValueRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("User", "user_id", CONSTRAINT_TYPE_NODE_KEY),
    ("WeekInStudyRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("FootnotePreInstanceRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("OdmVendorElementRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("DataSupplierRoot", "uid", CONSTRAINT_TYPE_NODE_KEY),
    ("ComplexityBurden", "burden_id", CONSTRAINT_TYPE_UNIQUE),
    ("CTTermNameRoot", "uid", CONSTRAINT_TYPE_UNIQUE),
]

# array of staging indexes to create [label, property]
# CDISC staging DDL, kept apart from the MDR entries above since it applies to nodes
# carrying the :CDISCStaging marker label rather than MDR domain data.
STAGING_INDEXES = [
    ("RawPackage", "effectiveDate"),
    ("RawCatalogue", "effectiveDate"),
    ("RawCodelist", "conceptId"),
    ("RawTerm", "conceptId"),
    ("GroupedCodelist", "conceptId"),
    ("GroupedTerm", "conceptId"),
    ("TermChange", "conceptId"),
    ("VersionedCodelist", "conceptId"),
    ("VersionedTerm", "conceptId"),
    ("StagedFile", "uid"),
    ("StagedFile", "effective_date"),
    ("EffectiveDateImport", "effective_date"),
    ("SemanticAnswer", "uid"),
    ("CodelistReview", "codelist_id"),
    ("ChangelogEntry", "catalogue"),
    ("KnownRelease", "catalogue"),
    ("StagingJob", "uid"),
    ("DataModelVariable", "href"),
]

# array of staging constraints to create [label, property, type["NODE KEY", "UNIQUE", "NOT NULL"]]
STAGING_CONSTRAINTS = [
    ("JobRunLock", "scope", CONSTRAINT_TYPE_UNIQUE),
    ("DataModelScenario", "href", CONSTRAINT_TYPE_NODE_KEY),
    ("DataModelStagingVersion", "name", CONSTRAINT_TYPE_NODE_KEY),
]

# array of staging composite indexes to create [label, [properties]]
STAGING_COMPOSITE_INDEXES = [
    ("StagingJob", ["kind", "status"]),
]

# array of staging composite constraints to create [label, [properties], type["NODE KEY", "UNIQUE", "NOT NULL"]]
STAGING_COMPOSITE_CONSTRAINTS = [
    ("DataModelImport", ["catalogue", "version_number"], CONSTRAINT_TYPE_NODE_KEY),
    (
        "DataModelClass",
        ["catalogue", "version_number", "name"],
        CONSTRAINT_TYPE_NODE_KEY,
    ),
]


def build_create_node_index_query(data):
    label, prop = data
    name = label + "_" + prop
    query = f"CREATE INDEX index_{name} IF NOT EXISTS FOR (n:{label}) ON (n.{prop})"
    return query


def build_create_node_text_index_query(data):
    label, prop = data
    name = label + "_" + prop
    query = (
        f"CREATE TEXT INDEX index_{name} IF NOT EXISTS FOR (n:{label}) ON (n.{prop})"
    )
    return query


def build_create_node_fulltext_index_query(data):
    labels, props, index_name, analyzer = data
    options = (
        f"OPTIONS {{indexConfig: {{`fulltext.analyzer`: '{analyzer}'}}}}"
        if analyzer
        else ""
    )
    query = f"""
        CREATE FULLTEXT INDEX {index_name} IF NOT EXISTS
        FOR (n:{'|'.join(labels)})
        ON EACH [{', '.join([f'n.{prop}' for prop in props])}]
        {options}
    """
    return query


def build_create_node_vector_index_query(data):
    label, prop, index_name, dimensions, similarity_function = data
    query = f"""
        CREATE VECTOR INDEX {index_name} IF NOT EXISTS
        FOR (n:{label}) ON (n.{prop})
        OPTIONS {{ indexConfig: {{
            `vector.dimensions`: {int(dimensions)},
            `vector.similarity_function`: '{similarity_function}'
        }} }}
    """
    return query


def build_create_rel_index_query(data):
    label, prop = data
    name = label + "_" + prop
    query = (
        f"CREATE INDEX index_{name} IF NOT EXISTS  FOR ()-[r:{label}]-() ON r.{prop}"
    )
    return query


def build_create_constraint_query(label: str, property: str, type: str):
    """
    Queries the constraints creation, where the type of the constraint could be key, unique or not null.
    The constraint will be added on the specified label and property
    input:
        label: str
        property: str
        type: str ["NODE_KEY", "UNIQUE", "NOT NULL"]
    """
    if type not in [
        CONSTRAINT_TYPE_NODE_KEY,
        CONSTRAINT_TYPE_UNIQUE,
        CONSTRAINT_TYPE_NOT_NULL,
    ]:
        raise TypeError(
            f"Constraint type '{type}' for label '{label}' and property '{property}' must be 'NODE KEY', 'UNIQUE' or 'NOT NULL' "
        )
    query = f"CREATE CONSTRAINT constraint_{label}_{property} IF NOT EXISTS FOR (n:{label}) REQUIRE (n.{property}) IS {type}"
    return query


def build_create_node_composite_index_query(data):
    label, props = data
    name = label + "_" + "_".join(props)
    on_clause = ", ".join(f"n.{prop}" for prop in props)
    query = f"CREATE INDEX index_{name} IF NOT EXISTS FOR (n:{label}) ON ({on_clause})"
    return query


def build_create_composite_constraint_query(label: str, properties: list, type: str):
    """
    Same as `build_create_constraint_query`, for a constraint spanning more than one
    property (e.g. a composite `NODE KEY`).
    input:
        label: str
        properties: list[str]
        type: str ["NODE_KEY", "UNIQUE", "NOT NULL"]
    """
    if type not in [
        CONSTRAINT_TYPE_NODE_KEY,
        CONSTRAINT_TYPE_UNIQUE,
        CONSTRAINT_TYPE_NOT_NULL,
    ]:
        raise TypeError(
            f"Constraint type '{type}' for label '{label}' and properties '{properties}' must be 'NODE KEY', 'UNIQUE' or 'NOT NULL' "
        )
    name = label + "_" + "_".join(properties)
    require_clause = ", ".join(f"n.{property}" for property in properties)
    query = f"CREATE CONSTRAINT constraint_{name} IF NOT EXISTS FOR (n:{label}) REQUIRE ({require_clause}) IS {type}"
    return query


def build_mdr_schema_queries():
    queries = []
    for idx in INDEXES:
        query = build_create_node_index_query(idx)
        queries.append(query)

    for idx in TEXT_INDEXES:
        query = build_create_node_text_index_query(idx)
        queries.append(query)

    for idx in FULLTEXT_INDEXES:
        query = build_create_node_fulltext_index_query(idx)
        queries.append(query)

    for idx in VECTOR_INDEXES:
        query = build_create_node_vector_index_query(idx)
        queries.append(query)

    for idx in REL_INDEXES:
        query = build_create_rel_index_query(idx)
        queries.append(query)

    for cst in CONSTRAINTS:
        query = build_create_constraint_query(
            label=cst[0], property=cst[1], type=cst[2]
        )
        queries.append(query)

    return queries


def build_staging_schema_queries():
    queries = []
    for idx in STAGING_INDEXES:
        query = build_create_node_index_query(idx)
        queries.append(query)

    for cst in STAGING_CONSTRAINTS:
        query = build_create_constraint_query(
            label=cst[0], property=cst[1], type=cst[2]
        )
        queries.append(query)

    for idx in STAGING_COMPOSITE_INDEXES:
        query = build_create_node_composite_index_query(idx)
        queries.append(query)

    for cst in STAGING_COMPOSITE_CONSTRAINTS:
        query = build_create_composite_constraint_query(
            label=cst[0], properties=cst[1], type=cst[2]
        )
        queries.append(query)

    return queries


def build_schema_queries(mdr: bool = True, staging: bool = True):
    queries = []
    if mdr:
        queries.extend(build_mdr_schema_queries())
    if staging:
        queries.extend(build_staging_schema_queries())
    return queries


def drop_indexes_and_constraints(session):
    """Drops all indexes and constraints"""
    for constraint in session.run("SHOW ALL CONSTRAINTS YIELD name"):
        drop_statement = "DROP CONSTRAINT " + constraint[0]
        print(drop_statement)
        session.run(drop_statement)

    for index in session.run("SHOW ALL INDEXES YIELD name, type"):
        if index[1] != "LOOKUP":
            drop_statement = "DROP INDEX " + index[0]
            print(drop_statement)
            session.run(drop_statement)
