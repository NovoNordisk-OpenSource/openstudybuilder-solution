"""Sponsor-defined content seeded in the test MDR database.

The assessment reads MDR for what the sponsor has already built, and nothing in this app
ever writes it — coining a codelist or a term is the main API's job. So these tests seed
it directly, in the shape that API produces: the root belongs to a library other than
`CDISC`, the name lives on the name half, the definition on the attributes half, and the
submission value belongs to the membership rather than to the term.

`CREATE` rather than `MERGE` for the version relationships and the membership, because a
`MERGE` carrying a `start_date` would never match an existing one anyway and hiding that
behind a keyword only makes the fixture harder to read.
"""

from typing import Any

from neomodel import db

SPONSOR_LIBRARY = "Sponsor"

# How a consumer stands in the version history of the thing it belongs to. Only a *live*
# consumer — one with an open `HAS_VERSION` — counts as using a term. `end_date: NULL`
# stores no property at all, which is how the main API leaves a version open, so "live"
# is also the missing-property case the usage queries once failed to match.
_VERSION_OF_CONSUMER = (
    "CREATE (owner)-[:HAS_VERSION {{version: '{version}', status: 'Final', "
    "start_date: datetime(), end_date: {end_date}}}]->(consumer)"
)
CONSUMER_VERSIONS = {
    "live": "CREATE (owner:ConsumerRoot)\n"
    + _VERSION_OF_CONSUMER.format(version="1.0", end_date="NULL"),
    "closed": "CREATE (owner:ConsumerRoot)\n"
    + _VERSION_OF_CONSUMER.format(version="1.0", end_date="datetime()"),
    "reopened": "\n".join(
        (
            "CREATE (owner:ConsumerRoot)",
            _VERSION_OF_CONSUMER.format(version="1.0", end_date="datetime()"),
            _VERSION_OF_CONSUMER.format(version="2.0", end_date="NULL"),
        )
    ),
    "unversioned": "",
}


def _write(cypher: str, **params: Any) -> None:
    db.cypher_query(cypher, params)


def add_sponsor_codelist(
    uid: str,
    name: str,
    submission_value: str,
    definition: str = "A sponsor codelist.",
) -> None:
    """A codelist the sponsor coined, in a library of their own."""

    _write(
        """
        MERGE (lib:Library {name: $library}) ON CREATE SET lib.is_editable = true
        MERGE (root:CTCodelistRoot {uid: $uid})
        MERGE (lib)-[:CONTAINS_CODELIST]->(root)
        MERGE (root)-[:HAS_ATTRIBUTES_ROOT]->(ar:CTCodelistAttributesRoot)
        CREATE (ar)-[:HAS_VERSION {
            version: '1.0', status: 'Final', start_date: datetime(), end_date: NULL
        }]->(value:CTCodelistAttributesValue {
            name: $name, submission_value: $submission_value, definition: $definition
        })
        MERGE (ar)-[:LATEST]->(value)
        MERGE (ar)-[:LATEST_FINAL]->(value)
        """,
        library=SPONSOR_LIBRARY,
        uid=uid,
        name=name,
        submission_value=submission_value,
        definition=definition,
    )


def add_sponsor_term(
    codelist_uid: str,
    uid: str,
    name: str,
    submission_value: str,
    definition: str = "A sponsor term.",
    status: str = "Final",
    author: str | None = None,
) -> None:
    """A term the sponsor coined, sitting inside an existing codelist.

    `codelist_uid` is normally a **CDISC** codelist: a sponsor term extending one of those
    is the collision the assessment exists to catch, and the term's library and the
    codelist's are independent in this model.

    `status` is on the *name* half deliberately. That is the one the main API's uniqueness
    rule reads, and `Retired` is the state in which a term stops colliding.
    """

    _write(
        """
        MERGE (lib:Library {name: $library}) ON CREATE SET lib.is_editable = true
        MERGE (root:CTTermRoot {uid: $uid})
        MERGE (lib)-[:CONTAINS_TERM]->(root)
        MERGE (root)-[:HAS_NAME_ROOT]->(nr:CTTermNameRoot)
        MERGE (root)-[:HAS_ATTRIBUTES_ROOT]->(ar:CTTermAttributesRoot)
        CREATE (nr)-[:HAS_VERSION {
            version: '1.0', status: $status, start_date: datetime(), end_date: NULL,
            author_id: $author
        }]->(name_value:CTTermNameValue {
            name: $name, name_sentence_case: toLower($name)
        })
        MERGE (nr)-[:LATEST]->(name_value)
        MERGE (nr)-[:LATEST_FINAL]->(name_value)
        CREATE (ar)-[:HAS_VERSION {
            version: '1.0', status: 'Final', start_date: datetime(), end_date: NULL,
            author_id: $author
        }]->(attributes:CTTermAttributesValue {definition: $definition})
        MERGE (ar)-[:LATEST]->(attributes)
        WITH root
        MATCH (codelist:CTCodelistRoot {uid: $codelist_uid})
        MERGE (root)<-[:HAS_TERM_ROOT]-(ct:CTCodelistTerm {
            submission_value: $submission_value
        })
        CREATE (codelist)-[:HAS_TERM {start_date: datetime(), end_date: NULL}]->(ct)
        """,
        library=SPONSOR_LIBRARY,
        codelist_uid=codelist_uid,
        uid=uid,
        name=name,
        submission_value=submission_value,
        definition=definition,
        status=status,
        author=author,
    )


def use_term_in_a_study(
    codelist_uid: str, term_uid: str, version: str = "live"
) -> None:
    """Makes something depend on a term, the way everything in OSB depends on one.

    Through a `CTTermContext`, which is how activity items, unit definitions, ODM items
    and study selections all reach a term — the node carries the codelist as well, so a
    reference is always to a term *in* a codelist.

    `version` is a key of `CONSUMER_VERSIONS`: whether the consumer is still live.
    """

    _write(
        f"""
        MATCH (root:CTTermRoot {{uid: $uid}})
        MATCH (codelist:CTCodelistRoot {{uid: $codelist_uid}})
        CREATE (context:CTTermContext)
        CREATE (context)-[:HAS_SELECTED_TERM]->(root)
        CREATE (context)-[:HAS_SELECTED_CODELIST]->(codelist)
        CREATE (consumer:StudyVisit:StudySelection)-[:HAS_VISIT_TYPE]->(context)
        {CONSUMER_VERSIONS[version]}
        """,
        uid=term_uid,
        codelist_uid=codelist_uid,
    )


def use_term_in_a_study_selection(
    codelist_uid: str, term_uid: str, attached: bool = True
) -> None:
    """A real study selection: no version of its own, hanging off a `StudyValue`.

    `attached=False` is what an edit leaves behind — the superseded node, still pointing
    at the term but no longer part of any study, which is history rather than usage.
    """

    _write(
        f"""
        MATCH (root:CTTermRoot {{uid: $uid}})
        MATCH (codelist:CTCodelistRoot {{uid: $codelist_uid}})
        CREATE (context:CTTermContext)
        CREATE (context)-[:HAS_SELECTED_TERM]->(root)
        CREATE (context)-[:HAS_SELECTED_CODELIST]->(codelist)
        CREATE (selection:StudyVisit:StudySelection)-[:HAS_VISIT_TYPE]->(context)
        {"CREATE (:StudyValue)-[:HAS_STUDY_VISIT]->(selection)" if attached else ""}
        """,
        uid=term_uid,
        codelist_uid=codelist_uid,
    )


def use_term_in_an_activity_item(
    codelist_uid: str, term_uid: str, version: str = "live"
) -> None:
    """A real activity item: owned by an `ActivityInstanceValue` that carries the version.

    The item class it also hangs off is there on purpose. `HAS_ACTIVITY_ITEM` from a class
    root is a classification with no version, and must not make a closed instance's item
    look live.
    """

    _write(
        f"""
        MATCH (root:CTTermRoot {{uid: $uid}})
        MATCH (codelist:CTCodelistRoot {{uid: $codelist_uid}})
        CREATE (context:CTTermContext)
        CREATE (context)-[:HAS_SELECTED_TERM]->(root)
        CREATE (context)-[:HAS_SELECTED_CODELIST]->(codelist)
        CREATE (item:ActivityItem)-[:HAS_CT_TERM]->(context)
        CREATE (:ActivityItemClassRoot)-[:HAS_ACTIVITY_ITEM]->(item)
        CREATE (consumer:ActivityInstanceValue)-[:CONTAINS_ACTIVITY_ITEM]->(item)
        {CONSUMER_VERSIONS[version]}
        """,
        uid=term_uid,
        codelist_uid=codelist_uid,
    )


def use_term_in_a_template_root(
    codelist_uid: str, term_uid: str, version: str = "live"
) -> None:
    """A template root that carries the term itself and owns its versions."""

    end_date = "datetime()" if version == "closed" else "NULL"
    _write(
        f"""
        MATCH (root:CTTermRoot {{uid: $uid}})
        MATCH (codelist:CTCodelistRoot {{uid: $codelist_uid}})
        CREATE (context:CTTermContext)
        CREATE (context)-[:HAS_SELECTED_TERM]->(root)
        CREATE (context)-[:HAS_SELECTED_CODELIST]->(codelist)
        CREATE (template:SyntaxIndexingTemplateRoot:SyntaxTemplateRoot)
              -[:HAS_CATEGORY]->(context)
        CREATE (template)-[:HAS_VERSION {{
            version: '1.0', status: 'Final', start_date: datetime(), end_date: {end_date}
        }}]->(:SyntaxTemplateValue)
        """,
        uid=term_uid,
        codelist_uid=codelist_uid,
    )


def stop_using_term(codelist_uid: str, term_uid: str) -> None:
    """Undoes `use_term_in_a_study`, so a test can drive usage back down to zero.

    Deletes the same `CTTermContext`/`StudySelection` pair that call created, matched
    on the term and codelist it names — leaving the term root and codelist root alone.
    """

    _write(
        """
        MATCH (root:CTTermRoot {uid: $uid})<-[:HAS_SELECTED_TERM]-(context:CTTermContext)
              -[:HAS_SELECTED_CODELIST]->(:CTCodelistRoot {uid: $codelist_uid})
        OPTIONAL MATCH (consumer)-[:HAS_VISIT_TYPE]->(context)
        DETACH DELETE context, consumer
        """,
        uid=term_uid,
        codelist_uid=codelist_uid,
    )


def offer_term_as_template_parameter(codelist_uid: str, term_uid: str) -> None:
    """Wires a term up as a template parameter of its codelist, as `add_term` does.

    This one reaches the term through its *name* root, so it is invisible to any query
    that walks `CTTermRoot` — which is exactly why it is worth a fixture of its own.
    """

    _write(
        """
        MATCH (codelist:CTCodelistRoot {uid: $codelist_uid})-[:HAS_NAME_ROOT]->(cnr)
              -[:LATEST]->(codelist_name)
        MATCH (:CTTermRoot {uid: $uid})-[:HAS_NAME_ROOT]->(nr)
        SET codelist_name:TemplateParameter, nr:TemplateParameterTermRoot
        MERGE (codelist_name)-[:HAS_PARAMETER_TERM]->(nr)
        """,
        codelist_uid=codelist_uid,
        uid=term_uid,
    )


def use_term_in_a_syntax_instance(term_uid: str, version: str = "live") -> None:
    """Makes a syntax instance depend on a term through its name root.

    Unlike `HAS_PARAMETER_TERM`, which only offers the term as a parameter, this one is
    something already built on it — and it reaches the name half, so a check that walked
    `CTTermRoot` would not see it at all.
    """

    _write(
        f"""
        MATCH (:CTTermRoot {{uid: $uid}})-[:HAS_NAME_ROOT]->(nr)
        SET nr:TemplateParameterTermRoot
        CREATE (consumer:CriteriaValue:SyntaxInstanceValue)-[:USES_VALUE {{position: 1}}]->(nr)
        {CONSUMER_VERSIONS[version]}
        """,
        uid=term_uid,
    )


def use_term_name_value_in_a_syntax_instance(
    term_uid: str, version: str = "live"
) -> None:
    """Like `use_term_in_a_syntax_instance`, but reaching the name *value* node."""

    _write(
        f"""
        MATCH (:CTTermRoot {{uid: $uid}})-[:HAS_NAME_ROOT]->(:CTTermNameRoot)
              -[:HAS_VERSION]->(name_value)
        CREATE (consumer:CriteriaValue:SyntaxInstanceValue)
              -[:USES_VALUE {{position: 1}}]->(name_value)
        {CONSUMER_VERSIONS[version]}
        """,
        uid=term_uid,
    )


def add_study(
    uid: str,
    number: str,
    status: str = "DRAFT",
    package: tuple[str, str, str] | None = None,
    extends: str | None = None,
) -> None:
    """A study as the main API stores one: a root, a value and the version between them.

    `package` is `(name, effective_date, catalogue)`: the CT package its latest value is
    pinned to, through a `StudyStandardVersion`, with the catalogue that holds the package.
    """

    _write(
        """
        CREATE (root:StudyRoot {uid: $uid})
        CREATE (value:StudyValue {study_id_prefix: 'ABC', study_number: $number})
        CREATE (root)-[:HAS_VERSION {
            status: $status, start_date: datetime(), end_date: NULL
        }]->(value)
        CREATE (root)-[:LATEST]->(value)
        """,
        uid=uid,
        number=number,
        status=status,
    )
    if package:
        name, effective_date, catalogue = package
        _write(
            """
            MATCH (:StudyRoot {uid: $uid})-[:LATEST]->(value:StudyValue)
            MERGE (catalogue:CTCatalogue {name: $catalogue})
            MERGE (pkg:CTPackage {uid: $name})
              ON CREATE SET pkg.name = $name, pkg.effective_date = $effective_date
            MERGE (catalogue)-[:CONTAINS_PACKAGE]->(pkg)
            CREATE (value)-[:HAS_STUDY_STANDARD_VERSION]->(:StudySelection:StudyStandardVersion)
                  -[:HAS_CT_PACKAGE]->(pkg)
            FOREACH (_ IN CASE WHEN $extends IS NULL THEN [] ELSE [1] END |
                MERGE (base:CTPackage {uid: $extends})
                  ON CREATE SET base.name = $extends
                MERGE (pkg)-[:EXTENDS_PACKAGE]->(base)
            )
            """,
            extends=extends,
            uid=uid,
            name=name,
            effective_date=effective_date,
            catalogue=catalogue,
        )


def put_codelist_in_catalogue(codelist_uid: str, catalogue: str) -> None:
    _write(
        """
        MATCH (codelist:CTCodelistRoot {uid: $codelist_uid})
        MERGE (catalogue:CTCatalogue {name: $catalogue})
        MERGE (catalogue)-[:HAS_CODELIST]->(codelist)
        """,
        codelist_uid=codelist_uid,
        catalogue=catalogue,
    )


def add_user(user_id: str, name: str) -> None:
    _write(
        "CREATE (:User {user_id: $user_id, name: $name})", user_id=user_id, name=name
    )


def use_term_in_a_study_objective(
    study_uid: str,
    codelist_uid: str,
    term_uid: str,
    objective_name: str,
    author: str = "alice",
) -> str:
    """A study objective in the study's latest value, with the audit entry that made it.

    Returns the selection's uid. The term is reached through `HAS_OBJECTIVE_LEVEL`, and
    the objective's text sits on the library objective it selects, as in the real model.
    """

    uid = f"StudyObjective_{objective_name}"
    _write(
        """
        MATCH (root:CTTermRoot {uid: $term_uid})
        MATCH (codelist:CTCodelistRoot {uid: $codelist_uid})
        MATCH (:StudyRoot {uid: $study_uid})-[:LATEST]->(value:StudyValue)
        CREATE (context:CTTermContext)
        CREATE (context)-[:HAS_SELECTED_TERM]->(root)
        CREATE (context)-[:HAS_SELECTED_CODELIST]->(codelist)
        CREATE (selection:StudyObjective:StudySelection {uid: $uid})
              -[:HAS_OBJECTIVE_LEVEL]->(context)
        CREATE (selection)-[:HAS_SELECTED_OBJECTIVE]->(:ObjectiveValue {name: $name})
        CREATE (value)-[:HAS_STUDY_OBJECTIVE]->(selection)
        CREATE (:StudyAction:Create {author_id: $author, date: datetime()})
              -[:AFTER]->(selection)
        """,
        term_uid=term_uid,
        codelist_uid=codelist_uid,
        study_uid=study_uid,
        uid=uid,
        name=objective_name,
        author=author,
    )
    return uid


def use_term_in_a_selected_activity_instance(
    study_uid: str, codelist_uid: str, term_uid: str, instance_name: str
) -> None:
    """A live activity instance whose item carries the term, picked by a study."""

    _write(
        """
        MATCH (root:CTTermRoot {uid: $term_uid})
        MATCH (codelist:CTCodelistRoot {uid: $codelist_uid})
        MATCH (:StudyRoot {uid: $study_uid})-[:LATEST]->(value:StudyValue)
        CREATE (context:CTTermContext)
        CREATE (context)-[:HAS_SELECTED_TERM]->(root)
        CREATE (context)-[:HAS_SELECTED_CODELIST]->(codelist)
        CREATE (item:ActivityItem)-[:HAS_CT_TERM]->(context)
        CREATE (instance:ConceptValue:ActivityInstanceValue {name: $name})
              -[:CONTAINS_ACTIVITY_ITEM]->(item)
        CREATE (owner:ConceptRoot {uid: 'ActivityInstance_000001'})
              -[:HAS_VERSION {
                  version: '2.0', status: 'Final', start_date: datetime(),
                  end_date: NULL, author_id: 'bob'
              }]->(instance)
        CREATE (selection:StudyActivityInstance:StudySelection {uid: 'SAI_1'})
              -[:HAS_SELECTED_ACTIVITY_INSTANCE]->(instance)
        CREATE (value)-[:HAS_STUDY_ACTIVITY_INSTANCE]->(selection)
        """,
        term_uid=term_uid,
        codelist_uid=codelist_uid,
        study_uid=study_uid,
        name=instance_name,
    )
