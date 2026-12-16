import datetime
from dataclasses import dataclass
from typing import Any

from neomodel import db

from clinical_mdr_api import utils
from clinical_mdr_api.domain_repositories._utils.helpers import (
    acquire_write_lock_study_value,
)
from clinical_mdr_api.domain_repositories.generic_repository import (
    _manage_versioning_with_relations,
)
from clinical_mdr_api.domain_repositories.models.activities import (
    ActivityInstanceRoot,
    ActivityInstanceValue,
)
from clinical_mdr_api.domain_repositories.models.study import StudyRoot, StudyValue
from clinical_mdr_api.domain_repositories.models.study_audit_trail import (
    Create,
    Delete,
    Edit,
    StudyAction,
)
from clinical_mdr_api.domain_repositories.models.study_selections import (
    StudyStratificationFactor,
)
from clinical_mdr_api.domains.study_selections.study_selection_stratification_factor import (
    StudySelectionStratificationFactorAR,
    StudySelectionStratificationFactorVO,
    StudyStratificationLevelReferenceVO,
)
from common.exceptions import BusinessLogicException, NotFoundException
from common.utils import convert_to_datetime


@dataclass
class SelectionHistoryStratificationFactor:
    """Class for selection history items"""

    study_selection_uid: str
    study_uid: str | None
    stratification_factor_name: str | None
    stratification_factor_short_name: str | None
    stratification_factor_code: str | None
    stratification_factor_description: str | None
    activity_instance_uid: str | None
    activity_instance_name: str | None
    # Study selection Versioning
    start_date: datetime.datetime
    author_id: str
    change_type: str
    end_date: datetime.datetime | None
    order: int
    status: str | None
    accepted_version: bool | None


class StudySelectionStratificationFactorRepository:
    def _retrieves_all_data(
        self,
        study_uid: str | None = None,
        study_value_version: str | None = None,
    ) -> tuple[StudySelectionStratificationFactorVO, ...]:
        query_parameters: dict[str, Any] = {}
        if study_value_version:
            query = "MATCH (sr:StudyRoot {uid: $uid})-[:HAS_VERSION {version: $study_value_version}]->(sv:StudyValue)"
            query_parameters["study_value_version"] = study_value_version
        else:
            query = "MATCH (sr:StudyRoot {uid: $uid})-[:LATEST]->(sv:StudyValue)"
        query_parameters["uid"] = study_uid

        query += """
            MATCH (sv)-[:HAS_STUDY_STRATIFICATION_FACTOR]->(sf:StudyStratificationFactor)
            MATCH (sf)<-[:AFTER]-(sa:StudyAction)
            RETURN DISTINCT
                sr.uid AS study_uid,
                sf.uid AS study_selection_uid,
                sf.name AS stratification_factor_name,
                sf.short_name AS stratification_factor_short_name,
                sf.code AS stratification_factor_code,
                sf.description AS stratification_factor_description,
                sf.order AS order,
                sf.accepted_version AS accepted_version,
                head([
                    (sf)-[:MEASURED_BY]->(:ActivityInstanceValue)<-[:HAS_VERSION]-(air:ActivityInstanceRoot)
                    | air.uid
                ]) AS activity_instance_uid,
                head([
                    (sf)-[:MEASURED_BY]->(aiv:ActivityInstanceValue)<-[:HAS_VERSION]-(air:ActivityInstanceRoot)
                    | NOT (air)-[:LATEST_FINAL]->(aiv)
                ]) AS activity_instance_updated,
                head([
                    (sf)-[:MEASURED_BY]->(aiv:ActivityInstanceValue)
                    | aiv.name
                ]) AS activity_instance_name,
                [
                    (sf)<-[:BELONGS_TO_FACTOR]-(sl:StudyStratificationLevel)
                    WHERE (sv)-[:HAS_STUDY_STRATIFICATION_LEVEL]->(sl)
                    | {uid: sl.uid, name: sl.name, short_name: sl.short_name, order: sl.order}
                ] AS stratification_levels,
                sa.date AS start_date,
                sa.author_id AS author_id
            ORDER BY order
            """

        all_selections = []
        for selection in utils.db_result_to_list(
            db.cypher_query(query, query_parameters)
        ):
            all_selections.append(
                StudySelectionStratificationFactorVO.from_input_values(
                    author_id=selection["author_id"],
                    study_uid=selection["study_uid"],
                    name=selection["stratification_factor_name"],
                    short_name=selection["stratification_factor_short_name"],
                    code=selection["stratification_factor_code"],
                    description=selection["stratification_factor_description"],
                    study_selection_uid=selection["study_selection_uid"],
                    activity_instance_uid=selection["activity_instance_uid"],
                    activity_instance_name=selection["activity_instance_name"],
                    activity_instance_updated=bool(
                        selection["activity_instance_updated"]
                    ),
                    stratification_levels=[
                        StudyStratificationLevelReferenceVO(
                            stratification_level_uid=level["uid"],
                            name=level["name"],
                            short_name=level["short_name"],
                        )
                        for level in sorted(
                            selection["stratification_levels"] or [],
                            key=lambda level: (level["order"] is None, level["order"]),
                        )
                    ],
                    start_date=convert_to_datetime(value=selection["start_date"]),
                    accepted_version=bool(selection["accepted_version"]),
                )
            )
        return tuple(all_selections)

    def find_by_study(
        self,
        study_uid: str,
        for_update: bool = False,
        study_value_version: str | None = None,
    ) -> StudySelectionStratificationFactorAR:
        """
        Finds all the selected study stratification factors for a given study
        """
        if for_update:
            acquire_write_lock_study_value(study_uid)
        all_selections = self._retrieves_all_data(
            study_uid, study_value_version=study_value_version
        )
        selection_aggregate = (
            StudySelectionStratificationFactorAR.from_repository_values(
                study_uid=study_uid,
                study_stratification_factors_selection=all_selections,
            )
        )
        if for_update:
            selection_aggregate.repository_closure_data = all_selections
        return selection_aggregate

    @staticmethod
    def _get_audit_node(
        study_selection: StudySelectionStratificationFactorAR, study_selection_uid: str
    ) -> StudyAction:
        all_current_ids = [
            item.study_selection_uid
            for item in study_selection.study_stratification_factors_selection
        ]
        all_closure_ids = [
            item.study_selection_uid for item in study_selection.repository_closure_data
        ]
        if study_selection_uid in all_current_ids:
            if study_selection_uid in all_closure_ids:
                return Edit()
            return Create()
        return Delete()

    @staticmethod
    def stratification_factor_exists_by(
        db_property: str,
        value: str,
        stratification_factor_vo: StudySelectionStratificationFactorVO,
    ) -> bool:
        kwarg_value = getattr(stratification_factor_vo, value)
        return (
            StudyStratificationFactor.nodes.has(study_value=True)
            .filter(
                uid__ne=stratification_factor_vo.study_selection_uid,
                study_value__latest_value__uid=stratification_factor_vo.study_uid,
            )
            .get_or_none(**{db_property: kwarg_value})
            is not None
        )

    def save(
        self, study_selection: StudySelectionStratificationFactorAR, author_id: str
    ) -> None:
        """
        Persist the set of selected study stratification factors from the aggregate to the database
        """
        assert study_selection.repository_closure_data is not None

        closure_data = study_selection.repository_closure_data
        closure_data_length = len(closure_data)

        study_root_node = StudyRoot.nodes.get(uid=study_selection.study_uid)
        latest_study_value_node = study_root_node.latest_value.single()

        BusinessLogicException.raise_if(
            study_root_node.latest_locked.get_or_none() == latest_study_value_node,
            msg="You cannot add or reorder a study selection when the study is in a locked state.",
        )

        selections_to_remove = []
        selections_to_add = []

        # check if object is removed from the selection list - delete have been called
        if len(closure_data) > len(
            study_selection.study_stratification_factors_selection
        ):
            for idx, closure_item in enumerate(closure_data, start=1):
                if (
                    closure_item
                    not in study_selection.study_stratification_factors_selection
                ):
                    selections_to_remove.append((idx, closure_item))

        # start=1 as order starts at 1 not at 0
        for order, selection in enumerate(
            study_selection.study_stratification_factors_selection, start=1
        ):
            if closure_data_length > order - 1:
                if selection is not closure_data[order - 1]:
                    for closure_item in closure_data:
                        if (
                            selection.study_selection_uid
                            == closure_item.study_selection_uid
                        ):
                            selections_to_remove.append((order, closure_item))
                            selections_to_add.append((order, selection))
                            break
            else:
                selections_to_add.append((order, selection))

        audit_trail_nodes = {}
        last_nodes = {}

        for order, selection in selections_to_remove:
            last_study_selection_node = (
                latest_study_value_node.has_study_stratification_factor.get(
                    uid=selection.study_selection_uid
                )
            )
            audit_node = self._get_audit_node(
                study_selection, selection.study_selection_uid
            )
            self._remove_old_selection_if_exists(study_selection.study_uid, selection)
            audit_trail_nodes[selection.study_selection_uid] = audit_node
            last_nodes[selection.study_selection_uid] = last_study_selection_node
            if isinstance(audit_node, Delete):
                self._add_new_selection(
                    study_root=study_root_node,
                    latest_study_value_node=latest_study_value_node,
                    order=order,
                    selection=selection,
                    audit_node=audit_node,
                    for_deletion=True,
                    before_node=last_study_selection_node,
                )

        for order, selection in selections_to_add:
            last_study_selection_node = None
            if selection.study_selection_uid in audit_trail_nodes:
                audit_node = audit_trail_nodes[selection.study_selection_uid]
                last_study_selection_node = last_nodes[selection.study_selection_uid]
            else:
                audit_node = Create()
            self._add_new_selection(
                study_root=study_root_node,
                latest_study_value_node=latest_study_value_node,
                order=order,
                selection=selection,
                audit_node=audit_node,
                for_deletion=False,
                before_node=last_study_selection_node,
            )

    @staticmethod
    def _remove_old_selection_if_exists(
        study_uid: str, study_selection: StudySelectionStratificationFactorVO
    ) -> None:
        """
        A removal only detaches the selection from the study value node, the node
        itself is kept so that the full audit trail stays available in the database.
        """
        db.cypher_query(
            """
            MATCH (:StudyRoot { uid: $study_uid})-[:LATEST]->(:StudyValue)-[rel:HAS_STUDY_STRATIFICATION_FACTOR]->(:StudyStratificationFactor { uid: $selection_uid})
            DELETE rel
            """,
            {
                "study_uid": study_uid,
                "selection_uid": study_selection.study_selection_uid,
            },
        )

    @staticmethod
    def _add_new_selection(
        study_root: StudyRoot,
        latest_study_value_node: StudyValue,
        order: int,
        selection: StudySelectionStratificationFactorVO,
        audit_node: StudyAction,
        for_deletion: bool = False,
        before_node: StudyStratificationFactor | None = None,
    ) -> None:
        study_stratification_factor_node = StudyStratificationFactor(
            order=order,
            uid=selection.study_selection_uid,
            accepted_version=selection.accepted_version,
            name=selection.name,
            short_name=selection.short_name,
            code=selection.code,
            description=selection.description,
        ).save()

        if not for_deletion:
            latest_study_value_node.has_study_stratification_factor.connect(
                study_stratification_factor_node
            )

        if selection.activity_instance_uid:
            activity_instance_root = ActivityInstanceRoot.nodes.get_or_none(
                uid=selection.activity_instance_uid
            )
            activity_instance_value = (
                activity_instance_root.latest_final.get_or_none()
                if activity_instance_root
                else None
            )
            NotFoundException.raise_if(
                activity_instance_value is None,
                "Final Activity Instance",
                selection.activity_instance_uid,
            )
            study_stratification_factor_node.measured_by.connect(
                activity_instance_value
            )

        # The activity instance is connected above. The levels of the factor
        # (incoming BELONGS_TO_FACTOR) are carried over from the previous node by the copy.
        _manage_versioning_with_relations(
            study_root=study_root,
            action_type=type(audit_node),
            before=before_node,
            after=study_stratification_factor_node,
            exclude_relationships=[ActivityInstanceValue],
            author_id=selection.author_id,
        )

    def generate_uid(self) -> str:
        return StudyStratificationFactor.get_next_free_uid_and_increment_counter()

    def find_selection_history(
        self, study_uid: str, study_selection_uid: str | None = None
    ) -> list[SelectionHistoryStratificationFactor]:
        """
        Returns all versions of the study stratification factors of a study.
        Optionally a specific selection uid is given to see only that selection.
        """
        if study_selection_uid:
            cypher = """
                MATCH (sr:StudyRoot { uid: $study_uid})-[:AUDIT_TRAIL]->(:StudyAction)-[:BEFORE|AFTER]->(sa:StudyStratificationFactor { uid: $study_selection_uid})
                WITH sa
                MATCH (sa)-[:AFTER|BEFORE*0..]-(all_sf:StudyStratificationFactor)
                WITH DISTINCT all_sf
                """
        else:
            cypher = """
                MATCH (sr:StudyRoot { uid: $study_uid})-[:AUDIT_TRAIL]->(:StudyAction)-[:BEFORE|AFTER]->(all_sf:StudyStratificationFactor)
                WITH DISTINCT all_sf
                """
        audit_trail = db.cypher_query(
            cypher + """
            MATCH (all_sf)<-[:AFTER]-(asa:StudyAction)
            OPTIONAL MATCH (all_sf)<-[:BEFORE]-(bsa:StudyAction)
            WITH all_sf, asa, bsa
            ORDER BY all_sf.uid, asa.date DESC
            RETURN
                all_sf.uid AS study_selection_uid,
                all_sf.name AS stratification_factor_name,
                all_sf.short_name AS stratification_factor_short_name,
                all_sf.code AS stratification_factor_code,
                all_sf.description AS stratification_factor_description,
                all_sf.order AS order,
                all_sf.accepted_version AS accepted_version,
                head([(all_sf)-[:MEASURED_BY]->(:ActivityInstanceValue)<-[:HAS_VERSION]-(air:ActivityInstanceRoot) | air.uid]) AS activity_instance_uid,
                head([(all_sf)-[:MEASURED_BY]->(aiv:ActivityInstanceValue) | aiv.name]) AS activity_instance_name,
                asa.date AS start_date,
                asa.author_id AS author_id,
                labels(asa) AS change_type,
                bsa.date AS end_date
            """,
            {"study_uid": study_uid, "study_selection_uid": study_selection_uid},
        )
        result = []
        for res in utils.db_result_to_list(audit_trail):
            change_type = ""
            for action in res["change_type"]:
                if "StudyAction" not in action:
                    change_type = action
            end_date = (
                convert_to_datetime(value=res["end_date"]) if res["end_date"] else None
            )
            result.append(
                SelectionHistoryStratificationFactor(
                    study_selection_uid=res["study_selection_uid"],
                    study_uid=study_uid,
                    stratification_factor_name=res["stratification_factor_name"],
                    stratification_factor_short_name=res[
                        "stratification_factor_short_name"
                    ],
                    stratification_factor_code=res["stratification_factor_code"],
                    stratification_factor_description=res[
                        "stratification_factor_description"
                    ],
                    activity_instance_uid=res["activity_instance_uid"],
                    activity_instance_name=res["activity_instance_name"],
                    start_date=convert_to_datetime(value=res["start_date"]),
                    author_id=res["author_id"],
                    change_type=change_type,
                    end_date=end_date,
                    accepted_version=res["accepted_version"],
                    status=None,
                    order=res["order"],
                )
            )
        return result

    def close(self) -> None:
        # Our repository guidelines state that repos should have a close method
        # But nothing needs to be done in this one
        pass
