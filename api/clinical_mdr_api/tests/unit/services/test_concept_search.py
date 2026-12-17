"""
Unit tests for the search of the listings of the Activities library, in the shared service flow
(ConceptGenericService.get_all_concepts): which fields are searched, how, and what is done of the scores.
"""

from types import SimpleNamespace
from unittest.mock import MagicMock, PropertyMock, patch

import pytest

from clinical_mdr_api.models.table_schema import SearchMode
from clinical_mdr_api.repositories._utils import FilterOperator
from clinical_mdr_api.services.concepts.activities.activity_group_service import (
    ActivityGroupService,
)
from clinical_mdr_api.services.concepts.activities.activity_instance_service import (
    ActivityInstanceService,
)
from clinical_mdr_api.services.concepts.activities.activity_service import (
    ActivityService,
)
from common.exceptions import ValidationException

PREFERENCES = {"fulltext_search_max_results": 17}


def run(service_class, scores=None, found_uids=(), **kwargs):
    service = service_class.__new__(service_class)
    service._repos = MagicMock()
    search_repository = service._repos.activity_search_repository
    search_repository.search_activity_scores.return_value = scores or {}
    search_repository.search_activity_instance_scores.return_value = scores or {}
    repository = MagicMock()
    repository.find_all.return_value = (list(found_uids), len(found_uids))
    with (
        patch.object(
            service_class,
            "repository",
            new_callable=PropertyMock,
            return_value=repository,
        ),
        patch.object(service_class, "enforce_library"),
        patch.object(
            service_class,
            "_transform_aggregate_root_to_list_item",
            side_effect=lambda uid: SimpleNamespace(uid=uid, score=None),
        ),
        patch(
            "clinical_mdr_api.services.concepts.activities.activity_service.PreferencesRepository"
        ) as activity_preferences,
        patch(
            "clinical_mdr_api.services.concepts.activities.activity_instance_service.PreferencesRepository"
        ) as instance_preferences,
    ):
        activity_preferences.return_value.get_global_preferences.return_value = (
            PREFERENCES
        )
        instance_preferences.return_value.get_global_preferences.return_value = (
            PREFERENCES
        )
        result = service.get_all_concepts(**kwargs)
    return result, search_repository, repository.find_all


class TestClassicSearch:
    def test_without_search_nothing_is_searched(self):
        _, _, find_all = run(ActivityService, page_number=2, page_size=5)

        kwargs = find_all.call_args.kwargs
        assert kwargs["search_term"] is None
        assert kwargs["search_properties"] is None
        assert kwargs["uids"] is None
        assert (kwargs["page_number"], kwargs["page_size"]) == (2, 5)

    def test_contains_searches_the_name_by_default(self):
        _, search_repository, find_all = run(
            ActivityGroupService, search="cardio", page_number=2, page_size=5
        )

        kwargs = find_all.call_args.kwargs
        assert kwargs["search_term"] == "cardio"
        assert kwargs["search_properties"] == ["name"]
        assert kwargs["search_whole_words"] is False
        assert (kwargs["page_number"], kwargs["page_size"]) == (2, 5)
        search_repository.search_activity_scores.assert_not_called()

    def test_opt_in_fields_can_replace_or_complete_the_default_one(self):
        _, _, find_all = run(
            ActivityService, search="x", search_fields="definition,name"
        )
        assert find_all.call_args.kwargs["search_properties"] == ["definition", "name"]

    def test_word_searches_whole_words(self):
        _, _, find_all = run(
            ActivityGroupService, search="x", search_mode=SearchMode.WORD
        )
        assert find_all.call_args.kwargs["search_whole_words"] is True

    def test_scope_arguments_are_passed_to_the_repository(self):
        _, _, find_all = run(
            ActivityService,
            search="x",
            library="Sponsor",
            filter_by={"abbreviation": {"v": ["A"]}},
            filter_operator=FilterOperator.OR,
            activity_group_names=["Cardiovascular"],
        )

        kwargs = find_all.call_args.kwargs
        assert kwargs["library"] == "Sponsor"
        assert kwargs["filter_by"] == {"abbreviation": {"v": ["A"]}}
        assert kwargs["filter_operator"] == FilterOperator.OR
        assert kwargs["activity_group_names"] == ["Cardiovascular"]

    @pytest.mark.parametrize(
        "service_class",
        [ActivityService, ActivityInstanceService, ActivityGroupService],
    )
    def test_a_field_that_cannot_be_searched_is_refused(self, service_class):
        with pytest.raises(ValidationException, match="status"):
            run(service_class, search="x", search_fields="status")

    @pytest.mark.parametrize("mode", [SearchMode.FULLTEXT, SearchMode.SEMANTIC])
    def test_the_listings_without_ranked_mode_refuse_it(self, mode):
        with pytest.raises(ValidationException, match="not supported"):
            run(ActivityGroupService, search="x", search_mode=mode)

    def test_semantic_is_not_supported_by_any_listing(self):
        for service_class in (ActivityService, ActivityInstanceService):
            with pytest.raises(ValidationException, match="not supported"):
                run(service_class, search="x", search_mode=SearchMode.SEMANTIC)


class TestFulltextSearch:
    def test_results_are_ordered_by_decreasing_score(self):
        result, _, _ = run(
            ActivityService,
            search="blood",
            search_mode=SearchMode.FULLTEXT,
            scores={"A": 0.5, "B": 0.9, "C": 0.7},
            found_uids=["A", "B", "C"],
        )

        assert [item.uid for item in result.items] == ["B", "C", "A"]
        assert [item.score for item in result.items] == [0.9, 0.7, 0.5]

    def test_the_concepts_found_are_all_fetched_with_the_filters(self):
        _, _, find_all = run(
            ActivityService,
            search="blood",
            search_mode=SearchMode.FULLTEXT,
            scores={"B": 0.9, "A": 0.5},
            found_uids=["B"],
            filter_by={"abbreviation": {"v": ["A"]}},
            page_number=3,
            page_size=2,
            library="Sponsor",
        )

        kwargs = find_all.call_args.kwargs
        assert kwargs["uids"] == ["B", "A"]
        assert kwargs["filter_by"] == {"abbreviation": {"v": ["A"]}}
        assert kwargs["library"] == "Sponsor"
        # Paginated afterwards, once ordered by score
        assert (kwargs["page_number"], kwargs["page_size"]) == (1, 0)
        assert kwargs["search_term"] is None

    def test_pagination_and_total(self):
        scores = {uid: 1 - index / 10 for index, uid in enumerate("ABCDE")}

        result, _, _ = run(
            ActivityService,
            search="x",
            search_mode=SearchMode.FULLTEXT,
            scores=scores,
            found_uids=list("ABCDE"),
            page_number=2,
            page_size=2,
            total_count=True,
        )

        assert [item.uid for item in result.items] == ["C", "D"]
        assert result.total == 5

    def test_no_match(self):
        result, _, find_all = run(
            ActivityService, search="x", search_mode=SearchMode.FULLTEXT, scores={}
        )
        assert (result.items, result.total) == ([], 0)
        find_all.assert_not_called()

    def test_activities_and_instances_are_searched_in_their_own_index(self):
        _, activities, _ = run(
            ActivityService,
            search="x",
            search_mode=SearchMode.FULLTEXT,
            scores={"A": 1},
        )
        activities.search_activity_scores.assert_called_once_with("x", 17)
        activities.search_activity_instance_scores.assert_not_called()

        _, instances, _ = run(
            ActivityInstanceService,
            search="x",
            search_mode=SearchMode.FULLTEXT,
            scores={"A": 1},
        )
        instances.search_activity_instance_scores.assert_called_once_with("x", 17)
        instances.search_activity_scores.assert_not_called()

    def test_only_the_name_is_searched_in_fulltext(self):
        with pytest.raises(ValidationException, match="definition"):
            run(
                ActivityService,
                search="x",
                search_mode=SearchMode.FULLTEXT,
                search_fields="definition",
            )
