import json
from collections.abc import Collection
from typing import Any, NamedTuple
from uuid import uuid4

from neomodel import db

from clinical_mdr_api.domain_repositories.study_definitions.study_definition_repository_impl import (
    StudyDefinitionRepositoryImpl,
)
from clinical_mdr_api.models.study_selections.study_protocol_soa_layout import (
    StudyProtocolSoaCustomRow,
    StudyProtocolSoaCustomRowEditInput,
    StudyProtocolSoaCustomRowInput,
    StudyProtocolSoaMergedSoaGroups,
    StudyProtocolSoaRowOrder,
)
from clinical_mdr_api.services._meta_repository import MetaRepository
from clinical_mdr_api.services.studies.study import (
    StudyService,
    validate_if_study_is_not_locked,
)
from common.auth.user import user
from common.config import settings
from common.exceptions import NotFoundException, ValidationException


class ProtocolSoaLayout(NamedTuple):
    custom_rows: list[StudyProtocolSoaCustomRow]
    row_order: list[str]
    # None until stored: the hidden SoA groups are the merged ones
    merged_soa_groups: StudyProtocolSoaMergedSoaGroups | None


def _custom_rows(
    document: list[dict[str, Any]] | None,
) -> list[StudyProtocolSoaCustomRow]:
    return [StudyProtocolSoaCustomRow(**row) for row in document or []]


class StudyProtocolSoaLayoutService:
    """User-defined layout of the Protocol SoA: custom rows and row order.

    Each is stored per study as one JSON document, and applied to the Protocol SoA
    by StudyFlowchartService.
    """

    _repos: MetaRepository

    def __init__(self):
        self.author_id = user().id()
        self._repos = MetaRepository(self.author_id)

    @staticmethod
    def _load_all(
        study_uid: str,
        field_names: Collection[str],
        study_value_version: str | None = None,
        for_update: bool = False,
    ) -> dict[str, Any]:
        """The documents saved, by field name"""
        documents = StudyDefinitionRepositoryImpl.get_protocol_soa_layout(
            study_uid=study_uid,
            field_names=field_names,
            study_value_version=study_value_version,
            for_update=for_update,
        )
        return {name: json.loads(raw) for name, raw in documents.items() if raw}

    @staticmethod
    def _load(
        study_uid: str,
        field_name: str,
        study_value_version: str | None = None,
        for_update: bool = False,
    ) -> Any:
        return StudyProtocolSoaLayoutService._load_all(
            study_uid, (field_name,), study_value_version, for_update
        ).get(field_name)

    def _save(self, study_uid: str, field_name: str, document: Any) -> None:
        self._repos.study_definition_repository.save_protocol_soa_layout(
            study_uid=study_uid, field_name=field_name, value=json.dumps(document)
        )

    # The loaders below need no authenticated user, they are used to build the SoA

    @staticmethod
    def load_layout(
        study_uid: str, study_value_version: str | None = None
    ) -> ProtocolSoaLayout:
        """The whole layout, read at once to build the Protocol SoA"""
        documents = StudyProtocolSoaLayoutService._load_all(
            study_uid, settings.study_protocol_soa_layout_fields, study_value_version
        )
        merged = documents.get(settings.study_protocol_soa_merged_soa_groups_field)
        return ProtocolSoaLayout(
            custom_rows=_custom_rows(
                documents.get(settings.study_protocol_soa_custom_rows_field)
            ),
            row_order=documents.get(settings.study_protocol_soa_row_order_field) or [],
            merged_soa_groups=(
                None if merged is None else StudyProtocolSoaMergedSoaGroups(**merged)
            ),
        )

    @staticmethod
    def load_custom_rows(
        study_uid: str, study_value_version: str | None = None
    ) -> list[StudyProtocolSoaCustomRow]:
        return _custom_rows(
            StudyProtocolSoaLayoutService._load(
                study_uid,
                settings.study_protocol_soa_custom_rows_field,
                study_value_version,
            )
        )

    @staticmethod
    def load_row_order(
        study_uid: str, study_value_version: str | None = None
    ) -> list[str]:
        return (
            StudyProtocolSoaLayoutService._load(
                study_uid,
                settings.study_protocol_soa_row_order_field,
                study_value_version,
            )
            or []
        )

    # Merged SoA groups, see StudyProtocolSoaMergedSoaGroups

    def soa_group_visibility_changed(
        self,
        study_uid: str,
        study_soa_group_uid: str,
        shown: bool,
    ) -> None:
        """
        Keeps the Protocol SoA rows in place when a StudySoAGroup is shown or hidden.

        Stores the merged SoA groups on the first change, as the SoA groups hidden before
        it, and takes a merged SoA group that is shown out of the merged ones. Called in
        the transaction of the change, after it is saved.
        """

        document = self._load(
            study_uid,
            settings.study_protocol_soa_merged_soa_groups_field,
            for_update=True,
        )
        if document is None:
            # The SoA groups are only needed for the first change of the study
            hidden_before = {
                soa_group.study_selection_uid
                for soa_group in self._repos.study_soa_group_repository.find_by_study(
                    study_uid
                ).study_objects_selection
                if not soa_group.show_soa_group_in_protocol_flowchart
            }
            if shown:
                hidden_before.add(study_soa_group_uid)
            else:
                hidden_before.discard(study_soa_group_uid)
            merged_soa_groups = StudyProtocolSoaMergedSoaGroups(
                merged=sorted(hidden_before)
            )
        else:
            merged_soa_groups = StudyProtocolSoaMergedSoaGroups(**document)

        if shown and study_soa_group_uid in merged_soa_groups.merged:
            merged_soa_groups.merged.remove(study_soa_group_uid)
            merged_soa_groups.pulled.append(study_soa_group_uid)
            self._drop_from_row_order(study_uid, study_soa_group_uid)
        elif document is not None:
            return

        self._save(
            study_uid,
            settings.study_protocol_soa_merged_soa_groups_field,
            merged_soa_groups.model_dump(),
        )

    def _drop_from_row_order(self, study_uid: str, uid: str) -> None:
        """
        Removes a uid from the row order: of a deleted custom row, or of a SoA group taken out
        of the merged ones, which was ordered as their hidden row and is now placed by its rows
        """

        field_name = settings.study_protocol_soa_row_order_field
        row_order = self._load(study_uid, field_name, for_update=True)
        if isinstance(row_order, list) and uid in row_order:
            self._save(
                study_uid, field_name, [other for other in row_order if other != uid]
            )

    # Row order, a list of row uids

    def get_row_order(
        self, study_uid: str, study_value_version: str | None = None
    ) -> StudyProtocolSoaRowOrder:
        StudyService.check_if_study_uid_and_version_exists(
            study_uid, study_value_version
        )
        return StudyProtocolSoaRowOrder(
            uids=self.load_row_order(study_uid, study_value_version)
        )

    @db.transaction
    @validate_if_study_is_not_locked("study_uid", 1)
    def put_row_order(
        self, study_uid: str, row_order: StudyProtocolSoaRowOrder
    ) -> StudyProtocolSoaRowOrder:
        self._check_row_uids_exist(study_uid, row_order.uids)
        uids = list(dict.fromkeys(row_order.uids))
        self._save(study_uid, settings.study_protocol_soa_row_order_field, uids)
        return StudyProtocolSoaRowOrder(uids=uids)

    def _check_row_uids_exist(self, study_uid: str, uids: list[str]) -> None:
        """Raises if a uid is neither of a study selection of the study nor of a custom row"""

        candidates = set(uids) - {row.uid for row in self.load_custom_rows(study_uid)}
        if not candidates:
            return
        found = StudyDefinitionRepositoryImpl.get_study_selection_uids_in_latest_study_value(
            study_uid, list(candidates)
        )
        missing = candidates - found
        unknown = [uid for uid in dict.fromkeys(uids) if uid in missing]
        ValidationException.raise_if(
            unknown,
            msg=f"Rows not found in the Protocol SoA of the study: {', '.join(unknown)}",
        )

    def _check_activities_exist(self, study_uid: str, activity_uids: list[str]) -> None:
        """Raises if a uid is not of a StudyActivity of the study"""

        if not activity_uids:
            return
        found = StudyDefinitionRepositoryImpl.get_study_selection_uids_in_latest_study_value(
            study_uid, activity_uids, activities_only=True
        )
        unknown = [uid for uid in dict.fromkeys(activity_uids) if uid not in found]
        ValidationException.raise_if(
            unknown,
            msg=f"StudyActivities not found in the study: {', '.join(unknown)}",
        )

    # Custom rows

    def _load_custom_rows_for_update(self, study_uid: str) -> list[dict[str, Any]]:
        return (
            self._load(
                study_uid,
                settings.study_protocol_soa_custom_rows_field,
                for_update=True,
            )
            or []
        )

    def _save_custom_rows(self, study_uid: str, rows: list[dict[str, Any]]) -> None:
        self._save(study_uid, settings.study_protocol_soa_custom_rows_field, rows)

    @staticmethod
    def _check_activities_not_linked_elsewhere(
        rows: list[dict[str, Any]], custom_row: StudyProtocolSoaCustomRow
    ) -> None:
        linked_elsewhere = {
            uid
            for row in rows
            if row["uid"] != custom_row.uid
            for uid in row["activity_uids"]
        }
        taken = [uid for uid in custom_row.activity_uids if uid in linked_elsewhere]
        ValidationException.raise_if(
            taken,
            msg=f"StudyActivities already linked to another custom row: {', '.join(taken)}",
        )

    def get_custom_rows(
        self, study_uid: str, study_value_version: str | None = None
    ) -> list[StudyProtocolSoaCustomRow]:
        StudyService.check_if_study_uid_and_version_exists(
            study_uid, study_value_version
        )
        return self.load_custom_rows(study_uid, study_value_version)

    @db.transaction
    @validate_if_study_is_not_locked("study_uid", 1)
    def create_custom_row(
        self, study_uid: str, custom_row_input: StudyProtocolSoaCustomRowInput
    ) -> StudyProtocolSoaCustomRow:
        self._check_activities_exist(study_uid, custom_row_input.activity_uids)
        rows = self._load_custom_rows_for_update(study_uid)
        custom_row = StudyProtocolSoaCustomRow(
            uid=f"CustomSoaRow_{uuid4().hex}",
            **custom_row_input.model_dump(exclude={"activity_uids"}),
            activity_uids=list(dict.fromkeys(custom_row_input.activity_uids)),
        )
        self._check_activities_not_linked_elsewhere(rows, custom_row)
        # Custom rows not in the row order are placed on top, newest first
        rows.insert(0, custom_row.model_dump())
        self._save_custom_rows(study_uid, rows)
        return custom_row

    @db.transaction
    @validate_if_study_is_not_locked("study_uid", 1)
    def edit_custom_row(
        self,
        study_uid: str,
        custom_row_uid: str,
        custom_row_input: StudyProtocolSoaCustomRowEditInput,
    ) -> StudyProtocolSoaCustomRow:
        rows = self._load_custom_rows_for_update(study_uid)
        index = next(
            (i for i, row in enumerate(rows) if row["uid"] == custom_row_uid), -1
        )
        NotFoundException.raise_if(index < 0, "Protocol SoA custom row", custom_row_uid)

        changes = custom_row_input.model_dump(exclude_unset=True, exclude_none=True)
        if "activity_uids" in changes:
            changes["activity_uids"] = list(dict.fromkeys(changes["activity_uids"]))
            self._check_activities_exist(study_uid, changes["activity_uids"])
        custom_row = StudyProtocolSoaCustomRow(**{**rows[index], **changes})
        self._check_activities_not_linked_elsewhere(rows, custom_row)

        rows[index] = custom_row.model_dump()
        self._save_custom_rows(study_uid, rows)
        return custom_row

    @db.transaction
    @validate_if_study_is_not_locked("study_uid", 1)
    def delete_custom_row(self, study_uid: str, custom_row_uid: str) -> None:
        rows = self._load_custom_rows_for_update(study_uid)
        remaining = [row for row in rows if row["uid"] != custom_row_uid]
        NotFoundException.raise_if(
            len(remaining) == len(rows), "Protocol SoA custom row", custom_row_uid
        )
        self._save_custom_rows(study_uid, remaining)
        self._drop_from_row_order(study_uid, custom_row_uid)
