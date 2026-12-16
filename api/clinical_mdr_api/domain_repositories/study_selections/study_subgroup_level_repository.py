import datetime
from dataclasses import dataclass
from typing import Any

from neomodel import db

from clinical_mdr_api import utils
from clinical_mdr_api.domain_repositories._utils.helpers import (
    acquire_write_lock_study_value,
)
from clinical_mdr_api.domain_repositories.controlled_terminologies.ct_codelist_attributes_repository import (
    CTCodelistAttributesRepository,
)
from clinical_mdr_api.domain_repositories.generic_repository import (
    _manage_versioning_with_relations,
)
from clinical_mdr_api.domain_repositories.models.controlled_terminology import (
    CTTermContext,
    CTTermRoot,
)
from clinical_mdr_api.domain_repositories.models.study import StudyRoot, StudyValue
from clinical_mdr_api.domain_repositories.models.study_audit_trail import (
    Create,
    Delete,
    Edit,
    StudyAction,
)
from clinical_mdr_api.domain_repositories.models.study_selections import (
    StudySubgroupFactor,
    StudySubgroupLevel,
)
from clinical_mdr_api.domains.study_selections.study_selection_subgroup_level import (
    StudySelectionSubgroupLevelAR,
    StudySelectionSubgroupLevelVO,
)
from common.exceptions import BusinessLogicException, NotFoundException
from common.utils import convert_to_datetime


@dataclass
class SelectionHistorySubgroupLevel:
    """Class for selection history items"""

    study_selection_uid: str
    study_uid: str | None
    subgroup_level_name: str | None
    subgroup_level_short_name: str | None
    subgroup_level_code: str | None
    subgroup_level_description: str | None
    subgroup_factor_uid: str | None
    data_response_value_uid: str | None
    data_response_value_name: str | None
    # Study selection Versioning
    start_date: datetime.datetime
    author_id: str
    change_type: str
    end_date: datetime.datetime | None
    order: int
    status: str | None
    accepted_version: bool | None


class StudySelectionSubgroupLevelRepository:
    def _retrieves_all_data(
        self,
        study_uid: str | None = None,
        study_value_version: str | None = None,
    ) -> tuple[StudySelectionSubgroupLevelVO, ...]:
        query_parameters: dict[str, Any] = {}
        if study_value_version:
            query = "MATCH (sr:StudyRoot {uid: $uid})-[:HAS_VERSION {version: $study_value_version}]->(sv:StudyValue)"
            query_parameters["study_value_version"] = study_value_version
        else:
            query = "MATCH (sr:StudyRoot {uid: $uid})-[:LATEST]->(sv:StudyValue)"
        query_parameters["uid"] = study_uid

        query += """
            MATCH (sv)-[:HAS_STUDY_SUBGROUP_LEVEL]->(sl:StudySubgroupLevel)
            MATCH (sl)<-[:AFTER]-(sa:StudyAction)
            WITH sr, sv, sl, sa,
                head([
                    (sl)-[:BELONGS_TO_FACTOR]->(linked:StudySubgroupFactor)
                    WHERE (sv)-[:HAS_STUDY_SUBGROUP_FACTOR]->(linked)
                    | linked.uid
                ]) AS subgroup_factor_uid
            RETURN DISTINCT
                sr.uid AS study_uid,
                sl.uid AS study_selection_uid,
                sl.name AS subgroup_level_name,
                sl.short_name AS subgroup_level_short_name,
                sl.code AS subgroup_level_code,
                sl.description AS subgroup_level_description,
                sl.order AS order,
                sl.accepted_version AS accepted_version,
                subgroup_factor_uid,
                head([
                    (sl)-[:HAS_DATA_RESPONSE_VALUE]->(:CTTermContext)-[:HAS_SELECTED_TERM]->(term:CTTermRoot)
                    | term.uid
                ]) AS data_response_value_uid,
                head([
                    (sl)-[:HAS_DATA_RESPONSE_VALUE]->(:CTTermContext)-[:HAS_SELECTED_TERM]->(:CTTermRoot)
                        -[:HAS_NAME_ROOT]->(:CTTermNameRoot)-[:LATEST]->(name_value:CTTermNameValue)
                    | name_value.name
                ]) AS data_response_value_name,
                head([
                    (sl)-[:HAS_DATA_RESPONSE_VALUE]->(:CTTermContext)-[:HAS_SELECTED_CODELIST]->(codelist:CTCodelistRoot)
                    | codelist.uid
                ]) AS data_response_value_codelist_uid,
                sa.date AS start_date,
                sa.author_id AS author_id
            ORDER BY order
            """

        all_selections = []
        for selection in utils.db_result_to_list(
            db.cypher_query(query, query_parameters)
        ):
            has_factor = bool(selection["subgroup_factor_uid"])
            all_selections.append(
                StudySelectionSubgroupLevelVO.from_input_values(
                    author_id=selection["author_id"],
                    study_uid=selection["study_uid"],
                    name=selection["subgroup_level_name"],
                    short_name=selection["subgroup_level_short_name"],
                    code=selection["subgroup_level_code"],
                    description=selection["subgroup_level_description"],
                    study_selection_uid=selection["study_selection_uid"],
                    subgroup_factor_uid=selection["subgroup_factor_uid"],
                    # a data response value only has a meaning together with a factor
                    data_response_value_uid=(
                        selection["data_response_value_uid"] if has_factor else None
                    ),
                    data_response_value_name=(
                        selection["data_response_value_name"] if has_factor else None
                    ),
                    data_response_value_codelist_uid=(
                        selection["data_response_value_codelist_uid"]
                        if has_factor
                        else None
                    ),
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
    ) -> StudySelectionSubgroupLevelAR:
        """
        Finds all the selected study subgroup levels for a given study
        """
        if for_update:
            acquire_write_lock_study_value(study_uid)
        all_selections = self._retrieves_all_data(
            study_uid, study_value_version=study_value_version
        )
        selection_aggregate = StudySelectionSubgroupLevelAR.from_repository_values(
            study_uid=study_uid, study_subgroup_levels_selection=all_selections
        )
        if for_update:
            selection_aggregate.repository_closure_data = all_selections
        return selection_aggregate

    @staticmethod
    def _get_audit_node(
        study_selection: StudySelectionSubgroupLevelAR, study_selection_uid: str
    ) -> StudyAction:
        all_current_ids = [
            item.study_selection_uid
            for item in study_selection.study_subgroup_levels_selection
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
    def subgroup_level_exists_by(
        db_property: str, value: str, subgroup_level_vo: StudySelectionSubgroupLevelVO
    ) -> bool:
        kwarg_value = getattr(subgroup_level_vo, value)
        return (
            StudySubgroupLevel.nodes.has(study_value=True)
            .filter(
                uid__ne=subgroup_level_vo.study_selection_uid,
                study_value__latest_value__uid=subgroup_level_vo.study_uid,
            )
            .get_or_none(**{db_property: kwarg_value})
            is not None
        )

    def save(
        self, study_selection: StudySelectionSubgroupLevelAR, author_id: str
    ) -> None:
        """
        Persist the set of selected study subgroup levels from the aggregate to the database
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
        if len(closure_data) > len(study_selection.study_subgroup_levels_selection):
            for idx, closure_item in enumerate(closure_data, start=1):
                if closure_item not in study_selection.study_subgroup_levels_selection:
                    selections_to_remove.append((idx, closure_item))

        # start=1 as order starts at 1 not at 0
        for order, selection in enumerate(
            study_selection.study_subgroup_levels_selection, start=1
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
                latest_study_value_node.has_study_subgroup_level.get(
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
        study_uid: str, study_selection: StudySelectionSubgroupLevelVO
    ) -> None:
        """
        A removal only detaches the selection from the study value node, the node
        itself is kept so that the full audit trail stays available in the database.
        """
        db.cypher_query(
            """
            MATCH (:StudyRoot { uid: $study_uid})-[:LATEST]->(:StudyValue)-[rel:HAS_STUDY_SUBGROUP_LEVEL]->(:StudySubgroupLevel { uid: $selection_uid})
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
        selection: StudySelectionSubgroupLevelVO,
        audit_node: StudyAction,
        for_deletion: bool = False,
        before_node: StudySubgroupLevel | None = None,
    ) -> None:
        study_subgroup_level_node = StudySubgroupLevel(
            order=order,
            uid=selection.study_selection_uid,
            accepted_version=selection.accepted_version,
            name=selection.name,
            short_name=selection.short_name,
            code=selection.code,
            description=selection.description,
        ).save()

        if not for_deletion:
            latest_study_value_node.has_study_subgroup_level.connect(
                study_subgroup_level_node
            )

        if selection.subgroup_factor_uid:
            study_subgroup_factor = (
                latest_study_value_node.has_study_subgroup_factor.get_or_none(
                    uid=selection.subgroup_factor_uid
                )
            )
            NotFoundException.raise_if(
                study_subgroup_factor is None,
                "Study Subgroup Factor",
                selection.subgroup_factor_uid,
            )
            study_subgroup_level_node.subgroup_factor.connect(study_subgroup_factor)

        if selection.data_response_value_uid:
            data_response_value = CTTermRoot.nodes.get_or_none(
                uid=selection.data_response_value_uid
            )
            NotFoundException.raise_if(
                data_response_value is None,
                "CT Term",
                selection.data_response_value_uid,
            )
            study_subgroup_level_node.has_data_response_value.connect(
                CTCodelistAttributesRepository().get_or_create_selected_term(
                    data_response_value,
                    codelist_uid=selection.data_response_value_codelist_uid,
                )
            )

        # The factor and the data response value are connected above, so they are
        # not carried over from the previous node.
        _manage_versioning_with_relations(
            study_root=study_root,
            action_type=type(audit_node),
            before=before_node,
            after=study_subgroup_level_node,
            exclude_relationships=[StudySubgroupFactor, CTTermContext],
            author_id=selection.author_id,
        )

    def generate_uid(self) -> str:
        return StudySubgroupLevel.get_next_free_uid_and_increment_counter()

    def find_selection_history(
        self, study_uid: str, study_selection_uid: str | None = None
    ) -> list[SelectionHistorySubgroupLevel]:
        """
        Returns all versions of the study subgroup levels of a study.
        Optionally a specific selection uid is given to see only that selection.
        """
        if study_selection_uid:
            cypher = """
                MATCH (sr:StudyRoot { uid: $study_uid})-[:AUDIT_TRAIL]->(:StudyAction)-[:BEFORE|AFTER]->(sa:StudySubgroupLevel { uid: $study_selection_uid})
                WITH sa
                MATCH (sa)-[:AFTER|BEFORE*0..]-(all_sl:StudySubgroupLevel)
                WITH DISTINCT all_sl
                """
        else:
            cypher = """
                MATCH (sr:StudyRoot { uid: $study_uid})-[:AUDIT_TRAIL]->(:StudyAction)-[:BEFORE|AFTER]->(all_sl:StudySubgroupLevel)
                WITH DISTINCT all_sl
                """
        audit_trail = db.cypher_query(
            cypher + """
            MATCH (all_sl)<-[:AFTER]-(asa:StudyAction)
            OPTIONAL MATCH (all_sl)<-[:BEFORE]-(bsa:StudyAction)
            WITH all_sl, asa, bsa
            ORDER BY all_sl.uid, asa.date DESC
            RETURN
                all_sl.uid AS study_selection_uid,
                all_sl.name AS subgroup_level_name,
                all_sl.short_name AS subgroup_level_short_name,
                all_sl.code AS subgroup_level_code,
                all_sl.description AS subgroup_level_description,
                all_sl.order AS order,
                all_sl.accepted_version AS accepted_version,
                head([(all_sl)-[:BELONGS_TO_FACTOR]->(linked:StudySubgroupFactor) | linked.uid]) AS subgroup_factor_uid,
                head([(all_sl)-[:HAS_DATA_RESPONSE_VALUE]->(:CTTermContext)-[:HAS_SELECTED_TERM]->(term:CTTermRoot) | term.uid]) AS data_response_value_uid,
                head([
                    (all_sl)-[:HAS_DATA_RESPONSE_VALUE]->(:CTTermContext)-[:HAS_SELECTED_TERM]->(:CTTermRoot)
                        -[:HAS_NAME_ROOT]->(:CTTermNameRoot)-[:LATEST]->(name_value:CTTermNameValue)
                    | name_value.name
                ]) AS data_response_value_name,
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
                SelectionHistorySubgroupLevel(
                    study_selection_uid=res["study_selection_uid"],
                    study_uid=study_uid,
                    subgroup_level_name=res["subgroup_level_name"],
                    subgroup_level_short_name=res["subgroup_level_short_name"],
                    subgroup_level_code=res["subgroup_level_code"],
                    subgroup_level_description=res["subgroup_level_description"],
                    subgroup_factor_uid=res["subgroup_factor_uid"],
                    data_response_value_uid=res["data_response_value_uid"],
                    data_response_value_name=res["data_response_value_name"],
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
