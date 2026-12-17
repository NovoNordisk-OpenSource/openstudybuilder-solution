from dataclasses import replace
from typing import Any

from neomodel import db

from clinical_mdr_api.domain_repositories._utils.helpers import (
    acquire_write_lock_study_value,
)
from clinical_mdr_api.domains.study_selections.study_data_supplier import (
    StudyDataSupplierInputVO,
    StudyDataSupplierSaveVO,
    StudyDataSupplierSelectionAR,
    StudyDataSupplierVO,
)
from clinical_mdr_api.models.controlled_terminologies.ct_term import (
    SimpleCodelistTermModel,
)
from clinical_mdr_api.models.study_selections.study_selection import (
    StudySelectionDataSupplier,
    StudySelectionDataSupplierInput,
    StudySelectionDataSupplierNewOrder,
    StudySelectionDataSupplierSyncInput,
)
from clinical_mdr_api.repositories._utils import FilterOperator
from clinical_mdr_api.services._meta_repository import MetaRepository
from clinical_mdr_api.services._utils import (
    ensure_transaction,
    service_level_generic_filtering,
    service_level_generic_header_filtering,
)
from common.auth.user import user
from common.config import settings
from common.exceptions import BusinessLogicException, NotFoundException


class StudyDataSupplierSelectionService:
    _repos: MetaRepository

    def __init__(self):
        self._repos = MetaRepository()
        self.author = user().id()

    @property
    def _repository(self):
        return self._repos.study_data_supplier_repository

    def _find_type(
        self, type_uid: str | None, at_specific_date_time=None
    ) -> SimpleCodelistTermModel | None:
        return SimpleCodelistTermModel.from_term_uid_and_codelist_submval(
            type_uid,
            settings.data_supplier_type_cl_submval,
            find_codelist_term_by_uid_and_submission_value=self._repos.ct_codelist_name_repository.get_codelist_term_by_uid_and_submval,
            at_specific_date_time=at_specific_date_time,
        )

    def _to_response(
        self, selection: StudyDataSupplierVO
    ) -> StudySelectionDataSupplier:
        return StudySelectionDataSupplier(
            study_uid=selection.study_uid,
            study_version=selection.study_version,
            study_data_supplier_uid=selection.study_data_supplier_uid,
            study_data_supplier_order=selection.study_data_supplier_order,
            study_data_supplier_type=self._find_type(
                selection.study_data_supplier_type_uid,
                selection.study_effective_date,
            ),
            data_supplier_uid=selection.data_supplier_uid,
            name=selection.name,
            description=selection.description,
            order=selection.order,
            api_base_url=selection.api_base_url,
            ui_base_url=selection.ui_base_url,
            blinded=selection.blinded,
            start_date=selection.start_date,  # type: ignore[arg-type]
            author_username=selection.author_username,
            end_date=selection.end_date,
            change_type=selection.change_type,
        )

    def _type_name(self, type_uid: str | None) -> str:
        term = self._find_type(type_uid)
        return term.term_name if term and term.term_name else "Unknown"

    def _load_ar(self, study_uid: str) -> StudyDataSupplierSelectionAR:
        return StudyDataSupplierSelectionAR.from_selections(
            study_uid, self._repository.retrieve(study_uid)
        )

    def _ensure_data_supplier_exists(self, data_supplier_uid: str) -> None:
        if not self._repos.data_supplier_repository.exists_by(
            "uid", data_supplier_uid, True
        ):
            raise BusinessLogicException(
                msg=f"DataSupplier with UID '{data_supplier_uid}' doesn't exist."
            )

    def _ensure_not_used_by_activity_instances(
        self, study_uid: str, study_data_supplier_uid: str
    ):
        if self._repository.is_used_by_study_activity_instances(
            study_uid, study_data_supplier_uid
        ):
            raise BusinessLogicException(
                msg=f"Study Data Supplier with UID '{study_data_supplier_uid}' "
                "is used by one or more Study Activity Instances and cannot be deleted."
            )

    @staticmethod
    def _to_input_vo(
        selection_input: StudySelectionDataSupplierInput,
        study_data_supplier_type_uid: str | None = None,
    ) -> StudyDataSupplierInputVO:
        return StudyDataSupplierInputVO(
            data_supplier_uid=selection_input.data_supplier_uid,
            study_data_supplier_type_uid=(
                study_data_supplier_type_uid
                or selection_input.study_data_supplier_type_uid
            ),
            blinded=selection_input.blinded,
            provided_fields=frozenset(selection_input.model_fields_set),
        )

    @ensure_transaction(db)
    def get_all_selections(
        self,
        study_uid: str | None = None,
        sort_by: dict[str, bool] | None = None,
        page_number: int = 1,
        page_size: int = 0,
        filter_by: dict[str, dict[str, Any]] | None = None,
        filter_operator: FilterOperator = FilterOperator.AND,
        total_count: bool = False,
        study_value_version: str | None = None,
    ):
        items = [
            self._to_response(selection)
            for selection in self._repository.retrieve(
                study_uid, study_value_version=study_value_version
            )
        ]

        return service_level_generic_filtering(
            items=items,
            filter_by=filter_by,
            filter_operator=filter_operator,
            sort_by=sort_by,
            total_count=total_count,
            page_number=page_number,
            page_size=page_size,
        )

    @ensure_transaction(db)
    def get_selection(self, study_uid: str, study_data_supplier_uid: str):
        selections = self._repository.retrieve(study_uid, study_data_supplier_uid)
        if not selections:
            raise NotFoundException("Study Data Supplier", study_data_supplier_uid)
        return self._to_response(selections[0])

    @ensure_transaction(db)
    def get_audit_trail(
        self, study_uid: str, study_data_supplier_uid: str | None = None
    ):
        return [
            self._to_response(selection)
            for selection in self._repository.retrieve_audit_trail(
                study_uid, study_data_supplier_uid
            )
        ]

    @ensure_transaction(db)
    def get_distinct_values_for_header(
        self,
        field_name: str,
        study_uid: str | None = None,
        search_string: str = "",
        filter_by: dict[str, dict[str, Any]] | None = None,
        filter_operator: FilterOperator = FilterOperator.AND,
        page_size: int = 10,
        study_value_version: str | None = None,
    ):
        items = [
            self._to_response(selection)
            for selection in self._repository.retrieve(
                study_uid, study_value_version=study_value_version
            )
        ]

        return service_level_generic_header_filtering(
            items=items,
            field_name=field_name,
            search_string=search_string,
            filter_by=filter_by,
            filter_operator=filter_operator,
            page_size=page_size,
        )

    def _to_save_vo(
        self,
        study_uid: str,
        input_vo: StudyDataSupplierInputVO,
        order: int,
        uid: str | None = None,
    ) -> StudyDataSupplierSaveVO:
        return StudyDataSupplierSaveVO(
            study_uid=study_uid,
            uid=uid,
            order=order,
            data_supplier_uid=input_vo.data_supplier_uid,
            study_data_supplier_type_uid=input_vo.study_data_supplier_type_uid,
            blinded=input_vo.blinded,
            provided_fields=input_vo.provided_fields,
        )

    def _with_effective_type(
        self, input_vo: StudyDataSupplierInputVO
    ) -> StudyDataSupplierInputVO:
        """A selection without a type is stored with the type of the library data supplier."""
        if input_vo.study_data_supplier_type_uid is not None:
            return input_vo
        return replace(
            input_vo,
            study_data_supplier_type_uid=self._repository.get_default_type_uid(
                input_vo.data_supplier_uid
            ),
        )

    def _reload(self, study_uid: str, study_data_supplier_uid: str):
        return self._to_response(
            self._repository.retrieve(study_uid, study_data_supplier_uid)[0]
        )

    def _apply_order_changes(
        self, study_uid: str, changes: list[tuple[StudyDataSupplierVO, int]]
    ) -> None:
        for selection, position in changes:
            self._repository.save(
                StudyDataSupplierSaveVO(
                    study_uid=study_uid,
                    uid=selection.study_data_supplier_uid,
                    order=position,
                    data_supplier_uid=selection.data_supplier_uid,
                )
            )

    def _create(self, study_uid: str, input_vo: StudyDataSupplierInputVO, order: int):
        return self._repository.save(self._to_save_vo(study_uid, input_vo, order))

    def _update(
        self,
        study_uid: str,
        selection: StudyDataSupplierVO,
        input_vo: StudyDataSupplierInputVO,
    ):
        return self._repository.save(
            self._to_save_vo(
                study_uid,
                input_vo,
                selection.study_data_supplier_order or 1,
                selection.study_data_supplier_uid,
            ),
            refresh=True,
        )

    def _delete(
        self,
        study_uid: str,
        selections_ar: StudyDataSupplierSelectionAR,
        study_data_supplier_uid: str,
    ):
        selection = selections_ar.get(study_data_supplier_uid)
        NotFoundException.raise_if(
            selection is None, "Study Data Supplier", study_data_supplier_uid
        )
        self._ensure_not_used_by_activity_instances(study_uid, study_data_supplier_uid)
        self._repository.save(
            StudyDataSupplierSaveVO(
                study_uid=study_uid,
                uid=study_data_supplier_uid,
                order=selection.study_data_supplier_order or 1,
                data_supplier_uid=selection.data_supplier_uid,
            ),
            delete_flag=True,
        )
        self._apply_order_changes(
            study_uid, selections_ar.plan_after_delete(study_data_supplier_uid)
        )

    @ensure_transaction(db)
    def make_selection(
        self,
        study_uid: str,
        selection_input: StudySelectionDataSupplierInput,
    ):
        acquire_write_lock_study_value(study_uid)
        self._ensure_data_supplier_exists(selection_input.data_supplier_uid)

        input_vo = self._with_effective_type(self._to_input_vo(selection_input))
        selections_ar = self._load_ar(study_uid)
        selections_ar.ensure_unique(
            input_vo.data_supplier_uid,
            input_vo.study_data_supplier_type_uid,
            self._type_name,
        )

        uid = self._create(study_uid, input_vo, selections_ar.next_order())
        return self._reload(study_uid, uid)

    @ensure_transaction(db)
    def update_selection(
        self,
        study_uid: str,
        study_data_supplier_uid: str,
        selection_input: StudySelectionDataSupplierInput,
    ):
        acquire_write_lock_study_value(study_uid)
        self._ensure_data_supplier_exists(selection_input.data_supplier_uid)

        selections_ar = self._load_ar(study_uid)
        selection = selections_ar.get(study_data_supplier_uid)
        if selection is None:
            raise NotFoundException(
                msg=f"There is no selection between the Study Data Supplier with UID '{study_data_supplier_uid}' and the study."
            )
        input_vo = self._with_effective_type(
            self._to_input_vo(
                selection_input,
                selections_ar.resolve_type_uid(
                    study_data_supplier_uid,
                    selection_input.study_data_supplier_type_uid,
                ),
            )
        )
        selections_ar.ensure_unique(
            input_vo.data_supplier_uid,
            input_vo.study_data_supplier_type_uid,
            self._type_name,
            exclude_study_data_supplier_uid=study_data_supplier_uid,
        )

        self._update(study_uid, selection, input_vo)
        return self._reload(study_uid, study_data_supplier_uid)

    @ensure_transaction(db)
    def delete_selection(self, study_uid: str, study_data_supplier_uid: str):
        acquire_write_lock_study_value(study_uid)
        self._delete(study_uid, self._load_ar(study_uid), study_data_supplier_uid)

    @ensure_transaction(db)
    def set_order(
        self,
        study_uid: str,
        study_data_supplier_uid: str,
        order: StudySelectionDataSupplierNewOrder,
    ):
        acquire_write_lock_study_value(study_uid)
        changes = self._load_ar(study_uid).plan_reorder(
            study_data_supplier_uid, order.new_order
        )
        self._apply_order_changes(study_uid, changes)
        return self._reload(study_uid, study_data_supplier_uid)

    @ensure_transaction(db)
    def sync_selections(
        self,
        study_uid: str,
        sync_input: StudySelectionDataSupplierSyncInput,
    ) -> list[StudySelectionDataSupplier]:
        """Sync study data suppliers to match the desired state.

        Validates all inputs first - if duplicates are found, rejects the entire
        request with an error. No changes are made unless all validation passes.

        A duplicate is defined as the same (data_supplier_uid, study_data_supplier_type_uid)
        combination appearing more than once. The same data supplier can appear multiple
        times with different types.
        """
        for supplier in sync_input.suppliers:
            self._ensure_data_supplier_exists(supplier.data_supplier_uid)

        desired = [
            self._with_effective_type(self._to_input_vo(s))
            for s in sync_input.suppliers
        ]
        StudyDataSupplierSelectionAR.ensure_no_duplicates(desired)

        acquire_write_lock_study_value(study_uid)
        plan = self._load_ar(study_uid).plan_sync(desired)

        selections_ar = self._load_ar(study_uid)
        for selection in plan.to_delete:
            self._delete(study_uid, selections_ar, selection.study_data_supplier_uid)
            selections_ar = self._load_ar(study_uid)

        for supplier_input in plan.to_create:
            self._create(study_uid, supplier_input, selections_ar.next_order())
            selections_ar = self._load_ar(study_uid)

        for selection, supplier_input in plan.to_update:
            current = selections_ar.get(selection.study_data_supplier_uid)
            self._update(study_uid, current or selection, supplier_input)

        return [
            self._to_response(selection)
            for selection in self._repository.retrieve(study_uid)
        ]
