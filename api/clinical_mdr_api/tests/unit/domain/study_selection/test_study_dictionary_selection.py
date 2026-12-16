import datetime

import pytest

from clinical_mdr_api.domains.study_definition_aggregates.study_metadata import (
    StudyStatus,
)
from clinical_mdr_api.domains.study_selections.study_selection_dictionary import (
    StudyDictionarySelectionVO,
)
from common.exceptions import AlreadyExistsException


def _vo(study_status: StudyStatus = StudyStatus.DRAFT) -> StudyDictionarySelectionVO:
    return StudyDictionarySelectionVO(
        study_uid="Study_000001",
        study_status=study_status,
        description="desc",
        start_date=datetime.datetime.now(datetime.UTC),
        author_id="author",
        dictionary_term_uid="DictionaryTerm_000001",
    )


def test__edit_core_properties__replaces_term_and_description():
    vo = _vo()

    vo.edit_core_properties(
        dictionary_term_uid="DictionaryTerm_000002", description="new"
    )

    assert vo.dictionary_term_uid == "DictionaryTerm_000002"
    assert vo.description == "new"


def test__ensure_codelist_not_already_selected__passes_for_unused_codelist():
    StudyDictionarySelectionVO.ensure_codelist_not_already_selected(
        codelist_uid="DictionaryCodelist_000002",
        codelist_name="SNOMED",
        selected_codelist_uids=["DictionaryCodelist_000001"],
    )


def test__ensure_codelist_not_already_selected__raises_for_used_codelist():
    with pytest.raises(AlreadyExistsException) as exc_info:
        StudyDictionarySelectionVO.ensure_codelist_not_already_selected(
            codelist_uid="DictionaryCodelist_000001",
            codelist_name="SNOMED",
            selected_codelist_uids=["DictionaryCodelist_000001"],
        )

    assert "SNOMED" in str(exc_info.value)


@pytest.mark.parametrize(
    "study_status, expected",
    [
        (StudyStatus.DRAFT, ["edit", "delete", "lock"]),
        (StudyStatus.LOCKED, None),
    ],
)
def test__possible_actions__depend_on_study_status(study_status, expected):
    assert _vo(study_status).possible_actions == expected
