import dataclasses
from typing import Any

from neomodel import db

from clinical_mdr_api.domain_repositories.study_selections.study_subgroup_level_repository import (
    SelectionHistorySubgroupLevel,
)
from clinical_mdr_api.domains.study_selections.study_selection_subgroup_level import (
    StudySelectionSubgroupLevelAR,
    StudySelectionSubgroupLevelVO,
)
from clinical_mdr_api.models.study_selections.study_subgroup import (
    StudySelectionSubgroupLevel,
    StudySelectionSubgroupLevelCreateInput,
    StudySelectionSubgroupLevelEditInput,
    StudySelectionSubgroupLevelHistory,
    StudySelectionSubgroupLevelVersion,
)
from clinical_mdr_api.models.utils import GenericFilteringReturn
from clinical_mdr_api.repositories._utils import FilterOperator
from clinical_mdr_api.services._meta_repository import MetaRepository
from clinical_mdr_api.services._utils import (
    calculate_diffs,
    ensure_transaction,
    fill_missing_values_in_base_model_from_reference_base_model,
    service_level_generic_filtering,
)
from clinical_mdr_api.services.studies.study_selection_base import StudySelectionMixin
from common import exceptions
from common.auth.user import user


class StudySubgroupLevelSelectionService(StudySelectionMixin):
    _repos: MetaRepository

    def __init__(self):
        self._repos = MetaRepository()
        self.author = user().id()

    @staticmethod
    def _transform_single_to_response_model(
        study_selection: StudySelectionSubgroupLevelVO,
        order: int,
        study_uid: str,
        study_value_version: str | None = None,
    ) -> StudySelectionSubgroupLevel:
        return StudySelectionSubgroupLevel.from_study_selection_subgroup_level_vo_and_order(
            study_uid=study_uid,
            selection=study_selection,
            order=order,
            study_value_version=study_value_version,
        )

    def _transform_all_to_response_model(
        self,
        study_selection: StudySelectionSubgroupLevelAR,
        study_value_version: str | None = None,
    ) -> list[StudySelectionSubgroupLevel]:
        return [
            self._transform_single_to_response_model(
                selection,
                order=order,
                study_uid=study_selection.study_uid,
                study_value_version=study_value_version,
            )
            for order, selection in enumerate(
                study_selection.study_subgroup_levels_selection, start=1
            )
        ]

    def _with_data_response_value_name(
        self, selection: StudySelectionSubgroupLevelVO
    ) -> StudySelectionSubgroupLevelVO:
        if not selection.data_response_value_uid or selection.data_response_value_name:
            return selection
        term = self._repos.ct_term_name_repository.find_by_uid(
            selection.data_response_value_uid
        )
        return dataclasses.replace(
            selection,
            data_response_value_name=term.ct_term_vo.name if term else None,
        )

    def _subgroup_factor_exists(self, study_uid: str, subgroup_factor_uid: str) -> bool:
        return any(
            factor.study_selection_uid == subgroup_factor_uid
            for factor in self._repos.study_subgroup_factor_repository.find_by_study(
                study_uid
            ).study_subgroup_factors_selection
        )

    def _validate_factor_not_outdated(
        self, study_uid: str, subgroup_factor_uid: str
    ) -> None:
        factor = next(
            (
                factor
                for factor in self._repos.study_subgroup_factor_repository.find_by_study(
                    study_uid
                ).study_subgroup_factors_selection
                if factor.study_selection_uid == subgroup_factor_uid
            ),
            None,
        )
        exceptions.ValidationException.raise_if(
            factor is not None and factor.activity_instance_updated,
            msg="A newer version of the Activity Instance of the Subgroup Factor is "
            "available. Update the Subgroup Factor to it before editing its Levels.",
        )

    def _find_data_response_values(
        self, study_uid: str, subgroup_factor_uid: str
    ) -> list[dict[str, Any]]:
        """
        The allowed terms are the terms of the activity items of the Study Activity
        Instance measuring the factor, restricted to the codelists valid for the
        activity item class (same rule as for the Study Cohorts).
        """
        factor = next(
            (
                factor
                for factor in self._repos.study_subgroup_factor_repository.find_by_study(
                    study_uid
                ).study_subgroup_factors_selection
                if factor.study_selection_uid == subgroup_factor_uid
            ),
            None,
        )
        if factor is None:
            return []
        return self._repos.study_activity_instance_repository.find_data_response_values_by_activity_instance(
            factor.activity_instance_uid
        )

    def _data_response_value_allowed(
        self, study_uid: str, subgroup_factor_uid: str, term_uid: str
    ) -> bool:
        return term_uid in {
            term["term_uid"]
            for term in self._find_data_response_values(study_uid, subgroup_factor_uid)
        }

    def _with_data_response_value_codelist(
        self, selection: StudySelectionSubgroupLevelVO
    ) -> StudySelectionSubgroupLevelVO:
        if not selection.data_response_value_uid:
            return selection
        codelist_uid = next(
            (
                term["codelist_uid"]
                for term in self._find_data_response_values(
                    str(selection.study_uid), selection.subgroup_factor_uid
                )
                if term["term_uid"] == selection.data_response_value_uid
            ),
            None,
        )
        return dataclasses.replace(
            selection, data_response_value_codelist_uid=codelist_uid
        )

    def get_all_selection(
        self,
        study_uid: str,
        sort_by: dict[str, bool] | None = None,
        page_number: int = 1,
        page_size: int = 0,
        filter_by: dict[str, dict[str, Any]] | None = None,
        filter_operator: FilterOperator = FilterOperator.AND,
        total_count: bool = False,
        subgroup_factor_uid: str | None = None,
        study_value_version: str | None = None,
    ) -> GenericFilteringReturn[StudySelectionSubgroupLevel]:
        repos = self._repos
        try:
            selection_ar = repos.study_subgroup_level_repository.find_by_study(
                study_uid, study_value_version=study_value_version
            )
            parsed_selections = self._transform_all_to_response_model(
                selection_ar, study_value_version=study_value_version
            )
            if subgroup_factor_uid:
                parsed_selections = [
                    selection
                    for selection in parsed_selections
                    if selection.subgroup_factor_uid == subgroup_factor_uid
                ]
            return service_level_generic_filtering(
                items=parsed_selections,
                filter_by=filter_by,
                filter_operator=filter_operator,
                sort_by=sort_by,
                total_count=total_count,
                page_number=page_number,
                page_size=page_size,
            )
        finally:
            repos.close()

    def get_specific_selection(
        self,
        study_uid: str,
        study_selection_uid: str,
        study_value_version: str | None = None,
    ) -> StudySelectionSubgroupLevel:
        repos = self._repos
        try:
            selection_ar = repos.study_subgroup_level_repository.find_by_study(
                study_uid, study_value_version=study_value_version
            )
            selection, order = selection_ar.get_specific_subgroup_level_selection(
                study_selection_uid
            )
            return self._transform_single_to_response_model(
                selection, order, study_uid, study_value_version=study_value_version
            )
        finally:
            repos.close()

    @ensure_transaction(db)
    def make_selection(
        self,
        study_uid: str,
        selection_create_input: StudySelectionSubgroupLevelCreateInput,
    ) -> StudySelectionSubgroupLevel:
        repos = self._repos
        try:
            new_selection = StudySelectionSubgroupLevelVO.from_input_values(
                study_uid=study_uid,
                author_id=self.author,
                name=selection_create_input.name,
                short_name=selection_create_input.short_name,
                code=selection_create_input.code,
                description=selection_create_input.description,
                subgroup_factor_uid=selection_create_input.subgroup_factor_uid,
                data_response_value_uid=selection_create_input.data_response_value_uid,
                generate_uid_callback=repos.study_subgroup_level_repository.generate_uid,
            )
            self._validate_factor_not_outdated(
                study_uid, selection_create_input.subgroup_factor_uid
            )
            new_selection = self._with_data_response_value_codelist(new_selection)
            selection_aggregate = repos.study_subgroup_level_repository.find_by_study(
                study_uid=study_uid, for_update=True
            )
            selection_aggregate.add_subgroup_level_selection(
                study_subgroup_level_selection=new_selection,
                subgroup_factor_exists_callback=self._subgroup_factor_exists,
                data_response_value_allowed_callback=self._data_response_value_allowed,
                subgroup_level_exists_callback_by=repos.study_subgroup_level_repository.subgroup_level_exists_by,
            )
            repos.study_subgroup_level_repository.save(selection_aggregate, self.author)

            selection, order = (
                selection_aggregate.get_specific_subgroup_level_selection(
                    new_selection.study_selection_uid
                )
            )
            return self._transform_single_to_response_model(
                self._with_data_response_value_name(selection), order, study_uid
            )
        finally:
            repos.close()

    def _patch_prepare_new_study_subgroup_level(
        self,
        request_study_subgroup_level: StudySelectionSubgroupLevelEditInput,
        current_study_subgroup_level: StudySelectionSubgroupLevelVO,
    ) -> StudySelectionSubgroupLevelVO:
        transformed_current = StudySelectionSubgroupLevelEditInput(
            name=current_study_subgroup_level.name,
            short_name=current_study_subgroup_level.short_name,
            code=current_study_subgroup_level.code,
            description=current_study_subgroup_level.description,
            subgroup_factor_uid=current_study_subgroup_level.subgroup_factor_uid,
            data_response_value_uid=current_study_subgroup_level.data_response_value_uid,
        )

        # fill the missing from the inputs
        fill_missing_values_in_base_model_from_reference_base_model(
            base_model_with_missing_values=request_study_subgroup_level,
            reference_base_model=transformed_current,
        )

        return StudySelectionSubgroupLevelVO.from_input_values(
            study_uid=current_study_subgroup_level.study_uid,
            name=request_study_subgroup_level.name or "",
            short_name=request_study_subgroup_level.short_name or "",
            code=request_study_subgroup_level.code,
            description=request_study_subgroup_level.description,
            subgroup_factor_uid=request_study_subgroup_level.subgroup_factor_uid or "",
            data_response_value_uid=request_study_subgroup_level.data_response_value_uid,
            study_selection_uid=current_study_subgroup_level.study_selection_uid,
            author_id=self.author,
        )

    @ensure_transaction(db)
    def patch_selection(
        self,
        study_uid: str,
        study_selection_uid: str,
        selection_update_input: StudySelectionSubgroupLevelEditInput,
    ) -> StudySelectionSubgroupLevel:
        repos = self._repos
        try:
            selection_aggregate = repos.study_subgroup_level_repository.find_by_study(
                study_uid=study_uid, for_update=True
            )
            current_vo, order = (
                selection_aggregate.get_specific_subgroup_level_selection(
                    study_selection_uid
                )
            )
            updated_selection = self._patch_prepare_new_study_subgroup_level(
                request_study_subgroup_level=selection_update_input,
                current_study_subgroup_level=current_vo,
            )
            updated_selection = self._with_data_response_value_codelist(
                updated_selection
            )
            selection_vo = current_vo
            if updated_selection != current_vo:
                self._validate_factor_not_outdated(
                    study_uid, current_vo.subgroup_factor_uid
                )
                selection_aggregate.update_selection(
                    updated_study_subgroup_level_selection=updated_selection,
                    subgroup_factor_exists_callback=self._subgroup_factor_exists,
                    data_response_value_allowed_callback=self._data_response_value_allowed,
                    subgroup_level_exists_callback_by=repos.study_subgroup_level_repository.subgroup_level_exists_by,
                )
                repos.study_subgroup_level_repository.save(
                    selection_aggregate, self.author
                )
                selection_vo, order = (
                    selection_aggregate.get_specific_subgroup_level_selection(
                        study_selection_uid
                    )
                )
            return self._transform_single_to_response_model(
                self._with_data_response_value_name(selection_vo), order, study_uid
            )
        finally:
            repos.close()

    @ensure_transaction(db)
    def delete_selection(self, study_uid: str, study_selection_uid: str) -> None:
        repos = self._repos
        try:
            selection_aggregate = repos.study_subgroup_level_repository.find_by_study(
                study_uid=study_uid, for_update=True
            )
            # raises NotFoundException when the level is not selected in the study
            selection_aggregate.get_specific_subgroup_level_selection(
                study_selection_uid
            )
            selection_aggregate.remove_subgroup_level_selection(study_selection_uid)
            repos.study_subgroup_level_repository.save(selection_aggregate, self.author)
        finally:
            repos.close()

    @ensure_transaction(db)
    def set_new_order(
        self, study_uid: str, study_selection_uid: str, new_order: int
    ) -> StudySelectionSubgroupLevel:
        repos = self._repos
        try:
            selection_aggregate = repos.study_subgroup_level_repository.find_by_study(
                study_uid=study_uid, for_update=True
            )
            selection_aggregate.set_new_order_for_selection(
                study_selection_uid, new_order
            )
            repos.study_subgroup_level_repository.save(selection_aggregate, self.author)
            selection, order = (
                selection_aggregate.get_specific_subgroup_level_selection(
                    study_selection_uid
                )
            )
            return self._transform_single_to_response_model(
                self._with_data_response_value_name(selection), order, study_uid
            )
        finally:
            repos.close()

    @staticmethod
    def _transform_each_history_to_response_model(
        study_selection_history: SelectionHistorySubgroupLevel, study_uid: str
    ) -> StudySelectionSubgroupLevelHistory:
        return StudySelectionSubgroupLevelHistory.from_study_selection_history(
            study_selection_history=study_selection_history, study_uid=study_uid
        )

    def get_all_selection_audit_trail(
        self, study_uid: str
    ) -> list[StudySelectionSubgroupLevelVersion]:
        repos = self._repos
        try:
            selection_history = (
                repos.study_subgroup_level_repository.find_selection_history(study_uid)
            )
            data: list[StudySelectionSubgroupLevelVersion] = []
            for selection_uid in sorted(
                {x.study_selection_uid for x in selection_history}
            ):
                versions = [
                    self._transform_each_history_to_response_model(
                        history, study_uid
                    ).model_dump()
                    for history in selection_history
                    if history.study_selection_uid == selection_uid
                ]
                data.extend(
                    calculate_diffs(versions, StudySelectionSubgroupLevelVersion)
                )
            return data
        finally:
            repos.close()

    def get_specific_selection_audit_trail(
        self, study_uid: str, study_selection_uid: str
    ) -> list[StudySelectionSubgroupLevelVersion]:
        repos = self._repos
        try:
            selection_history = (
                repos.study_subgroup_level_repository.find_selection_history(
                    study_uid, study_selection_uid
                )
            )
            exceptions.NotFoundException.raise_if(
                not selection_history, "Study Subgroup Level", study_selection_uid
            )
            versions = [
                self._transform_each_history_to_response_model(
                    history, study_uid
                ).model_dump()
                for history in selection_history
            ]
            return calculate_diffs(versions, StudySelectionSubgroupLevelVersion)
        finally:
            repos.close()
