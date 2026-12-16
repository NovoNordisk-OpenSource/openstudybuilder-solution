"""Service for study design populations."""

from typing import Any

from neomodel import db

from clinical_mdr_api.domain_repositories._utils.helpers import (
    acquire_write_lock_study_value,
)
from clinical_mdr_api.domains.study_selections.study_design_population import (
    StudyDesignPopulationHistoryVO,
    StudyDesignPopulationType,
    StudyDesignPopulationVO,
)
from clinical_mdr_api.domains.versioned_object_aggregate import LibraryItemStatus
from clinical_mdr_api.models.controlled_terminologies.ct_term import SimpleTermModel
from clinical_mdr_api.models.generic_models import (
    SimpleNameModel,
)
from clinical_mdr_api.models.study_selections.study_design_population import (
    StudyCohortDataResponseValueConflict,
    StudyDesignPopulation,
    StudyDesignPopulationCriteria,
    StudyDesignPopulationInput,
    StudyDesignPopulationPatchInput,
    StudyDesignPopulationVersion,
)
from clinical_mdr_api.models.study_selections.study_selection import (
    StudySelectionCohortEditInput,
)
from clinical_mdr_api.models.utils import GenericFilteringReturn
from clinical_mdr_api.repositories._utils import FilterOperator
from clinical_mdr_api.services._meta_repository import MetaRepository
from clinical_mdr_api.services._utils import (
    calculate_diffs,
    calculate_diffs_history,
    ensure_transaction,
    fill_missing_values_in_base_model_from_reference_base_model,
    service_level_generic_filtering,
)
from clinical_mdr_api.services.studies.study_cohort_selection import (
    StudyCohortSelectionService,
)
from clinical_mdr_api.services.studies.study_criteria_selection import (
    StudyCriteriaSelectionService,
)
from clinical_mdr_api.services.user_info import (
    UserInfoService,
)
from common import exceptions
from common.auth.user import user
from common.config import settings
from common.utils import convert_to_datetime


class _HistoryDictWrapper:
    """
    Minimal adapter satisfying ``calculate_diffs_history``'s expectation that
    ``transform_all_to_history_model(...)`` returns an object with a
    ``.dict()`` method (mirroring the response-model contract used by other
    study selections), while keeping this VO-to-dict conversion free of the
    ``changes`` key that ``calculate_diffs`` itself computes and injects.
    """

    def __init__(self, data: dict[str, Any]) -> None:
        self._data = data

    def dict(self) -> dict[str, Any]:
        return self._data


class StudyDesignPopulationService:
    _repos: MetaRepository

    def __init__(self):
        self._repos = MetaRepository()
        self.author = user().id()

    def check_if_study_exists(self, study_uid: str):
        exceptions.NotFoundException.raise_if_not(
            self._repos.study_definition_repository.study_exists_by_uid(
                study_uid=study_uid
            ),
            "Study",
            study_uid,
        )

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
            msg=f"Study Design Population can only be linked to an Activity "
            f"Instance of class '{settings.categoric_findings_class_name}'.",
        )

    def _find_cohorts_losing_data_response_value(
        self,
        study_uid: str,
        population_uid: str,
        activity_instance_uid: str | None,
    ) -> list[dict[str, str]]:
        """Linked cohorts whose Data Response Value the given instance does not offer."""
        repo = self._repos.study_design_population_repository
        cohorts = repo.find_cohort_data_response_values(
            study_uid=study_uid, population_uid=population_uid
        )
        if not cohorts:
            return []
        allowed_term_uids = {
            term["term_uid"]
            for term in self._repos.study_activity_instance_repository.find_data_response_values_by_activity_instance(
                activity_instance_uid
            )
        }
        return [
            cohort for cohort in cohorts if cohort["term_uid"] not in allowed_term_uids
        ]

    def get_data_response_value_conflicts(
        self,
        study_uid: str,
        population_uid: str,
        activity_instance_uid: str | None,
    ) -> list[StudyCohortDataResponseValueConflict]:
        self.check_if_study_exists(study_uid=study_uid)
        try:
            exceptions.NotFoundException.raise_if(
                self._repos.study_design_population_repository.find_by_uid(
                    study_uid=study_uid, population_uid=population_uid
                )
                is None,
                "Study Design Population",
                population_uid,
            )
            return [
                StudyCohortDataResponseValueConflict(
                    cohort_uid=cohort["cohort_uid"],
                    cohort_name=cohort["cohort_name"],
                    data_response_value_name=cohort["term_name"],
                )
                for cohort in self._find_cohorts_losing_data_response_value(
                    study_uid, population_uid, activity_instance_uid
                )
            ]
        finally:
            self._repos.close()

    def _clear_cohort_data_response_values(
        self, study_uid: str, cohorts: list[dict[str, str]]
    ) -> None:
        cohort_service = StudyCohortSelectionService()
        for cohort in cohorts:
            cohort_service.patch_selection(
                study_uid=study_uid,
                study_selection_uid=cohort["cohort_uid"],
                selection_update_input=StudySelectionCohortEditInput(
                    data_response_value_uid=None
                ),
                allow_outdated_population=True,
            )

    def get_data_response_values(
        self, study_uid: str, population_uid: str
    ) -> list[SimpleTermModel]:
        self.check_if_study_exists(study_uid=study_uid)
        try:
            population = self._repos.study_design_population_repository.find_by_uid(
                study_uid=study_uid, population_uid=population_uid
            )
            exceptions.NotFoundException.raise_if(
                population is None, "Study Design Population", population_uid
            )
            return [
                SimpleTermModel(**term)
                for term in self._repos.study_activity_instance_repository.find_data_response_values_by_activity_instance(
                    population.activity_instance_uid
                )
            ]
        finally:
            self._repos.close()

    @staticmethod
    def _vo_to_response_model(vo: StudyDesignPopulationVO) -> StudyDesignPopulation:
        kwargs: dict[str, Any] = {
            "uid": vo.uid,
            "group_id": vo.group_id,
            "name": vo.name,
            "definition": vo.definition,
            "notes": vo.notes,
            "population_type": vo.population_type,
            "study_cohorts": vo.study_cohorts,
            "inclusion_criteria": [],
            "exclusion_criteria": [],
            "activity_instance": (
                SimpleNameModel(
                    uid=vo.activity_instance_uid, name=vo.activity_instance_name
                )
                if vo.activity_instance_uid
                else None
            ),
            "is_activity_instance_updated": vo.activity_instance_updated,
            "order": vo.order,
        }
        if vo.start_date:
            kwargs["start_date"] = convert_to_datetime(value=vo.start_date)
        if vo.author_id:
            kwargs["author_username"] = UserInfoService.get_author_username_from_id(
                vo.author_id
            )
        return StudyDesignPopulation(**kwargs)

    def _vo_to_response_history_dict(
        self,
        vo: StudyDesignPopulationHistoryVO,
        study_uid: str,
    ) -> dict[str, Any]:
        """
        Convert a history VO into a plain dict suitable for
        ``calculate_diffs``/``calculate_diffs_history``, which build the final
        ``StudyDesignPopulationVersion`` (adding the computed ``changes``
        field) from this dict themselves.
        """
        population = self._vo_to_response_model(vo)
        return {
            **population.model_dump(),
            "study_uid": study_uid,
            "end_date": (
                convert_to_datetime(value=vo.end_date) if vo.end_date else None
            ),
            "status": vo.status,
            "change_type": vo.change_type,
        }

    @staticmethod
    def _add_criteria(
        populations: list[StudyDesignPopulation],
        study_uid: str,
        study_value_version: str | None,
    ) -> None:
        """Fill the inclusion/exclusion criteria linked to each population."""
        by_uid = {population.uid: population for population in populations}
        criteria = StudyCriteriaSelectionService().get_all_selection(
            study_uid=study_uid,
            no_brackets=True,
            study_value_version=study_value_version,
        )
        for study_criteria in criteria.items:
            type_name = (
                study_criteria.criteria_type.term_name.lower()
                if study_criteria.criteria_type
                and study_criteria.criteria_type.term_name
                else ""
            )
            source = study_criteria.criteria or study_criteria.template
            entry = StudyDesignPopulationCriteria(
                study_criteria_uid=study_criteria.study_criteria_uid,
                order=study_criteria.order,
                name_plain=source.name_plain if source else None,
            )
            for population_uid in set(study_criteria.study_design_population_uids):
                population = by_uid.get(population_uid)
                if population is None:
                    continue
                if "inclusion" in type_name:
                    population.inclusion_criteria.append(entry)
                elif "exclusion" in type_name:
                    population.exclusion_criteria.append(entry)

    def get_all_study_design_populations(
        self,
        study_uid: str,
        sort_by: dict[str, bool] | None = None,
        page_number: int = 1,
        page_size: int = 0,
        filter_by: dict[str, dict[str, Any]] | None = None,
        filter_operator: FilterOperator = FilterOperator.AND,
        total_count: bool = False,
        study_value_version: str | None = None,
    ) -> GenericFilteringReturn[StudyDesignPopulation]:
        self.check_if_study_exists(study_uid=study_uid)

        repos = self._repos
        try:
            rows = repos.study_design_population_repository.find_all_by_study(
                study_uid=study_uid,
                study_value_version=study_value_version,
            )

            items: list[StudyDesignPopulation] = [
                self._vo_to_response_model(vo) for vo in rows
            ]
            self._add_criteria(items, study_uid, study_value_version)

            return service_level_generic_filtering(
                items=items,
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
        population_uid: str,
        study_value_version: str | None = None,
    ) -> StudyDesignPopulation:
        self.check_if_study_exists(study_uid=study_uid)

        repos = self._repos
        try:
            population = repos.study_design_population_repository.find_by_uid(
                study_uid=study_uid,
                population_uid=population_uid,
                study_value_version=study_value_version,
            )
            if population is None:
                raise exceptions.NotFoundException(
                    "StudyDesignPopulation", population_uid
                )

            response = self._vo_to_response_model(population)
            self._add_criteria([response], study_uid, study_value_version)
            return response
        finally:
            repos.close()

    def get_population_audit_trail(
        self,
        study_uid: str,
        population_uid: str,
    ) -> list[StudyDesignPopulationVersion]:
        self.check_if_study_exists(study_uid=study_uid)

        repos = self._repos
        try:
            history = repos.study_design_population_repository.get_all_audit_trail(
                study_uid=study_uid,
                population_uid=population_uid,
            )

            exceptions.NotFoundException.raise_if(
                not history,
                "Study Design Population",
                population_uid,
            )

            versions = [
                self._vo_to_response_history_dict(vo, study_uid=study_uid)
                for vo in history
            ]

            return calculate_diffs(versions, StudyDesignPopulationVersion)
        finally:
            repos.close()

    def get_all_population_audit_trail(
        self,
        study_uid: str,
    ) -> list[StudyDesignPopulationVersion]:
        self.check_if_study_exists(study_uid=study_uid)

        repos = self._repos
        try:
            repository = repos.study_design_population_repository
            return calculate_diffs_history(
                get_all_object_versions=repository.get_all_audit_trail_for_study,
                transform_all_to_history_model=lambda vo: _HistoryDictWrapper(
                    self._vo_to_response_history_dict(vo, study_uid=study_uid)
                ),
                study_uid=study_uid,
                version_object_class=StudyDesignPopulationVersion,
            )
        finally:
            repos.close()

    @ensure_transaction(db)
    def create(
        self,
        study_uid: str,
        population_input: StudyDesignPopulationInput,
    ) -> StudyDesignPopulation:
        self.check_if_study_exists(study_uid=study_uid)

        repos = self._repos
        try:
            existing_rows = repos.study_design_population_repository.find_all_by_study(
                study_uid=study_uid,
            )

            self._validate_activity_instance_class(
                population_input.activity_instance_uid
            )

            new_population = StudyDesignPopulationVO(
                study_uid=study_uid,
                group_id=population_input.group_id,
                name=population_input.name,
                definition=population_input.definition,
                notes=population_input.notes,
                population_type=population_input.population_type,
                activity_instance_uid=population_input.activity_instance_uid,
                order=len(existing_rows) + 1,
                author_id=self.author,
            )

            saved_population = repos.study_design_population_repository.save(
                new_population
            )
            assert saved_population is not None
            return self._vo_to_response_model(saved_population)
        finally:
            repos.close()

    @ensure_transaction(db)
    def update(
        self,
        study_uid: str,
        population_uid: str,
        population_input: StudyDesignPopulationPatchInput,
        clear_data_response_values: bool = False,
    ) -> StudyDesignPopulation:
        self.check_if_study_exists(study_uid=study_uid)

        repos = self._repos
        try:
            # Serialises with cohort and criteria changes that validate against
            # this population
            acquire_write_lock_study_value(uid=study_uid)
            current_population = repos.study_design_population_repository.find_by_uid(
                study_uid=study_uid,
                population_uid=population_uid,
            )
            if current_population is None:
                raise exceptions.NotFoundException(
                    "StudyDesignPopulation", population_uid
                )

            fill_missing_values_in_base_model_from_reference_base_model(
                base_model_with_missing_values=population_input,
                reference_base_model=self._vo_to_response_model(current_population),
            )
            # The response nests the activity instance, so an omitted uid is not
            # filled in from the reference model
            if "activity_instance_uid" not in population_input.model_fields_set:
                population_input.activity_instance_uid = (
                    current_population.activity_instance_uid
                )

            exceptions.ValidationException.raise_if(
                current_population.activity_instance_updated
                and any(
                    getattr(population_input, field)
                    != getattr(current_population, field)
                    for field in (
                        "group_id",
                        "name",
                        "definition",
                        "notes",
                        "population_type",
                        "activity_instance_uid",
                    )
                ),
                msg="A newer version of the Activity Instance is available. Update "
                "the Design Population to it before editing.",
            )
            self._validate_activity_instance_class(
                population_input.activity_instance_uid
            )

            new_population_type = (
                population_input.population_type or current_population.population_type
            )
            exceptions.ValidationException.raise_if(
                new_population_type != StudyDesignPopulationType.STUDY_BRANCHING
                and current_population.study_cohorts,
                msg="A Design Population linked to Study Cohorts must remain "
                "of type STUDY_BRANCHING.",
            )
            if new_population_type != StudyDesignPopulationType.GENERAL:
                linked_criteria_uids = (
                    repos.study_design_population_repository.find_linked_criteria_uids(
                        study_uid=study_uid, population_uid=population_uid
                    )
                )
                exceptions.ValidationException.raise_if(
                    linked_criteria_uids,
                    msg="A Design Population linked to Study Criteria must remain "
                    f"of type GENERAL; linked criteria: {linked_criteria_uids}.",
                )

            # Accepting a newer instance version removes the values it no longer
            # offers without asking for confirmation
            accepting_new_version = current_population.activity_instance_updated
            if (
                population_input.activity_instance_uid
                != current_population.activity_instance_uid
                or accepting_new_version
            ):
                cohorts_losing_value = self._find_cohorts_losing_data_response_value(
                    study_uid=study_uid,
                    population_uid=population_uid,
                    activity_instance_uid=population_input.activity_instance_uid,
                )
                exceptions.ValidationException.raise_if(
                    cohorts_losing_value
                    and not clear_data_response_values
                    and not accepting_new_version,
                    msg="Changing the Activity Instance removes the Data "
                    "Response Value of the linked Study Cohorts "
                    f"{', '.join(c['cohort_name'] + ' (' + str(c['term_name']) + ')' for c in cohorts_losing_value)}. "
                    "Confirm by setting clear_data_response_values to true.",
                )
                self._clear_cohort_data_response_values(study_uid, cohorts_losing_value)

            current_population.edit_core_properties(
                group_id=population_input.group_id,
                name=population_input.name,
                definition=population_input.definition,
                notes=population_input.notes,
                population_type=new_population_type,
                activity_instance_uid=population_input.activity_instance_uid,
            )
            current_population.author_id = self.author

            saved_population = repos.study_design_population_repository.save(
                current_population
            )
            assert saved_population is not None
            return self._vo_to_response_model(saved_population)
        finally:
            repos.close()

    @ensure_transaction(db)
    def reorder(
        self,
        study_uid: str,
        population_uid: str,
        new_order: int,
    ) -> StudyDesignPopulation:
        self.check_if_study_exists(study_uid=study_uid)

        repos = self._repos
        try:
            repository = repos.study_design_population_repository

            new_order -= 1
            all_populations = repository.find_all_by_study(study_uid=study_uid)

            old_order = 0
            population = None
            for i, population_checked in enumerate(all_populations):
                if population_checked.uid == population_uid:
                    old_order = i
                    population = population_checked
                    break

            if population is None:
                raise exceptions.NotFoundException(
                    "StudyDesignPopulation", population_uid
                )

            exceptions.BusinessLogicException.raise_if(
                new_order < 0, msg="New order cannot be lesser than 1"
            )
            exceptions.BusinessLogicException.raise_if(
                new_order > len(all_populations) - 1,
                msg=f"New order cannot be greater than {len(all_populations)}",
            )

            if new_order > old_order:
                start_order = old_order + 1
                end_order = new_order + 1
                order_modifier = 0
            else:
                start_order = new_order
                end_order = old_order
                order_modifier = 2
            for i in range(start_order, end_order):
                replaced_population = all_populations[i]
                replaced_population.set_order(i + order_modifier)
                replaced_population.author_id = self.author
                repository.save(replaced_population)
            population.set_order(new_order + 1)
            population.author_id = self.author
            saved_population = repository.save(population)
            assert saved_population is not None
            return self._vo_to_response_model(saved_population)
        finally:
            repos.close()

    @ensure_transaction(db)
    def delete(
        self,
        study_uid: str,
        population_uid: str,
    ) -> None:
        self.check_if_study_exists(study_uid=study_uid)

        repos = self._repos
        try:
            repository = repos.study_design_population_repository

            current_population = repository.find_by_uid(
                study_uid=study_uid,
                population_uid=population_uid,
            )
            if current_population is None:
                raise exceptions.NotFoundException(
                    "StudyDesignPopulation", population_uid
                )

            # Unlinking also drops the Data Response Value, which only has
            # meaning through the population
            cohort_service = StudyCohortSelectionService()
            for cohort in current_population.study_cohorts:
                if not cohort["uid"]:
                    continue
                cohort_service.patch_selection(
                    study_uid=study_uid,
                    study_selection_uid=cohort["uid"],
                    selection_update_input=StudySelectionCohortEditInput(
                        design_population_uid=None, data_response_value_uid=None
                    ),
                )

            deleted_order = current_population.order
            current_population.author_id = self.author
            repository.save(current_population, delete_flag=True)

            # Reindex the order of the remaining (still-connected) populations
            # that came after the one just removed.
            remaining_populations = repository.find_all_by_study(study_uid=study_uid)
            for population in remaining_populations:
                if population.order is not None and population.order > deleted_order:
                    population.set_order(population.order - 1)
                    population.author_id = self.author
                    repository.save(population)
        finally:
            repos.close()
