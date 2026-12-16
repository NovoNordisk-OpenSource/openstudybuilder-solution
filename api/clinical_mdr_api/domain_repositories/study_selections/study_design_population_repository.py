"""Repository for study design populations."""

import logging
from typing import Any

from neomodel import db

from clinical_mdr_api import utils
from clinical_mdr_api.domain_repositories._utils.helpers import (
    acquire_write_lock_study_value,
)
from clinical_mdr_api.domain_repositories.generic_repository import (
    _manage_versioning_with_relations,
)
from clinical_mdr_api.domain_repositories.models.activities import ActivityInstanceRoot
from clinical_mdr_api.domain_repositories.models.study import StudyRoot, StudyValue
from clinical_mdr_api.domain_repositories.models.study_audit_trail import (
    Create,
    Delete,
    Edit,
)
from clinical_mdr_api.domain_repositories.models.study_selections import (
    StudyDesignPopulation as StudyDesignPopulationNeomodel,
)
from clinical_mdr_api.domains.study_selections.study_design_population import (
    StudyDesignPopulationHistoryVO,
    StudyDesignPopulationType,
    StudyDesignPopulationVO,
)
from common import exceptions

log = logging.getLogger(__name__)


class StudyDesignPopulationRepository:
    """
    Repository responsible for persisting and restoring StudyDesignPopulation
    study selections (as ``StudyDesignPopulationVO``) via the
    ``HAS_STUDY_DESIGN_POPULATION`` relationship, following the standard OSB
    study-selection versioning model (see ``_manage_versioning_with_relations``).
    """

    def __init__(self, author_id: str | None = None):
        self.author_id = author_id

    def find_all_by_study(
        self,
        study_uid: str,
        study_value_version: str | None = None,
    ) -> list[StudyDesignPopulationVO]:
        """
        Return the list of ``StudyDesignPopulationVO`` for every
        StudyDesignPopulation that belongs to the given study, ordered by
        ``order``.

        When *study_value_version* is provided the query targets the matching
        released/locked snapshot (``HAS_VERSION`` relationship, matched only on
        ``version`` so that LOCKED study snapshots can be retrieved too);
        otherwise it targets the current draft (``LATEST`` relationship).
        """
        if study_value_version:
            query = """
                MATCH (sr:StudyRoot {uid: $study_uid})
                    -[:HAS_VERSION {version: $study_value_version}]
                    ->(sv:StudyValue)
                    -[:HAS_STUDY_DESIGN_POPULATION]
                    ->(sdp:StudyDesignPopulation)
                MATCH (sdp)<-[:AFTER]-(sa:StudyAction)
                OPTIONAL MATCH (sv)-[:HAS_STUDY_COHORT]->(sc:StudyCohort)-[:STUDY_COHORT_HAS_DESIGN_POPULATION]->(:StudyDesignPopulation {uid: sdp.uid})
                WITH sv, sdp, sa, [c IN collect(DISTINCT {uid: sc.uid, name: sc.name}) WHERE c.uid IS NOT NULL] AS study_cohorts
                OPTIONAL MATCH (sdp)-[:STUDY_DESIGN_POPULATION_HAS_ACTIVITY_INSTANCE]->(aiv:ActivityInstanceValue)<-[:HAS_VERSION]-(air:ActivityInstanceRoot)
                WITH sdp, sa, study_cohorts, head(collect(DISTINCT {uid: air.uid, name: aiv.name, is_updated: aiv IS NOT NULL AND NOT (air)-[:LATEST_FINAL]->(aiv)})) AS activity_instance
                RETURN DISTINCT
                    sdp.uid              AS uid,
                    sdp.group_id         AS group_id,
                    sdp.name             AS name,
                    sdp.definition       AS definition,
                    sdp.notes            AS notes,
                    sdp.population_type  AS population_type,
                    study_cohorts         AS study_cohorts,
                    activity_instance.uid  AS activity_instance_uid,
                    activity_instance.name AS activity_instance_name,
                    activity_instance.is_updated AS activity_instance_updated,
                    sdp.order            AS order,
                    sdp.accepted_version AS accepted_version,
                    sa.date              AS start_date,
                    sa.author_id         AS author_id
                ORDER BY sdp.order
            """
            params: dict[str, Any] = {
                "study_uid": study_uid,
                "study_value_version": study_value_version,
            }
        else:
            query = """
                MATCH (sr:StudyRoot {uid: $study_uid})
                    -[:LATEST]
                    ->(sv:StudyValue)
                    -[:HAS_STUDY_DESIGN_POPULATION]
                    ->(sdp:StudyDesignPopulation)
                MATCH (sdp)<-[:AFTER]-(sa:StudyAction)
                OPTIONAL MATCH (sv)-[:HAS_STUDY_COHORT]->(sc:StudyCohort)-[:STUDY_COHORT_HAS_DESIGN_POPULATION]->(:StudyDesignPopulation {uid: sdp.uid})
                WITH sv, sdp, sa, [c IN collect(DISTINCT {uid: sc.uid, name: sc.name}) WHERE c.uid IS NOT NULL] AS study_cohorts
                OPTIONAL MATCH (sdp)-[:STUDY_DESIGN_POPULATION_HAS_ACTIVITY_INSTANCE]->(aiv:ActivityInstanceValue)<-[:HAS_VERSION]-(air:ActivityInstanceRoot)
                WITH sdp, sa, study_cohorts, head(collect(DISTINCT {uid: air.uid, name: aiv.name, is_updated: aiv IS NOT NULL AND NOT (air)-[:LATEST_FINAL]->(aiv)})) AS activity_instance
                RETURN
                    sdp.uid              AS uid,
                    sdp.group_id         AS group_id,
                    sdp.name             AS name,
                    sdp.definition       AS definition,
                    sdp.notes            AS notes,
                    sdp.population_type  AS population_type,
                    study_cohorts         AS study_cohorts,
                    activity_instance.uid  AS activity_instance_uid,
                    activity_instance.name AS activity_instance_name,
                    activity_instance.is_updated AS activity_instance_updated,
                    sdp.order            AS order,
                    sdp.accepted_version AS accepted_version,
                    sa.date              AS start_date,
                    sa.author_id         AS author_id
                ORDER BY sdp.order
            """
            params = {"study_uid": study_uid}

        result, _ = db.cypher_query(query, params)
        rows = utils.db_result_to_list((result, _))
        return [self._row_to_vo(row, study_uid=study_uid) for row in rows]

    def find_cohort_data_response_values(
        self, study_uid: str, population_uid: str
    ) -> list[dict[str, str]]:
        """Cohorts linked to a population that have a Data Response Value set."""
        rows, _ = db.cypher_query(
            """
            MATCH (:StudyRoot {uid: $study_uid})-[:LATEST]->(sv:StudyValue)
                -[:HAS_STUDY_COHORT]->(sc:StudyCohort)
                -[:STUDY_COHORT_HAS_DESIGN_POPULATION]->
                (:StudyDesignPopulation {uid: $population_uid})
            MATCH (sc)-[:HAS_DATA_RESPONSE_VALUE]->(:CTTermContext)-[:HAS_SELECTED_TERM]->(term:CTTermRoot)
            OPTIONAL MATCH (term)-[:HAS_NAME_ROOT]->(:CTTermNameRoot)
                -[:LATEST]->(name_value:CTTermNameValue)
            RETURN DISTINCT sc.uid AS cohort_uid, sc.name AS cohort_name,
                term.uid AS term_uid, name_value.name AS term_name
            ORDER BY cohort_uid
            """,
            {"study_uid": study_uid, "population_uid": population_uid},
        )
        return [
            {
                "cohort_uid": row[0],
                "cohort_name": row[1],
                "term_uid": row[2],
                "term_name": row[3],
            }
            for row in rows
        ]

    def find_linked_criteria_uids(
        self, study_uid: str, population_uid: str
    ) -> list[str]:
        rows, _ = db.cypher_query(
            """
            MATCH (:StudyRoot {uid: $study_uid})-[:LATEST]->(sv:StudyValue)
                -[:HAS_STUDY_CRITERIA]->(sc:StudyCriteria)
                -[:HAS_STUDY_DESIGN_POPULATION]->
                (:StudyDesignPopulation {uid: $population_uid})
            RETURN DISTINCT sc.uid AS criteria_uid
            ORDER BY criteria_uid
            """,
            {"study_uid": study_uid, "population_uid": population_uid},
        )
        return [row[0] for row in rows]

    @staticmethod
    def _row_to_vo(row: dict[str, Any], study_uid: str) -> StudyDesignPopulationVO:
        return StudyDesignPopulationVO(
            uid=row["uid"],
            study_uid=study_uid,
            group_id=row["group_id"],
            name=row["name"],
            definition=row["definition"],
            notes=row["notes"],
            population_type=StudyDesignPopulationType(
                row.get("population_type") or StudyDesignPopulationType.GENERAL
            ),
            order=row["order"],
            author_id=row["author_id"],
            start_date=row["start_date"],
            accepted_version=bool(row.get("accepted_version")),
            study_cohorts=row.get("study_cohorts") or [],
            activity_instance_uid=row.get("activity_instance_uid"),
            activity_instance_name=row.get("activity_instance_name"),
            activity_instance_updated=bool(row.get("activity_instance_updated")),
        )

    @staticmethod
    def _row_to_history_vo(
        row: dict[str, Any], study_uid: str
    ) -> StudyDesignPopulationHistoryVO:
        return StudyDesignPopulationHistoryVO(
            uid=row["uid"],
            study_uid=study_uid,
            group_id=row["group_id"],
            name=row["name"],
            definition=row["definition"],
            notes=row["notes"],
            population_type=StudyDesignPopulationType(
                row.get("population_type") or StudyDesignPopulationType.GENERAL
            ),
            order=row["order"],
            author_id=row["author_id"],
            start_date=row["start_date"],
            change_type=row["change_type"],
            status=row.get("status"),
            end_date=row.get("end_date"),
        )

    def find_by_uid(
        self,
        study_uid: str,
        population_uid: str,
        study_value_version: str | None = None,
    ) -> StudyDesignPopulationVO | None:
        """
        Direct single-node lookup of a StudyDesignPopulation with the given
        uid within the study, returned as a ``StudyDesignPopulationVO``, or
        ``None`` if not found.

        When *study_value_version* is provided the query targets the matching
        released/locked snapshot (``HAS_VERSION`` relationship, matched only on
        ``version`` so that LOCKED study snapshots can be retrieved too);
        otherwise it targets the current draft (``LATEST`` relationship).
        """
        if study_value_version:
            query = """
                MATCH (sr:StudyRoot {uid: $study_uid})
                    -[:HAS_VERSION {version: $study_value_version}]
                    ->(sv:StudyValue)
                    -[:HAS_STUDY_DESIGN_POPULATION]
                    ->(sdp:StudyDesignPopulation {uid: $population_uid})
                MATCH (sdp)<-[:AFTER]-(sa:StudyAction)
                OPTIONAL MATCH (sv)-[:HAS_STUDY_COHORT]->(sc:StudyCohort)-[:STUDY_COHORT_HAS_DESIGN_POPULATION]->(:StudyDesignPopulation {uid: sdp.uid})
                WITH sv, sdp, sa, [c IN collect(DISTINCT {uid: sc.uid, name: sc.name}) WHERE c.uid IS NOT NULL] AS study_cohorts
                OPTIONAL MATCH (sdp)-[:STUDY_DESIGN_POPULATION_HAS_ACTIVITY_INSTANCE]->(aiv:ActivityInstanceValue)<-[:HAS_VERSION]-(air:ActivityInstanceRoot)
                WITH sdp, sa, study_cohorts, head(collect(DISTINCT {uid: air.uid, name: aiv.name, is_updated: aiv IS NOT NULL AND NOT (air)-[:LATEST_FINAL]->(aiv)})) AS activity_instance
                RETURN
                    sdp.uid              AS uid,
                    sdp.group_id         AS group_id,
                    sdp.name             AS name,
                    sdp.definition       AS definition,
                    sdp.notes            AS notes,
                    sdp.population_type  AS population_type,
                    study_cohorts         AS study_cohorts,
                    activity_instance.uid  AS activity_instance_uid,
                    activity_instance.name AS activity_instance_name,
                    activity_instance.is_updated AS activity_instance_updated,
                    sdp.order            AS order,
                    sdp.accepted_version AS accepted_version,
                    sa.date              AS start_date,
                    sa.author_id         AS author_id
            """
            params: dict[str, Any] = {
                "study_uid": study_uid,
                "population_uid": population_uid,
                "study_value_version": study_value_version,
            }
        else:
            query = """
                MATCH (sr:StudyRoot {uid: $study_uid})
                    -[:LATEST]
                    ->(sv:StudyValue)
                    -[:HAS_STUDY_DESIGN_POPULATION]
                    ->(sdp:StudyDesignPopulation {uid: $population_uid})
                MATCH (sdp)<-[:AFTER]-(sa:StudyAction)
                OPTIONAL MATCH (sv)-[:HAS_STUDY_COHORT]->(sc:StudyCohort)-[:STUDY_COHORT_HAS_DESIGN_POPULATION]->(:StudyDesignPopulation {uid: sdp.uid})
                WITH sv, sdp, sa, [c IN collect(DISTINCT {uid: sc.uid, name: sc.name}) WHERE c.uid IS NOT NULL] AS study_cohorts
                OPTIONAL MATCH (sdp)-[:STUDY_DESIGN_POPULATION_HAS_ACTIVITY_INSTANCE]->(aiv:ActivityInstanceValue)<-[:HAS_VERSION]-(air:ActivityInstanceRoot)
                WITH sdp, sa, study_cohorts, head(collect(DISTINCT {uid: air.uid, name: aiv.name, is_updated: aiv IS NOT NULL AND NOT (air)-[:LATEST_FINAL]->(aiv)})) AS activity_instance
                RETURN
                    sdp.uid              AS uid,
                    sdp.group_id         AS group_id,
                    sdp.name             AS name,
                    sdp.definition       AS definition,
                    sdp.notes            AS notes,
                    sdp.population_type  AS population_type,
                    study_cohorts         AS study_cohorts,
                    activity_instance.uid  AS activity_instance_uid,
                    activity_instance.name AS activity_instance_name,
                    activity_instance.is_updated AS activity_instance_updated,
                    sdp.order            AS order,
                    sdp.accepted_version AS accepted_version,
                    sa.date              AS start_date,
                    sa.author_id         AS author_id
            """
            params = {"study_uid": study_uid, "population_uid": population_uid}

        result, _ = db.cypher_query(query, params)
        rows = utils.db_result_to_list((result, _))

        if not rows:
            log.warning(
                "StudyDesignPopulation with uid=%s not found for study_uid=%s",
                population_uid,
                study_uid,
            )
            return None

        return self._row_to_vo(rows[0], study_uid=study_uid)

    def get_all_audit_trail(
        self,
        study_uid: str,
        population_uid: str,
    ) -> list[StudyDesignPopulationHistoryVO]:
        query = """
            MATCH (sr:StudyRoot {uid: $study_uid})
                -[:AUDIT_TRAIL]->(action:StudyAction)
                -[:AFTER]->(after:StudyDesignPopulation)
            WHERE after.uid = $population_uid
                OR (after)-[:AFTER|BEFORE*1..]-(:StudyDesignPopulation {uid: $population_uid})
            OPTIONAL MATCH (after)<-[:BEFORE]-(end_action:StudyAction)
            RETURN
                after.uid        AS uid,
                after.group_id   AS group_id,
                after.name       AS name,
                after.definition AS definition,
                after.notes      AS notes,
                after.population_type AS population_type,
                after.order      AS order,
                head([lbl IN labels(action) WHERE lbl IN ['Create', 'Edit', 'Delete']]) AS change_type,
                action.date      AS start_date,
                action.status    AS status,
                action.author_id AS author_id,
                end_action.date  AS end_date
            ORDER BY action.date DESC
        """
        params: dict[str, Any] = {
            "study_uid": study_uid,
            "population_uid": population_uid,
        }
        result, _ = db.cypher_query(query, params)
        rows = utils.db_result_to_list((result, _))
        return [self._row_to_history_vo(row, study_uid=study_uid) for row in rows]

    def get_all_audit_trail_for_study(
        self,
        study_uid: str,
    ) -> list[StudyDesignPopulationHistoryVO]:
        query = """
            MATCH (sr:StudyRoot {uid: $study_uid})
                -[:AUDIT_TRAIL]->(action:StudyAction)
                -[:AFTER]->(after:StudyDesignPopulation)
            OPTIONAL MATCH (after)<-[:BEFORE]-(end_action:StudyAction)
            RETURN
                after.uid        AS uid,
                after.group_id   AS group_id,
                after.name       AS name,
                after.definition AS definition,
                after.notes      AS notes,
                after.population_type AS population_type,
                after.order      AS order,
                head([lbl IN labels(action) WHERE lbl IN ['Create', 'Edit', 'Delete']]) AS change_type,
                action.date      AS start_date,
                action.status    AS status,
                action.author_id AS author_id,
                end_action.date  AS end_date
            ORDER BY after.uid, action.date DESC
        """
        params: dict[str, Any] = {"study_uid": study_uid}
        result, _ = db.cypher_query(query, params)
        rows = utils.db_result_to_list((result, _))
        return [self._row_to_history_vo(row, study_uid=study_uid) for row in rows]

    def save(
        self,
        population: StudyDesignPopulationVO,
        delete_flag: bool = False,
    ) -> StudyDesignPopulationVO | None:
        """
        Persist a StudyDesignPopulationVO, following the standard OSB
        create/edit/delete before/after versioning model.

        * ``population.uid is None`` -> creates a new StudyDesignPopulation.
        * ``population.uid`` set and ``delete_flag`` False -> edits it.
        * ``population.uid`` set and ``delete_flag`` True -> soft-deletes it
          (a "tombstone" version is created and disconnected from StudyValue).
        """
        if population.uid is not None:
            if delete_flag:
                self._update(population, create=False, delete=True)
                return None
            return self._update(population, create=False)
        return self._update(population, create=True)

    def _update(
        self,
        item: StudyDesignPopulationVO,
        create: bool = False,
        delete: bool = False,
    ) -> StudyDesignPopulationVO:
        acquire_write_lock_study_value(item.study_uid)

        study_root: StudyRoot = StudyRoot.nodes.get_or_none(uid=item.study_uid)
        exceptions.NotFoundException.raise_if_not(
            study_root,
            "Study",
            item.study_uid,
        )

        study_value: StudyValue = study_root.latest_value.get_or_none()
        exceptions.ValidationException.raise_if(
            study_value is None, msg="Study doesn't have draft version."
        )

        new_node = StudyDesignPopulationNeomodel(
            accepted_version=item.accepted_version,
            order=item.order,
            group_id=item.group_id,
            name=item.name,
            definition=item.definition,
            notes=item.notes,
            population_type=item.population_type.value,
        )
        if item.uid is not None:
            new_node.uid = item.uid
        new_node.save()
        if item.uid is None:
            item.uid = new_node.uid

        if item.activity_instance_uid:
            activity_instance_root = ActivityInstanceRoot.nodes.get_or_none(
                uid=item.activity_instance_uid
            )
            activity_instance_value = (
                activity_instance_root.latest_final.get_or_none()
                if activity_instance_root
                else None
            )
            exceptions.NotFoundException.raise_if(
                activity_instance_value is None,
                "Final Activity Instance",
                item.activity_instance_uid,
            )
            new_node.has_activity_instance.connect(activity_instance_value)
            item.activity_instance_name = activity_instance_value.name
        else:
            item.activity_instance_name = None

        exclude_relationships = [
            StudyDesignPopulationNeomodel.has_activity_instance,
        ]

        if create:
            log.info(
                "Creating StudyDesignPopulation uid=%s for study_uid=%s",
                item.uid,
                item.study_uid,
            )
            _manage_versioning_with_relations(
                study_root=study_root,
                action_type=Create,
                before=None,
                after=new_node,
                author_id=self.author_id,
            )
            study_value.has_study_design_population.connect(new_node)
        else:
            previous_item = study_value.has_study_design_population.get_or_none(
                uid=item.uid
            )
            exceptions.NotFoundException.raise_if_not(
                previous_item,
                "StudyDesignPopulation",
                item.uid,
            )
            if not delete:
                log.info(
                    "Updating StudyDesignPopulation uid=%s for study_uid=%s",
                    item.uid,
                    item.study_uid,
                )
                _manage_versioning_with_relations(
                    study_root=study_root,
                    action_type=Edit,
                    before=previous_item,
                    after=new_node,
                    exclude_relationships=exclude_relationships,
                    author_id=self.author_id,
                )
                study_value.has_study_design_population.connect(new_node)
            else:
                log.info(
                    "Deleting StudyDesignPopulation uid=%s for study_uid=%s",
                    item.uid,
                    item.study_uid,
                )
                _manage_versioning_with_relations(
                    study_root=study_root,
                    action_type=Delete,
                    before=previous_item,
                    after=new_node,
                    exclude_relationships=exclude_relationships,
                    author_id=self.author_id,
                )

        return item
