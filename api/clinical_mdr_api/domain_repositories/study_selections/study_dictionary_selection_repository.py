from collections.abc import Sequence
from typing import Any

from neomodel import Q
from neomodel.sync_.match import Path

from clinical_mdr_api.domain_repositories.generic_repository import (
    _manage_versioning_with_relations,
)
from clinical_mdr_api.domain_repositories.models._utils import ListDistinct
from clinical_mdr_api.domain_repositories.models.dictionary import DictionaryTermRoot
from clinical_mdr_api.domain_repositories.models.study import StudyRoot, StudyValue
from clinical_mdr_api.domain_repositories.models.study_audit_trail import (
    Create,
    Delete,
    Edit,
)
from clinical_mdr_api.domain_repositories.models.study_dictionary_selection import (
    StudyDictionarySelection,
)
from clinical_mdr_api.domains.study_selections.study_selection_dictionary import (
    StudyDictionarySelectionVO,
)
from clinical_mdr_api.models.study_selections.study_dictionary_selection import (
    StudyDictionarySelectionOGM,
    StudyDictionarySelectionOGMVer,
)
from clinical_mdr_api.repositories._utils import (
    FilterOperator,
    get_order_by_clause,
    merge_q_query_filters,
    transform_filters_into_neomodel,
)
from common.exceptions import BusinessLogicException, ValidationException
from common.telemetry import trace_calls
from common.utils import validate_page_number_and_page_size


class StudyDictionarySelectionRepository:
    def __init__(self, author_id: str):
        self.author_id = author_id

    def find_all_dictionary_selection(
        self,
        study_uid: str | None = None,
        sort_by: dict[str, bool] | None = None,
        page_number: int = 1,
        page_size: int = 0,
        filter_by: dict[str, dict[str, Any]] | None = None,
        filter_operator: FilterOperator = FilterOperator.AND,
        total_count: bool = False,
        study_value_version: str | None = None,
        **kwargs,
    ) -> tuple[list[StudyDictionarySelectionOGM], int]:
        q_filters = self.create_query_filter_statement_neomodel(
            study_uid=study_uid,
            study_value_version=study_value_version,
            filter_by=filter_by,
            **kwargs,
        )
        q_filters = merge_q_query_filters(q_filters, filter_operator=filter_operator)
        sort_paths = get_order_by_clause(
            sort_by=sort_by, model=StudyDictionarySelectionOGM
        )
        validate_page_number_and_page_size(page_number=page_number, page_size=page_size)
        start: int = (page_number - 1) * page_size
        end: int = start + page_size
        nodes = ListDistinct(
            StudyDictionarySelection.nodes.traverse(
                "has_after__audit_trail",
                "has_dictionary_term",
            )
            .order_by(sort_paths[0] if len(sort_paths) > 0 else "uid")
            .filter(*q_filters)[start:end]
            .resolve_subgraph()
        ).distinct()
        all_dictionary_selections = [
            StudyDictionarySelectionOGM.model_validate(dictionary_selection_node)
            for dictionary_selection_node in nodes
        ]
        all_nodes = 0
        if total_count:
            len_query = StudyDictionarySelection.nodes.filter(*q_filters)
            all_nodes = len(len_query)
        return all_dictionary_selections, all_nodes if total_count else 0

    def create_query_filter_statement_neomodel(
        self,
        study_uid: str | None = None,
        study_value_version: str | None = None,
        filter_by: dict[str, dict[str, Any]] | None = None,
    ) -> list[Q]:
        q_filters = transform_filters_into_neomodel(
            filter_by=filter_by, model=StudyDictionarySelectionOGM
        )
        if study_uid:
            if study_value_version:
                q_filters.append(Q(study_value__has_version__uid=study_uid))
                q_filters.append(
                    Q(**{"study_value__has_version|version": study_value_version})
                )
            else:
                q_filters.append(Q(study_value__latest_value__uid=study_uid))
        return q_filters

    @trace_calls
    def find_dictionary_selections_in_study(
        self,
        study_uid: str,
        study_value_version: str | None = None,
    ) -> Sequence[StudyDictionarySelectionOGM]:
        if study_value_version:
            filters = {
                "study_value__has_version|version": study_value_version,
                "study_value__has_version__uid": study_uid,
            }
        else:
            filters = {
                "study_value__latest_value__uid": study_uid,
            }
        return [
            StudyDictionarySelectionOGM.model_validate(node)
            for node in ListDistinct(
                StudyDictionarySelection.nodes.traverse(
                    "has_after__audit_trail",
                    "has_dictionary_term",
                )
                .filter(**filters)
                .order_by("uid")
                .resolve_subgraph()
            ).distinct()
        ]

    def find_by_uid(
        self,
        study_uid: str,
        study_dictionary_selection_uid: str,
        study_value_version: str | None = None,
    ) -> StudyDictionarySelectionVO:
        if study_value_version:
            filters = {
                "study_value__has_version|version": study_value_version,
                "study_value__has_version__uid": study_uid,
                "uid": study_dictionary_selection_uid,
            }
        else:
            filters = {
                "study_value__latest_value__uid": study_uid,
                "uid": study_dictionary_selection_uid,
            }
        dictionary_selection_node = ListDistinct(
            StudyDictionarySelection.nodes.traverse(
                "has_after__audit_trail",
                "has_dictionary_term",
            )
            .filter(**filters)
            .resolve_subgraph()
        ).distinct()

        ValidationException.raise_if(
            len(dictionary_selection_node) > 1,
            msg=f"Found more than one StudyDictionarySelection node with UID '{study_dictionary_selection_uid}'.",
        )
        ValidationException.raise_if(
            len(dictionary_selection_node) == 0,
            msg=f"The StudyDictionarySelection with UID '{study_dictionary_selection_uid}' doesn't exist.",
        )

        return StudyDictionarySelectionOGM.model_validate(dictionary_selection_node[0])

    def get_all_versions(self, uid: str, study_uid: str):
        return sorted(
            [
                StudyDictionarySelectionOGMVer.model_validate(se_node)
                for se_node in StudyDictionarySelection.nodes.traverse(
                    "has_after__audit_trail",
                    "has_dictionary_term",
                    Path(value="has_before", optional=True),
                )
                .filter(uid=uid, has_after__audit_trail__uid=study_uid)
                .resolve_subgraph()
            ],
            key=lambda item: item.start_date,
            reverse=True,
        )

    @trace_calls
    def get_all_study_version_versions(self, study_uid: str):
        return sorted(
            [
                StudyDictionarySelectionOGMVer.model_validate(se_node)
                for se_node in StudyDictionarySelection.nodes.traverse(
                    "has_after__audit_trail",
                    "has_dictionary_term",
                    Path(value="has_before", optional=True),
                )
                .filter(has_after__audit_trail__uid=study_uid)
                .order_by("has_after__audit_trail.date")
                .resolve_subgraph()
            ],
            key=lambda item: item.start_date,
            reverse=False,
        )

    def save(
        self, study_dictionary_selection: StudyDictionarySelectionVO, delete_flag=False
    ):
        # if exists
        if study_dictionary_selection.uid is not None:
            # if has to be deleted
            if delete_flag:
                self._update(study_dictionary_selection, create=False, delete=True)
            # if has to be modified
            else:
                return self._update(study_dictionary_selection, create=False)
        # if has to be created
        else:
            return self._update(study_dictionary_selection, create=True)
        return None

    def _update(
        self, item: StudyDictionarySelectionVO, create: bool = False, delete=False
    ):
        study_root: StudyRoot = StudyRoot.nodes.get(uid=item.study_uid)
        study_value: StudyValue = study_root.latest_value.get_or_none()
        ValidationException.raise_if(
            study_value is None, "Study doesn't have draft version."
        )
        # Recheck under the service's write lock: a concurrent lock may have committed
        BusinessLogicException.raise_if(
            study_root.latest_locked.get_or_none() == study_value,
            msg="You cannot modify a study selection when the study is in a locked state.",
        )
        new_study_dictionary_selection = StudyDictionarySelection(
            uid=item.uid,
            status=item.study_status.value,
            description=item.description,
            automatically_created=item.automatically_created,
        )
        if item.uid is not None:
            new_study_dictionary_selection.uid = item.uid
        new_study_dictionary_selection.save()
        if item.uid is None:
            item.uid = new_study_dictionary_selection.uid
        dictionary_term = DictionaryTermRoot.nodes.get(uid=item.dictionary_term_uid)
        new_study_dictionary_selection.has_dictionary_term.connect(dictionary_term)

        if create:
            _manage_versioning_with_relations(
                study_root=study_root,
                action_type=Create,
                before=None,
                after=new_study_dictionary_selection,
                author_id=self.author_id,
            )
            new_study_dictionary_selection.study_value.connect(study_value)
        else:
            previous_item: StudyDictionarySelection = (
                study_value.has_study_dictionary_selection.get(uid=item.uid)
            )
            exclude_relationships = [DictionaryTermRoot]
            if delete is False:
                # update
                _manage_versioning_with_relations(
                    study_root=study_root,
                    action_type=Edit,
                    before=previous_item,
                    after=new_study_dictionary_selection,
                    exclude_relationships=exclude_relationships,
                    author_id=self.author_id,
                )
                new_study_dictionary_selection.study_value.connect(study_value)
            else:
                # delete
                _manage_versioning_with_relations(
                    study_root=study_root,
                    action_type=Delete,
                    before=previous_item,
                    after=new_study_dictionary_selection,
                    exclude_relationships=exclude_relationships,
                    author_id=self.author_id,
                )

        if delete:
            return item
        # Reload so the returned VO carries the audit metadata of this write
        return self.find_by_uid(
            study_uid=item.study_uid, study_dictionary_selection_uid=item.uid
        )
