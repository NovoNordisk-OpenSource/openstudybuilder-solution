from typing import Any

from neomodel import db

from clinical_mdr_api.domain_repositories.study_selections.study_subgroup_factor_repository import (
    SelectionHistorySubgroupFactor,
)
from clinical_mdr_api.domains.study_selections.study_selection_subgroup_factor import (
    StudySelectionSubgroupFactorAR,
    StudySelectionSubgroupFactorVO,
)
from clinical_mdr_api.domains.study_selections.study_selection_subgroup_level import (
    StudySelectionSubgroupLevelVO,
)
from clinical_mdr_api.domains.versioned_object_aggregate import LibraryItemStatus
from clinical_mdr_api.models.controlled_terminologies.ct_term import SimpleTermModel
from clinical_mdr_api.models.generic_models import ClearedDataResponseValue
from clinical_mdr_api.models.study_selections.study_subgroup import (
    StudySelectionSubgroupFactor,
    StudySelectionSubgroupFactorCreateInput,
    StudySelectionSubgroupFactorEditInput,
    StudySelectionSubgroupFactorHistory,
    StudySelectionSubgroupFactorVersion,
    StudySelectionSubgroupLevelEditInput,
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
from clinical_mdr_api.services.studies.study_subgroup_level_selection import (
    StudySubgroupLevelSelectionService,
)
from common import exceptions
from common.auth.user import user
from common.config import settings


class StudySubgroupFactorSelectionService(StudySelectionMixin):
    _repos: MetaRepository

    def __init__(self):
        self._repos = MetaRepository()
        self.author = user().id()

    @staticmethod
    def _transform_single_to_response_model(
        study_selection: StudySelectionSubgroupFactorVO,
        order: int,
        study_uid: str,
        study_value_version: str | None = None,
    ) -> StudySelectionSubgroupFactor:
        return StudySelectionSubgroupFactor.from_study_selection_subgroup_factor_vo_and_order(
            study_uid=study_uid,
            selection=study_selection,
            order=order,
            study_value_version=study_value_version,
        )

    def _transform_all_to_response_model(
        self,
        study_selection: StudySelectionSubgroupFactorAR,
        study_value_version: str | None = None,
    ) -> list[StudySelectionSubgroupFactor]:
        return [
            self._transform_single_to_response_model(
                selection,
                order=order,
                study_uid=study_selection.study_uid,
                study_value_version=study_value_version,
            )
            for order, selection in enumerate(
                study_selection.study_subgroup_factors_selection, start=1
            )
        ]

    def get_all_selection(
        self,
        study_uid: str,
        sort_by: dict[str, bool] | None = None,
        page_number: int = 1,
        page_size: int = 0,
        filter_by: dict[str, dict[str, Any]] | None = None,
        filter_operator: FilterOperator = FilterOperator.AND,
        total_count: bool = False,
        study_value_version: str | None = None,
    ) -> GenericFilteringReturn[StudySelectionSubgroupFactor]:
        repos = self._repos
        try:
            selection_ar = repos.study_subgroup_factor_repository.find_by_study(
                study_uid, study_value_version=study_value_version
            )
            parsed_selections = self._transform_all_to_response_model(
                selection_ar, study_value_version=study_value_version
            )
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
    ) -> StudySelectionSubgroupFactor:
        repos = self._repos
        try:
            selection_ar = repos.study_subgroup_factor_repository.find_by_study(
                study_uid, study_value_version=study_value_version
            )
            selection, order = selection_ar.get_specific_subgroup_factor_selection(
                study_selection_uid
            )
            return self._transform_single_to_response_model(
                selection, order, study_uid, study_value_version=study_value_version
            )
        finally:
            repos.close()

    def _validate_activity_instance_class(
        self, activity_instance_uid: str | None
    ) -> None:
        if not activity_instance_uid:
            return
        activity_instance_ar = self._repos.activity_instance_repository.find_by_uid_2(
            activity_instance_uid, status=LibraryItemStatus.FINAL
        )
        exceptions.NotFoundException.raise_if(
            activity_instance_ar is None,
            msg=f"Final Activity Instance with UID '{activity_instance_uid}' doesn't exist.",
        )
        exceptions.ValidationException.raise_if(
            activity_instance_ar.concept_vo.activity_instance_attributes.activity_instance_class_name
            != settings.categoric_findings_class_name,
            msg=f"Study Subgroup Factor can only be linked to an Activity Instance of class '{settings.categoric_findings_class_name}'.",
        )

    def get_data_response_values(
        self, study_uid: str, study_selection_uid: str
    ) -> list[SimpleTermModel]:
        repos = self._repos
        try:
            exceptions.NotFoundException.raise_if_not(
                repos.study_definition_repository.study_exists_by_uid(
                    study_uid=study_uid
                ),
                "Study",
                study_uid,
            )
            selection_aggregate = repos.study_subgroup_factor_repository.find_by_study(
                study_uid=study_uid
            )
            factor, _ = selection_aggregate.get_specific_subgroup_factor_selection(
                study_selection_uid
            )
            return [
                SimpleTermModel(**term)
                for term in repos.study_activity_instance_repository.find_data_response_values_by_activity_instance(
                    factor.activity_instance_uid
                )
            ]
        finally:
            repos.close()

    @ensure_transaction(db)
    def make_selection(
        self,
        study_uid: str,
        selection_create_input: StudySelectionSubgroupFactorCreateInput,
    ) -> StudySelectionSubgroupFactor:
        repos = self._repos
        try:
            self._validate_activity_instance_class(
                selection_create_input.activity_instance_uid
            )
            new_selection = StudySelectionSubgroupFactorVO.from_input_values(
                study_uid=study_uid,
                author_id=self.author,
                name=selection_create_input.name,
                short_name=selection_create_input.short_name,
                code=selection_create_input.code,
                description=selection_create_input.description,
                activity_instance_uid=selection_create_input.activity_instance_uid,
                generate_uid_callback=repos.study_subgroup_factor_repository.generate_uid,
            )
            selection_aggregate = repos.study_subgroup_factor_repository.find_by_study(
                study_uid=study_uid, for_update=True
            )
            selection_aggregate.add_subgroup_factor_selection(
                study_subgroup_factor_selection=new_selection,
                activity_instance_exists_callback=repos.activity_instance_repository.check_exists_final_version,
                subgroup_factor_exists_callback_by=repos.study_subgroup_factor_repository.subgroup_factor_exists_by,
            )
            repos.study_subgroup_factor_repository.save(
                selection_aggregate, self.author
            )

            selection, order = (
                selection_aggregate.get_specific_subgroup_factor_selection(
                    new_selection.study_selection_uid
                )
            )
            return self._transform_single_to_response_model(selection, order, study_uid)
        finally:
            repos.close()

    def _patch_prepare_new_study_subgroup_factor(
        self,
        request_study_subgroup_factor: StudySelectionSubgroupFactorEditInput,
        current_study_subgroup_factor: StudySelectionSubgroupFactorVO,
    ) -> StudySelectionSubgroupFactorVO:
        transformed_current = StudySelectionSubgroupFactorEditInput(
            name=current_study_subgroup_factor.name,
            short_name=current_study_subgroup_factor.short_name,
            code=current_study_subgroup_factor.code,
            description=current_study_subgroup_factor.description,
            activity_instance_uid=current_study_subgroup_factor.activity_instance_uid,
        )

        # fill the missing from the inputs
        fill_missing_values_in_base_model_from_reference_base_model(
            base_model_with_missing_values=request_study_subgroup_factor,
            reference_base_model=transformed_current,
        )

        return StudySelectionSubgroupFactorVO.from_input_values(
            study_uid=current_study_subgroup_factor.study_uid,
            name=request_study_subgroup_factor.name or "",
            short_name=request_study_subgroup_factor.short_name or "",
            code=request_study_subgroup_factor.code,
            description=request_study_subgroup_factor.description,
            activity_instance_uid=request_study_subgroup_factor.activity_instance_uid,
            study_selection_uid=current_study_subgroup_factor.study_selection_uid,
            author_id=self.author,
        )

    def _find_levels_losing_data_response_value(
        self,
        study_uid: str,
        subgroup_factor_uid: str,
        activity_instance_uid: str | None,
    ) -> list[StudySelectionSubgroupLevelVO]:
        """
        The factor's levels whose Data Response Value the (newly accepted)
        activity instance version no longer offers.
        """
        allowed_term_uids = {
            term["term_uid"]
            for term in self._repos.study_activity_instance_repository.find_data_response_values_by_activity_instance(
                activity_instance_uid
            )
        }
        return [
            level
            for level in self._repos.study_subgroup_level_repository.find_by_study(
                study_uid
            ).study_subgroup_levels_selection
            if level.subgroup_factor_uid == subgroup_factor_uid
            and level.data_response_value_uid
            and level.data_response_value_uid not in allowed_term_uids
        ]

    def get_data_response_value_conflicts(
        self,
        study_uid: str,
        study_selection_uid: str,
        activity_instance_uid: str | None,
    ) -> list[ClearedDataResponseValue]:
        repos = self._repos
        try:
            exceptions.NotFoundException.raise_if_not(
                repos.study_definition_repository.study_exists_by_uid(
                    study_uid=study_uid
                ),
                "Study",
                study_uid,
            )
            repos.study_subgroup_factor_repository.find_by_study(
                study_uid=study_uid
            ).get_specific_subgroup_factor_selection(study_selection_uid)
            return [
                ClearedDataResponseValue(
                    selection_uid=level.study_selection_uid,
                    selection_name=level.name,
                    data_response_value_name=level.data_response_value_name,
                )
                for level in self._find_levels_losing_data_response_value(
                    study_uid, study_selection_uid, activity_instance_uid
                )
            ]
        finally:
            repos.close()

    @staticmethod
    def _clear_level_values(
        study_uid: str, levels: list[StudySelectionSubgroupLevelVO]
    ) -> None:
        level_service = StudySubgroupLevelSelectionService()
        for level in levels:
            level_service.patch_selection(
                study_uid=study_uid,
                study_selection_uid=level.study_selection_uid,
                selection_update_input=StudySelectionSubgroupLevelEditInput(
                    data_response_value_uid=None
                ),
            )

    @ensure_transaction(db)
    def patch_selection(
        self,
        study_uid: str,
        study_selection_uid: str,
        selection_update_input: StudySelectionSubgroupFactorEditInput,
        clear_data_response_values: bool = False,
    ) -> StudySelectionSubgroupFactor:
        repos = self._repos
        try:
            selection_aggregate = repos.study_subgroup_factor_repository.find_by_study(
                study_uid=study_uid, for_update=True
            )
            current_vo, order = (
                selection_aggregate.get_specific_subgroup_factor_selection(
                    study_selection_uid
                )
            )
            updated_selection = self._patch_prepare_new_study_subgroup_factor(
                request_study_subgroup_factor=selection_update_input,
                current_study_subgroup_factor=current_vo,
            )
            exceptions.ValidationException.raise_if(
                current_vo.activity_instance_updated
                and (
                    updated_selection.name,
                    updated_selection.short_name,
                    updated_selection.code,
                    updated_selection.description,
                    updated_selection.activity_instance_uid,
                )
                != (
                    current_vo.name,
                    current_vo.short_name,
                    current_vo.code,
                    current_vo.description,
                    current_vo.activity_instance_uid,
                ),
                msg="A newer version of the Activity Instance is available. Update "
                "the Subgroup Factor to it before editing.",
            )
            instance_changed = (
                updated_selection.activity_instance_uid
                != current_vo.activity_instance_uid
            )
            # Accepting a newer version needs no confirmation of its own, a
            # different instance does
            levels_to_clear = (
                self._find_levels_losing_data_response_value(
                    study_uid,
                    study_selection_uid,
                    updated_selection.activity_instance_uid,
                )
                if instance_changed or current_vo.activity_instance_updated
                else []
            )
            exceptions.ValidationException.raise_if(
                instance_changed and levels_to_clear and not clear_data_response_values,
                msg="Changing the Activity Instance removes the Data Response Value "
                f"of the Subgroup Levels "
                f"{', '.join(level.name for level in levels_to_clear)}. "
                "Confirm by setting clear_data_response_values to true.",
            )
            selection_vo = current_vo
            if updated_selection != current_vo:
                if instance_changed:
                    self._validate_activity_instance_class(
                        updated_selection.activity_instance_uid
                    )
                selection_aggregate.update_selection(
                    updated_study_subgroup_factor_selection=updated_selection,
                    activity_instance_exists_callback=repos.activity_instance_repository.check_exists_final_version,
                    subgroup_factor_exists_callback_by=repos.study_subgroup_factor_repository.subgroup_factor_exists_by,
                )
                repos.study_subgroup_factor_repository.save(
                    selection_aggregate, self.author
                )
                selection_vo, order = (
                    selection_aggregate.get_specific_subgroup_factor_selection(
                        study_selection_uid
                    )
                )
            response = self._transform_single_to_response_model(
                selection_vo, order, study_uid
            )
            self._clear_level_values(study_uid, levels_to_clear)
            return response
        finally:
            repos.close()

    @ensure_transaction(db)
    def delete_selection(self, study_uid: str, study_selection_uid: str) -> None:
        repos = self._repos
        try:
            selection_aggregate = repos.study_subgroup_factor_repository.find_by_study(
                study_uid=study_uid, for_update=True
            )
            # raises NotFoundException when the factor is not selected in the study
            selection_aggregate.get_specific_subgroup_factor_selection(
                study_selection_uid
            )
            linked_levels = [
                level.study_selection_uid
                for level in repos.study_subgroup_level_repository.find_by_study(
                    study_uid
                ).study_subgroup_levels_selection
                if level.subgroup_factor_uid == study_selection_uid
            ]
            if linked_levels:
                level_aggregate = repos.study_subgroup_level_repository.find_by_study(
                    study_uid=study_uid, for_update=True
                )
                for level_uid in linked_levels:
                    level_aggregate.remove_subgroup_level_selection(level_uid)
                repos.study_subgroup_level_repository.save(level_aggregate, self.author)
            selection_aggregate.remove_subgroup_factor_selection(study_selection_uid)
            repos.study_subgroup_factor_repository.save(
                selection_aggregate, self.author
            )
        finally:
            repos.close()

    @ensure_transaction(db)
    def set_new_order(
        self, study_uid: str, study_selection_uid: str, new_order: int
    ) -> StudySelectionSubgroupFactor:
        repos = self._repos
        try:
            selection_aggregate = repos.study_subgroup_factor_repository.find_by_study(
                study_uid=study_uid, for_update=True
            )
            selection_aggregate.set_new_order_for_selection(
                study_selection_uid, new_order
            )
            repos.study_subgroup_factor_repository.save(
                selection_aggregate, self.author
            )
            selection, order = (
                selection_aggregate.get_specific_subgroup_factor_selection(
                    study_selection_uid
                )
            )
            return self._transform_single_to_response_model(selection, order, study_uid)
        finally:
            repos.close()

    @staticmethod
    def _transform_each_history_to_response_model(
        study_selection_history: SelectionHistorySubgroupFactor, study_uid: str
    ) -> StudySelectionSubgroupFactorHistory:
        return StudySelectionSubgroupFactorHistory.from_study_selection_history(
            study_selection_history=study_selection_history, study_uid=study_uid
        )

    def get_all_selection_audit_trail(
        self, study_uid: str
    ) -> list[StudySelectionSubgroupFactorVersion]:
        repos = self._repos
        try:
            selection_history = (
                repos.study_subgroup_factor_repository.find_selection_history(study_uid)
            )
            data: list[StudySelectionSubgroupFactorVersion] = []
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
                    calculate_diffs(versions, StudySelectionSubgroupFactorVersion)
                )
            return data
        finally:
            repos.close()

    def get_specific_selection_audit_trail(
        self, study_uid: str, study_selection_uid: str
    ) -> list[StudySelectionSubgroupFactorVersion]:
        repos = self._repos
        try:
            selection_history = (
                repos.study_subgroup_factor_repository.find_selection_history(
                    study_uid, study_selection_uid
                )
            )
            exceptions.NotFoundException.raise_if(
                not selection_history, "Study Subgroup Factor", study_selection_uid
            )
            versions = [
                self._transform_each_history_to_response_model(
                    history, study_uid
                ).model_dump()
                for history in selection_history
            ]
            return calculate_diffs(versions, StudySelectionSubgroupFactorVersion)
        finally:
            repos.close()
