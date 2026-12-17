import datetime
from collections.abc import Iterable
from dataclasses import dataclass

from clinical_mdr_api.domains.study_definition_aggregates.study_metadata import (
    StudyStatus,
)
from common.exceptions import AlreadyExistsException


@dataclass
class StudyDictionarySelectionVO:
    study_uid: str
    study_status: StudyStatus
    description: str | None
    start_date: datetime.datetime
    author_id: str
    dictionary_term_uid: str
    automatically_created: bool = False
    uid: str | None = None
    end_date: datetime.datetime | None = None

    def edit_core_properties(
        self,
        dictionary_term_uid: str,
        description: str | None,
    ):
        self.dictionary_term_uid = dictionary_term_uid
        self.description = description

    @staticmethod
    def ensure_codelist_not_already_selected(
        codelist_uid: str,
        codelist_name: str,
        selected_codelist_uids: Iterable[str],
    ) -> None:
        """Only one dictionary term per dictionary codelist may be selected for a study."""
        AlreadyExistsException.raise_if(
            codelist_uid in set(selected_codelist_uids),
            msg=f"A Study Dictionary Selection already exists for Dictionary Codelist '{codelist_name}' (UID '{codelist_uid}').",
        )

    @property
    def possible_actions(self):
        if self.study_status == StudyStatus.DRAFT:
            return ["edit", "delete", "lock"]
        return None


@dataclass
class StudyDictionarySelectionHistoryVO(StudyDictionarySelectionVO):
    change_type: str | None = None
