"""
Unit tests for the search of the listing of the terms of a pair of codelists
(GET /ct/paired-codelists/{codelist_uid}/terms): its table schema, which fields are searched in which
codelist of the pair, and what is done of the scores of the ranked searches.
"""

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from clinical_mdr_api.domain_repositories.controlled_terminologies.ct_term_search_repository import (
    CODELIST_TERMS_FULLTEXT_FIELDS,
    CODELIST_TERMS_SEMANTIC_FIELDS,
    TermListing,
)
from clinical_mdr_api.models.controlled_terminologies.ct_codelist import (
    CTCodelistTermListItem,
    CTPairedCodelistTermListItem,
)
from clinical_mdr_api.models.table_schema import (
    FilterKind,
    SearchMode,
    SearchRole,
    build_table_schema,
)
from clinical_mdr_api.repositories._utils import FilterOperator
from clinical_mdr_api.services.controlled_terminologies.ct_codelist import (
    CTCodelistService,
    split_paired_term_search_fields,
)
from common.exceptions import BusinessLogicException, ValidationException

CODELIST_MODULE = "clinical_mdr_api.services.controlled_terminologies.ct_codelist"
PREFERENCES = {"semantic_search_max_results": 3, "fulltext_search_max_results": 17}
NAMES_UID = "CTCodelist_NAMES"
CODES_UID = "CTCodelist_CODES"


def _by_key(schema):
    return {field.key: field for field in schema.fields}


def _modes(schema):
    return {mode.mode: mode for mode in schema.search.modes}


class TestSchema:
    schema = build_table_schema(CTPairedCodelistTermListItem)
    fields = _by_key(schema)
    modes = _modes(schema)

    def test_search_fields(self):
        assert self.schema.search.default_fields == ["sponsor_preferred_name"]
        assert self.schema.search.opt_in_fields == [
            "concept_id",
            "nci_preferred_name",
            "definition",
            "code_submission_value",
            "name_submission_value",
        ]

    def test_the_submission_values_can_be_searched_by_every_mode_but_semantic(self):
        for key in ("code_submission_value", "name_submission_value"):
            assert self.fields[key].search == SearchRole.OPT_IN
            assert key in self.modes[SearchMode.CONTAINS].fields
            assert key in self.modes[SearchMode.WORD].fields
            assert key in self.modes[SearchMode.FULLTEXT].fields
            assert key not in self.modes[SearchMode.SEMANTIC].fields

    def test_only_the_name_is_semantic(self):
        assert self.modes[SearchMode.SEMANTIC].fields == ["sponsor_preferred_name"]

    def test_the_fields_of_the_term_are_those_of_the_terms_of_a_codelist(self):
        codelist_terms = _by_key(build_table_schema(CTCodelistTermListItem))
        for key in (
            "sponsor_preferred_name",
            "concept_id",
            "nci_preferred_name",
            "definition",
            "order",
            "library_name",
            "name_status",
            "start_date",
        ):
            assert self.fields[key] == codelist_terms[key], key
        # A codelist has a single submission value per term, a pair has one per codelist
        assert "submission_value" not in self.fields

    def test_filters(self):
        assert self.fields["order"].filter == FilterKind.FACET
        assert self.fields["attributes_date"].filter == FilterKind.RANGE
        assert self.fields["name_submission_value"].filter == FilterKind.NONE
        assert self.fields["score"].search == SearchRole.NONE

    def test_fields_flagged_for_a_mode_are_implemented_by_the_search_of_a_codelist(
        self,
    ):
        # The flags say what a field can do, the search of the terms of each codelist how
        fulltext = [key for key, field in self.fields.items() if field.fulltext]
        names_fields, codes_fields = split_paired_term_search_fields(fulltext)
        assert set(names_fields) == set(CODELIST_TERMS_FULLTEXT_FIELDS)
        assert set(codes_fields) == set(CODELIST_TERMS_FULLTEXT_FIELDS)
        semantic = {key for key, field in self.fields.items() if field.semantic}
        assert semantic == CODELIST_TERMS_SEMANTIC_FIELDS

    def test_a_disabled_semantic_search(self):
        with patch(f"{CODELIST_MODULE}.settings") as mock_settings:
            mock_settings.embedding_enabled = False
            schema = CTCodelistService.get_paired_codelist_terms_table_schema()
        assert _modes(schema)[SearchMode.SEMANTIC].enabled is False
        assert _modes(schema)[SearchMode.FULLTEXT].enabled is True


class TestSplitSearchFields:
    def test_the_fields_of_the_term_are_searched_in_both_codelists(self):
        assert split_paired_term_search_fields(
            ["sponsor_preferred_name", "definition"]
        ) == (
            ["sponsor_preferred_name", "definition"],
            ["sponsor_preferred_name", "definition"],
        )

    def test_a_submission_value_is_searched_in_its_codelist_only(self):
        assert split_paired_term_search_fields(["name_submission_value"]) == (
            ["submission_value"],
            [],
        )
        assert split_paired_term_search_fields(["code_submission_value"]) == (
            [],
            ["submission_value"],
        )

    def test_combined_fields(self):
        assert split_paired_term_search_fields(
            ["concept_id", "code_submission_value", "name_submission_value"]
        ) == (["concept_id", "submission_value"], ["concept_id", "submission_value"])


def search_paired_terms(
    scores_by_codelist=None,
    found_uids=(),
    embedding_enabled=True,
    paired_uids=(CODES_UID, None),
    **kwargs,
):
    """GET /ct/paired-codelists/{codelist_uid}/terms, the uid being the names codelist by default"""
    scores_by_codelist = scores_by_codelist or {}
    service = CTCodelistService.__new__(CTCodelistService)
    service._repos = MagicMock()
    search_repository = service._repos.ct_term_search_repository

    def scores_of_codelist(**search_kwargs):
        return scores_by_codelist.get(search_kwargs["codelist_uid"], {})

    search_repository.search_fulltext_scores.side_effect = scores_of_codelist
    search_repository.search_semantic_scores.side_effect = scores_of_codelist
    listing_repository = service._repos.ct_codelist_aggregated_repository
    listing_repository.get_paired_codelist_uids.return_value = paired_uids
    listing_repository.find_paired_codelist_terms.return_value = (
        [SimpleNamespace(uid=uid) for uid in found_uids],
        len(found_uids),
    )
    with (
        patch(f"{CODELIST_MODULE}.settings") as mock_settings,
        patch(f"{CODELIST_MODULE}.embed_text", return_value=[0.1]),
        patch(f"{CODELIST_MODULE}.PreferencesRepository") as mock_preferences,
        patch(
            f"{CODELIST_MODULE}.CTPairedCodelistTermListItem.from_ct_paired_codelist_term_ar",
            side_effect=lambda ar: SimpleNamespace(term_uid=ar.uid, score=None),
        ),
    ):
        mock_settings.embedding_enabled = embedding_enabled
        mock_preferences.return_value.get_global_preferences.return_value = PREFERENCES
        result = service.get_paired_codelist_terms(
            **{"codelist_uid": NAMES_UID} | kwargs
        )
    return (
        result,
        search_repository,
        listing_repository.find_paired_codelist_terms,
    )


def calls_by_codelist(search):
    return {call.kwargs["codelist_uid"]: call.kwargs for call in search.call_args_list}


class TestPairing:
    def test_from_the_names_codelist(self):
        _, _, find_all = search_paired_terms(paired_uids=(CODES_UID, None))
        kwargs = find_all.call_args.kwargs
        assert (kwargs["names_codelist_uid"], kwargs["codes_codelist_uid"]) == (
            NAMES_UID,
            CODES_UID,
        )

    def test_from_the_codes_codelist(self):
        _, _, find_all = search_paired_terms(
            codelist_uid=CODES_UID, paired_uids=(None, NAMES_UID)
        )
        kwargs = find_all.call_args.kwargs
        assert (kwargs["names_codelist_uid"], kwargs["codes_codelist_uid"]) == (
            NAMES_UID,
            CODES_UID,
        )

    def test_an_unpaired_codelist_is_refused(self):
        with pytest.raises(BusinessLogicException, match="paired codelist"):
            search_paired_terms(paired_uids=(None, None), search="mild")


class TestUnrankedSearch:
    def test_without_search_nothing_is_searched(self):
        _, search_repository, find_all = search_paired_terms(
            page_number=2, page_size=5, total_count=True
        )

        kwargs = find_all.call_args.kwargs
        assert kwargs["search_term"] is None
        assert kwargs["search_fields"] is None
        assert kwargs["term_uids"] is None
        assert (kwargs["page_number"], kwargs["page_size"]) == (2, 5)
        assert kwargs["total_count"] is True
        assert kwargs["sort_by"] is None
        search_repository.search_fulltext_scores.assert_not_called()
        search_repository.search_semantic_scores.assert_not_called()

    def test_contains_searches_the_name_by_default_in_the_query(self):
        _, search_repository, find_all = search_paired_terms(
            search="mild", page_number=2, page_size=5
        )

        kwargs = find_all.call_args.kwargs
        assert kwargs["search_term"] == "mild"
        assert kwargs["search_fields"] == ["sponsor_preferred_name"]
        assert kwargs["search_whole_words"] is False
        assert kwargs["term_uids"] is None
        assert (kwargs["page_number"], kwargs["page_size"]) == (2, 5)
        search_repository.search_fulltext_scores.assert_not_called()

    def test_the_submission_values_are_searched_as_fields_of_the_query(self):
        _, _, find_all = search_paired_terms(
            search="MILD",
            search_mode=SearchMode.WORD,
            search_fields="name_submission_value,code_submission_value",
        )

        kwargs = find_all.call_args.kwargs
        assert kwargs["search_fields"] == [
            "name_submission_value",
            "code_submission_value",
        ]
        assert kwargs["search_whole_words"] is True

    def test_a_field_that_cannot_be_searched_is_refused(self):
        with pytest.raises(ValidationException, match="name_status"):
            search_paired_terms(search="mild", search_fields="name_status")


class TestRankedSearch:
    def test_fulltext_searches_each_codelist_with_its_own_submission_value(self):
        _, search_repository, _ = search_paired_terms(
            search="MILD",
            search_mode=SearchMode.FULLTEXT,
            search_fields="sponsor_preferred_name,name_submission_value",
            scores_by_codelist={NAMES_UID: {"A": 1.0}},
            found_uids=["A"],
        )

        calls = calls_by_codelist(search_repository.search_fulltext_scores)
        assert calls[NAMES_UID]["fields"] == [
            "sponsor_preferred_name",
            "submission_value",
        ]
        assert calls[CODES_UID]["fields"] == ["sponsor_preferred_name"]
        for kwargs in calls.values():
            assert kwargs["listing"] == TermListing.CODELIST_TERMS
            assert kwargs["max_results"] == 17
            assert kwargs["search_string"] == "MILD"

    def test_fulltext_a_codelist_without_field_to_search_is_not_searched(self):
        _, search_repository, _ = search_paired_terms(
            search="GRADE1",
            search_mode=SearchMode.FULLTEXT,
            search_fields="code_submission_value",
            scores_by_codelist={CODES_UID: {"A": 1.0}},
            found_uids=["A"],
        )

        calls = calls_by_codelist(search_repository.search_fulltext_scores)
        assert list(calls) == [CODES_UID]
        assert calls[CODES_UID]["fields"] == ["submission_value"]

    def test_the_terms_found_in_either_codelist_keep_their_best_score(self):
        result, _, find_all = search_paired_terms(
            search="mild",
            search_mode=SearchMode.FULLTEXT,
            scores_by_codelist={
                NAMES_UID: {"A": 0.5, "B": 0.9},
                CODES_UID: {"A": 0.8, "C": 0.7},
            },
            found_uids=["A", "B", "C"],
        )

        assert find_all.call_args.kwargs["term_uids"] == ["B", "A", "C"]
        assert [found.term_uid for found in result.items] == ["B", "A", "C"]
        assert [found.score for found in result.items] == [0.9, 0.8, 0.7]

    def test_the_terms_found_are_all_fetched_with_the_filters_then_paginated(self):
        filters = {"library_name": {"v": ["Sponsor"], "op": "eq"}}
        scores = {uid: 1 - index / 10 for index, uid in enumerate("ABCDE")}

        result, _, find_all = search_paired_terms(
            search="mild",
            search_mode=SearchMode.FULLTEXT,
            scores_by_codelist={NAMES_UID: scores},
            found_uids=list("ABCDE"),
            filter_by=filters,
            filter_operator=FilterOperator.OR,
            page_number=2,
            page_size=2,
            total_count=True,
        )

        kwargs = find_all.call_args.kwargs
        assert kwargs["filter_by"] == filters
        assert kwargs["filter_operator"] == FilterOperator.OR
        assert (kwargs["page_number"], kwargs["page_size"]) == (1, 0)
        assert kwargs["search_term"] is None
        assert kwargs["search_fields"] is None
        assert [found.term_uid for found in result.items] == ["C", "D"]
        assert result.total == 5

    def test_explicit_sorting_overrides_the_score_order(self):
        result, _, find_all = search_paired_terms(
            search="mild",
            search_mode=SearchMode.FULLTEXT,
            scores_by_codelist={NAMES_UID: {"B": 0.9, "A": 0.5}},
            found_uids=["A", "B"],
            sort_by={"order": True},
        )

        assert find_all.call_args.kwargs["sort_by"] == {"order": True}
        assert [found.term_uid for found in result.items] == ["A", "B"]
        assert [found.score for found in result.items] == [0.5, 0.9]

    def test_no_match(self):
        result, _, find_all = search_paired_terms(
            search="mild", search_mode=SearchMode.FULLTEXT, total_count=True
        )

        assert (result.items, result.total) == ([], 0)
        find_all.assert_not_called()

    def test_semantic_keeps_the_nearest_terms_of_the_pair(self):
        result, search_repository, find_all = search_paired_terms(
            search="severe",
            search_mode=SearchMode.SEMANTIC,
            scores_by_codelist={
                NAMES_UID: {"A": 0.9, "B": 0.6, "C": 0.5},
                CODES_UID: {"A": 0.9, "D": 0.8, "B": 0.6},
            },
            found_uids=["A", "B", "D"],
        )

        calls = calls_by_codelist(search_repository.search_semantic_scores)
        assert set(calls) == {NAMES_UID, CODES_UID}
        for kwargs in calls.values():
            assert kwargs["max_results"] == 3
            assert kwargs["embedding"] == [0.1]
        # The 3 nearest of the pair, as set by the preference
        assert find_all.call_args.kwargs["term_uids"] == ["A", "D", "B"]
        assert [found.term_uid for found in result.items] == ["A", "D", "B"]
        search_repository.search_fulltext_scores.assert_not_called()

    def test_semantic_only_searches_the_name(self):
        with pytest.raises(ValidationException, match="code_submission_value"):
            search_paired_terms(
                search="mild",
                search_mode=SearchMode.SEMANTIC,
                search_fields="code_submission_value",
            )

    def test_disabled_semantic_search(self):
        with pytest.raises(ValidationException, match="disabled"):
            search_paired_terms(
                search="mild",
                search_mode=SearchMode.SEMANTIC,
                embedding_enabled=False,
            )
