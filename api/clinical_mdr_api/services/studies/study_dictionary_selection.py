import datetime
from typing import Any

from neomodel import db

from clinical_mdr_api.domain_repositories._utils.helpers import (
    acquire_write_lock_study_value,
)
from clinical_mdr_api.domains.study_definition_aggregates.study_metadata import (
    StudyStatus,
)
from clinical_mdr_api.domains.study_selections.study_selection_dictionary import (
    StudyDictionarySelectionHistoryVO,
    StudyDictionarySelectionVO,
)
from clinical_mdr_api.models.study_selections.study_dictionary_selection import (
    StudyDictionarySelection,
    StudyDictionarySelectionEditInput,
    StudyDictionarySelectionInput,
    StudyDictionarySelectionVersion,
    StudyDictionaryTerm,
)
from clinical_mdr_api.repositories._utils import FilterOperator
from clinical_mdr_api.services._meta_repository import MetaRepository
from clinical_mdr_api.services._utils import (
    calculate_diffs,
    calculate_diffs_history,
)
from common import exceptions
from common.auth.user import user


class StudyDictionarySelectionService:
    _repos: MetaRepository

    def __init__(self):
        self._repos = MetaRepository()
        self.repo = self._repos.study_dictionary_selection_repository
        self.author = user().id()

    def _close_all_repos(self) -> None:
        self._repos.close()

    def _find_dictionary_term(self, dictionary_term_uid: str) -> StudyDictionaryTerm:
        """Loads the dictionary term and its codelist; raises NotFoundException if the term doesn't exist."""
        term_ar = self._repos.dictionary_term_generic_repository.find_by_uid(
            term_uid=dictionary_term_uid
        )
        exceptions.NotFoundException.raise_if_not(
            term_ar, "Dictionary Term", dictionary_term_uid
        )
        codelist_uid = term_ar.dictionary_term_vo.codelist_uid
        codelist_ar = self._repos.dictionary_codelist_generic_repository.find_by_uid_2(
            uid=codelist_uid
        )
        exceptions.NotFoundException.raise_if_not(
            codelist_ar, "Dictionary Codelist", codelist_uid
        )
        return StudyDictionaryTerm(
            uid=term_ar.uid,
            name=term_ar.name,
            dictionary_id=term_ar.dictionary_term_vo.dictionary_id,
            codelist_uid=codelist_uid,
            codelist_name=codelist_ar.name,
        )

    def _codelist_uids_in_use(
        self, study_uid: str, excluded_uid: str | None = None
    ) -> list[str]:
        used_codelist_uids = []
        for existing in self.repo.find_dictionary_selections_in_study(study_uid):
            if existing.uid == excluded_uid:
                continue
            term_ar = self._repos.dictionary_term_generic_repository.find_by_uid(
                term_uid=existing.dictionary_term_uid
            )
            if term_ar is not None:
                used_codelist_uids.append(term_ar.dictionary_term_vo.codelist_uid)
        return used_codelist_uids

    def _transform_all_to_response_model(
        self,
        dictionary_selection: StudyDictionarySelectionVO,
        study_value_version: str | None = None,
    ) -> StudyDictionarySelection:
        return StudyDictionarySelection.from_study_dictionary_selection_vo(
            study_dictionary_selection_vo=dictionary_selection,
            dictionary_term=self._find_dictionary_term(
                dictionary_selection.dictionary_term_uid
            ),
            study_value_version=study_value_version,
        )

    def _transform_all_to_response_history_model(
        self,
        dictionary_selection: StudyDictionarySelectionHistoryVO,
    ) -> StudyDictionarySelection:
        study_dictionary_selection = self._transform_all_to_response_model(
            dictionary_selection
        )
        study_dictionary_selection.change_type = dictionary_selection.change_type
        study_dictionary_selection.end_date = dictionary_selection.end_date
        return study_dictionary_selection

    @db.transaction
    def get_dictionary_selections_in_study(
        self,
        study_uid: str,
        sort_by: dict[str, bool] | None = None,
        page_number: int = 1,
        page_size: int = 0,
        filter_by: dict[str, dict[str, Any]] | None = None,
        filter_operator: FilterOperator = FilterOperator.AND,
        total_count: bool = False,
        study_value_version: str | None = None,
        **kwargs,
    ) -> list[StudyDictionarySelection]:
        items, _ = self.repo.find_all_dictionary_selection(
            study_uid=study_uid,
            sort_by=sort_by,
            page_number=page_number,
            page_size=page_size,
            filter_by=filter_by,
            filter_operator=filter_operator,
            total_count=total_count,
            study_value_version=study_value_version,
            **kwargs,
        )
        return [
            self._transform_all_to_response_model(
                dictionary_selection, study_value_version=study_value_version
            )
            for dictionary_selection in items
        ]

    @db.transaction
    def find_by_uid(
        self,
        study_uid: str,
        study_dictionary_selection_uid: str,
        study_value_version: str | None = None,
    ) -> StudyDictionarySelection:
        try:
            study_dictionary_selection = self.repo.find_by_uid(
                study_uid=study_uid,
                study_dictionary_selection_uid=study_dictionary_selection_uid,
                study_value_version=study_value_version,
            )
            return self._transform_all_to_response_model(
                study_dictionary_selection, study_value_version=study_value_version
            )
        except ValueError as e:
            raise exceptions.ValidationException(msg=e.args[0])
        finally:
            self._repos.close()

    @db.transaction
    def create(
        self,
        study_uid: str,
        study_dictionary_selection_input: StudyDictionarySelectionInput,
    ) -> StudyDictionarySelection:
        acquire_write_lock_study_value(uid=study_uid)
        dictionary_term = self._find_dictionary_term(
            study_dictionary_selection_input.dictionary_term_uid
        )
        StudyDictionarySelectionVO.ensure_codelist_not_already_selected(
            codelist_uid=dictionary_term.codelist_uid,
            codelist_name=dictionary_term.codelist_name,
            selected_codelist_uids=self._codelist_uids_in_use(study_uid),
        )
        created = StudyDictionarySelectionVO(
            study_uid=study_uid,
            start_date=datetime.datetime.now(datetime.UTC),
            study_status=StudyStatus.DRAFT,
            description=study_dictionary_selection_input.description,
            author_id=self.author,
            dictionary_term_uid=study_dictionary_selection_input.dictionary_term_uid,
        )
        updated_item = self.repo.save(created)
        return self._transform_all_to_response_model(updated_item)

    @db.transaction
    def edit(
        self,
        study_uid: str,
        study_dictionary_selection_uid: str,
        study_dictionary_selection_input: StudyDictionarySelectionEditInput,
    ) -> StudyDictionarySelection:
        acquire_write_lock_study_value(uid=study_uid)
        study_dictionary_selection = self.repo.find_by_uid(
            study_uid=study_uid,
            study_dictionary_selection_uid=study_dictionary_selection_uid,
        )
        new_term_uid = study_dictionary_selection_input.dictionary_term_uid
        description_provided = (
            "description" in study_dictionary_selection_input.model_fields_set
        )
        new_description = study_dictionary_selection_input.description
        term_changed = (
            new_term_uid is not None
            and new_term_uid != study_dictionary_selection.dictionary_term_uid
        )
        description_changed = (
            description_provided
            and new_description != study_dictionary_selection.description
        )
        exceptions.BusinessLogicException.raise_if_not(
            term_changed or description_changed, msg="There's nothing to change"
        )
        if new_term_uid is not None and term_changed:
            dictionary_term = self._find_dictionary_term(new_term_uid)
            StudyDictionarySelectionVO.ensure_codelist_not_already_selected(
                codelist_uid=dictionary_term.codelist_uid,
                codelist_name=dictionary_term.codelist_name,
                selected_codelist_uids=self._codelist_uids_in_use(
                    study_uid, excluded_uid=study_dictionary_selection_uid
                ),
            )
        study_dictionary_selection.edit_core_properties(
            dictionary_term_uid=new_term_uid
            or study_dictionary_selection.dictionary_term_uid,
            description=(
                new_description
                if description_provided
                else study_dictionary_selection.description
            ),
        )
        updated_item = self.repo.save(study_dictionary_selection)
        return self._transform_all_to_response_model(updated_item)

    @db.transaction
    def delete(self, study_uid: str, study_dictionary_selection_uid: str) -> None:
        acquire_write_lock_study_value(uid=study_uid)
        study_dictionary_selection = self.repo.find_by_uid(
            study_uid=study_uid,
            study_dictionary_selection_uid=study_dictionary_selection_uid,
        )
        self.repo.save(study_dictionary_selection, delete_flag=True)

    @db.transaction
    def audit_trail(
        self,
        study_dictionary_selection_uid: str,
        study_uid: str,
    ) -> list[StudyDictionarySelectionVersion]:
        all_versions = self.repo.get_all_versions(
            uid=study_dictionary_selection_uid, study_uid=study_uid
        )
        versions = [
            self._transform_all_to_response_history_model(_).model_dump()
            for _ in all_versions
        ]
        return calculate_diffs(versions, StudyDictionarySelectionVersion)

    @db.transaction
    def audit_trail_all_dictionary_selections(
        self,
        study_uid: str,
    ) -> list[StudyDictionarySelectionVersion]:
        return calculate_diffs_history(
            get_all_object_versions=self.repo.get_all_study_version_versions,
            transform_all_to_history_model=self._transform_all_to_response_history_model,
            study_uid=study_uid,
            version_object_class=StudyDictionarySelectionVersion,
        )
