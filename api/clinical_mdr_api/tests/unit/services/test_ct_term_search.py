"""
Unit tests for the search of the terms listing (GET /ct/terms) and of the listing of the terms of a codelist,
in the services: which fields are searched, how, and what is done of the scores of the ranked searches.
"""

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from clinical_mdr_api.domain_repositories.controlled_terminologies.ct_term_search_repository import (
    TermListing,
)
from clinical_mdr_api.models.table_schema import SearchMode
from clinical_mdr_api.repositories._utils import FilterOperator
from clinical_mdr_api.services.controlled_terminologies.ct_codelist import (
    CTCodelistService,
)
from clinical_mdr_api.services.controlled_terminologies.ct_term import CTTermService
from common.exceptions import ValidationException

TERM_MODULE = "clinical_mdr_api.services.controlled_terminologies.ct_term"
CODELIST_MODULE = "clinical_mdr_api.services.controlled_terminologies.ct_codelist"
PREFERENCES = {"semantic_search_max_results": 42, "fulltext_search_max_results": 17}


def search_terms(scores=None, found_uids=(), embedding_enabled=True, **kwargs):
    """GET /ct/terms"""
    service = CTTermService.__new__(CTTermService)
    service._repos = MagicMock()
    service._repos.ct_codelist_attribute_repository.codelist_exists.return_value = True
    service._repos.ct_codelist_name_repository.codelist_specific_exists_by_name.return_value = (
        True
    )
    search_repository = service._repos.ct_term_search_repository
    search_repository.search_fulltext_scores.return_value = scores or {}
    search_repository.search_semantic_scores.return_value = scores or {}
    listing_repository = service._repos.ct_term_aggregated_repository
    listing_repository.find_all_aggregated_result.return_value = (
        [(SimpleNamespace(uid=uid), MagicMock(), MagicMock()) for uid in found_uids],
        len(found_uids),
    )
    with (
        patch(f"{TERM_MODULE}.settings") as mock_settings,
        patch(f"{TERM_MODULE}.embed_text", return_value=[0.1]),
        patch(f"{TERM_MODULE}.PreferencesRepository") as mock_preferences,
        patch(
            f"{TERM_MODULE}.CTTermListItem.from_ct_term_ars",
            side_effect=lambda ct_term_name_ar, **_: SimpleNamespace(
                term_uid=ct_term_name_ar.uid, score=None
            ),
        ),
    ):
        mock_settings.embedding_enabled = embedding_enabled
        mock_preferences.return_value.get_global_preferences.return_value = PREFERENCES
        arguments = {
            "codelist_uid": None,
            "codelist_name": None,
            "library": None,
            "package": None,
        } | kwargs
        result = service.get_all_terms(**arguments)
    return result, search_repository, listing_repository.find_all_aggregated_result


def search_codelist_terms(scores=None, found_uids=(), embedding_enabled=True, **kwargs):
    """GET /ct/codelists/{codelist_uid}/terms"""
    service = CTCodelistService.__new__(CTCodelistService)
    service._repos = MagicMock()
    search_repository = service._repos.ct_term_search_repository
    search_repository.search_fulltext_scores.return_value = scores or {}
    search_repository.search_semantic_scores.return_value = scores or {}
    listing_repository = service._repos.ct_codelist_aggregated_repository
    listing_repository.find_all_terms_aggregated_result.return_value = (
        [SimpleNamespace(uid=uid) for uid in found_uids],
        len(found_uids),
    )
    with (
        patch(f"{CODELIST_MODULE}.settings") as mock_settings,
        patch(f"{CODELIST_MODULE}.embed_text", return_value=[0.1]),
        patch(f"{CODELIST_MODULE}.PreferencesRepository") as mock_preferences,
        patch(
            f"{CODELIST_MODULE}.CTCodelistTermListItem.from_ct_codelist_term_ar",
            side_effect=lambda ar, **_: SimpleNamespace(term_uid=ar.uid, score=None),
        ),
    ):
        mock_settings.embedding_enabled = embedding_enabled
        mock_preferences.return_value.get_global_preferences.return_value = PREFERENCES
        result = service.list_terms(**{"codelist_uid": "CTCodelist_000001"} | kwargs)
    return (
        result,
        search_repository,
        listing_repository.find_all_terms_aggregated_result,
    )


TERMS = {
    "default_fields": [
        "name.sponsor_preferred_name",
        "attributes.nci_preferred_name",
        "attributes.synonyms",
    ],
    "opt_in_field": "attributes.definition",
    "invalid_field": "name.status",
    "search": search_terms,
}
CODELIST_TERMS = {
    "default_fields": ["sponsor_preferred_name"],
    "opt_in_field": "submission_value",
    "invalid_field": "name_status",
    "search": search_codelist_terms,
}


@pytest.fixture(params=[TERMS, CODELIST_TERMS], ids=["terms", "codelist-terms"])
def listing(request):
    return SimpleNamespace(**request.param)


class TestUnrankedSearch:
    def test_without_search_nothing_is_searched(self, listing):
        _, _, find_all = listing.search(page_number=2, page_size=5)

        kwargs = find_all.call_args.kwargs
        assert kwargs["search_term"] is None
        assert kwargs["search_fields"] is None
        assert kwargs["term_uids"] is None
        assert (kwargs["page_number"], kwargs["page_size"]) == (2, 5)

    def test_contains_searches_the_default_fields_and_is_paginated_by_the_query(
        self, listing
    ):
        _, search_repository, find_all = listing.search(
            search="mild", page_number=2, page_size=5
        )

        kwargs = find_all.call_args.kwargs
        assert kwargs["search_term"] == "mild"
        assert kwargs["search_fields"] == listing.default_fields
        assert kwargs["search_whole_words"] is False
        assert kwargs["term_uids"] is None
        assert (kwargs["page_number"], kwargs["page_size"]) == (2, 5)
        search_repository.search_fulltext_scores.assert_not_called()
        search_repository.search_semantic_scores.assert_not_called()

    def test_opt_in_fields_can_be_added_to_the_default_ones(self, listing):
        requested = ",".join([*listing.default_fields, listing.opt_in_field])

        _, _, find_all = listing.search(search="mild", search_fields=requested)

        assert find_all.call_args.kwargs["search_fields"] == [
            *listing.default_fields,
            listing.opt_in_field,
        ]

    def test_an_opt_in_field_can_replace_the_default_one(self, listing):
        _, _, find_all = listing.search(
            search="mild", search_fields=listing.opt_in_field
        )
        assert find_all.call_args.kwargs["search_fields"] == [listing.opt_in_field]

    def test_word_searches_whole_words(self, listing):
        _, _, find_all = listing.search(search="mild", search_mode=SearchMode.WORD)
        assert find_all.call_args.kwargs["search_whole_words"] is True

    def test_a_field_that_cannot_be_searched_is_refused(self, listing):
        with pytest.raises(ValidationException, match=listing.invalid_field):
            listing.search(search="mild", search_fields=listing.invalid_field)

    def test_search_fields_without_search_are_ignored(self, listing):
        _, _, find_all = listing.search(search_fields=listing.invalid_field)
        assert find_all.call_args.kwargs["search_fields"] is None


class TestRankedSearch:
    @pytest.mark.parametrize("search_mode", [SearchMode.FULLTEXT, SearchMode.SEMANTIC])
    def test_results_are_ordered_by_decreasing_score_by_default(
        self, listing, search_mode
    ):
        result, _, _ = listing.search(
            search="mild",
            search_mode=search_mode,
            scores={"A": 0.5, "B": 0.9, "C": 0.7},
            found_uids=["A", "B", "C"],
        )

        assert [found.term_uid for found in result.items] == ["B", "C", "A"]
        assert [found.score for found in result.items] == [0.9, 0.7, 0.5]

    def test_explicit_sorting_overrides_the_score_order(self, listing):
        result, _, find_all = listing.search(
            search="mild",
            search_mode=SearchMode.FULLTEXT,
            scores={"B": 0.9, "C": 0.7, "A": 0.5},
            found_uids=["A", "B", "C"],
            sort_by={"term_uid": True},
        )

        assert [found.term_uid for found in result.items] == ["A", "B", "C"]
        assert find_all.call_args.kwargs["sort_by"] == {"term_uid": True}

    def test_the_terms_found_are_all_fetched_with_the_filters(self, listing):
        filters = {"library_name": {"v": ["Sponsor"], "op": "eq"}}

        _, _, find_all = listing.search(
            search="mild",
            search_mode=SearchMode.FULLTEXT,
            scores={"B": 0.9, "A": 0.5},
            found_uids=["B"],
            filter_by=filters,
            filter_operator=FilterOperator.OR,
            page_number=3,
            page_size=2,
        )

        kwargs = find_all.call_args.kwargs
        assert kwargs["term_uids"] == ["B", "A"]
        assert kwargs["filter_by"] == filters
        assert kwargs["filter_operator"] == FilterOperator.OR
        # Paginated afterwards, once ordered by score
        assert (kwargs["page_number"], kwargs["page_size"]) == (1, 0)
        assert kwargs["search_term"] is None

    def test_pagination(self, listing):
        scores = {uid: 1 - index / 10 for index, uid in enumerate("ABCDE")}

        result, _, _ = listing.search(
            search="mild",
            search_mode=SearchMode.FULLTEXT,
            scores=scores,
            found_uids=list("ABCDE"),
            page_number=2,
            page_size=2,
            total_count=True,
        )

        assert [found.term_uid for found in result.items] == ["C", "D"]
        assert result.total == 5

    def test_no_match(self, listing):
        result, _, find_all = listing.search(
            search="mild", search_mode=SearchMode.FULLTEXT, scores={}, total_count=True
        )

        assert (result.items, result.total) == ([], 0)
        find_all.assert_not_called()

    def test_fulltext_matches_are_limited_by_the_preference(self, listing):
        _, search_repository, _ = listing.search(
            search="mild", search_mode=SearchMode.FULLTEXT, scores={"A": 1}
        )

        kwargs = search_repository.search_fulltext_scores.call_args.kwargs
        assert kwargs["max_results"] == 17
        assert kwargs["search_string"] == "mild"
        assert kwargs["fields"] == listing.default_fields
        search_repository.search_semantic_scores.assert_not_called()

    def test_fulltext_fields_are_the_requested_ones(self, listing):
        _, search_repository, _ = listing.search(
            search="mild",
            search_mode=SearchMode.FULLTEXT,
            search_fields=listing.opt_in_field,
            scores={"A": 1},
        )
        assert search_repository.search_fulltext_scores.call_args.kwargs["fields"] == [
            listing.opt_in_field
        ]

    def test_semantic_nearest_terms_are_limited_by_the_preference(self, listing):
        _, search_repository, _ = listing.search(
            search="mild", search_mode=SearchMode.SEMANTIC, scores={"A": 1}
        )

        kwargs = search_repository.search_semantic_scores.call_args.kwargs
        assert kwargs["max_results"] == 42
        assert kwargs["embedding"] == [0.1]
        search_repository.search_fulltext_scores.assert_not_called()

    def test_semantic_only_searches_the_name(self, listing):
        with pytest.raises(ValidationException, match=listing.opt_in_field):
            listing.search(
                search="mild",
                search_mode=SearchMode.SEMANTIC,
                search_fields=listing.opt_in_field,
            )

    def test_disabled_semantic_search(self, listing):
        with pytest.raises(ValidationException, match="disabled"):
            listing.search(
                search="mild",
                search_mode=SearchMode.SEMANTIC,
                embedding_enabled=False,
            )


class TestSearchLimitedToACodelist:
    def test_the_terms_listing_searches_the_given_codelist(self):
        _, search_repository, _ = search_terms(
            search="mild",
            search_mode=SearchMode.FULLTEXT,
            scores={"A": 1},
            codelist_uid="CTCodelist_000001",
        )

        kwargs = search_repository.search_fulltext_scores.call_args.kwargs
        assert kwargs["codelist_uid"] == "CTCodelist_000001"
        assert kwargs["codelist_name"] is None
        assert kwargs["listing"] == TermListing.TERMS

    def test_the_terms_listing_searches_all_the_terms_without_codelist(self):
        _, search_repository, _ = search_terms(
            search="mild", search_mode=SearchMode.SEMANTIC, scores={"A": 1}
        )

        kwargs = search_repository.search_semantic_scores.call_args.kwargs
        assert (kwargs["codelist_uid"], kwargs["codelist_name"]) == (None, None)

    @pytest.mark.parametrize(
        "scope",
        [
            {"codelist_uid": "CTCodelist_000001"},
            {"codelist_submission_value": "SEVGRADE"},
            {"codelist_name": "Severity Grade"},
        ],
    )
    @pytest.mark.parametrize("search_mode", [SearchMode.FULLTEXT, SearchMode.SEMANTIC])
    def test_the_listing_of_a_codelist_always_searches_it(self, scope, search_mode):
        _, search_repository, _ = search_codelist_terms(
            search="mild",
            search_mode=search_mode,
            scores={"A": 1},
            **({"codelist_uid": None} | scope),
        )

        search = (
            search_repository.search_fulltext_scores
            if search_mode == SearchMode.FULLTEXT
            else search_repository.search_semantic_scores
        )
        kwargs = search.call_args.kwargs
        for key, value in scope.items():
            assert kwargs[key] == value

    def test_the_listing_of_a_codelist_searches_the_fields_of_its_own_listing(self):
        _, search_repository, _ = search_codelist_terms(
            search="mild", search_mode=SearchMode.FULLTEXT, scores={"A": 1}
        )
        assert (
            search_repository.search_fulltext_scores.call_args.kwargs["listing"]
            == TermListing.CODELIST_TERMS
        )
