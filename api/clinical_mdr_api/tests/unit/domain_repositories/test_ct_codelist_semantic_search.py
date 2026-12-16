"""
Unit tests for the semantic search and embedding persistence of codelist names
"""

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from clinical_mdr_api.domain_repositories._fulltext_search_utils import (
    SEARCH_INDEX_LIMIT,
)
from clinical_mdr_api.domain_repositories.controlled_terminologies.ct_codelist_aggregated_repository import (
    CTCodelistAggregatedRepository,
)
from clinical_mdr_api.domain_repositories.controlled_terminologies.ct_codelist_name_repository import (
    CTCodelistNameRepository,
)
from clinical_mdr_api.domain_repositories.controlled_terminologies.ct_get_all_query_utils import (
    create_codelist_filter_statement,
)
from clinical_mdr_api.models.table_schema import SearchMode
from clinical_mdr_api.repositories._utils import FilterOperator
from clinical_mdr_api.services.controlled_terminologies.ct_codelist import (
    CTCodelistService,
)
from common.exceptions import NotFoundException, ValidationException

AGGREGATED_REPO_MODULE = "clinical_mdr_api.domain_repositories.controlled_terminologies.ct_codelist_aggregated_repository"
NAME_REPO_MODULE = "clinical_mdr_api.domain_repositories.controlled_terminologies.ct_codelist_name_repository"
SERVICE_MODULE = "clinical_mdr_api.services.controlled_terminologies.ct_codelist"


class TestSearchSemanticScores:
    @staticmethod
    def _run(rows=None, **kwargs):
        with patch(f"{AGGREGATED_REPO_MODULE}.db") as mock_db:
            mock_db.cypher_query.return_value = (rows or [], None)
            result = CTCodelistAggregatedRepository.__new__(
                CTCodelistAggregatedRepository
            ).search_semantic_scores(embedding=[0.1, 0.2], **kwargs)
        query, params = mock_db.cypher_query.call_args.args
        return result, query, params

    def test_max_results_limits_the_latest_versions_not_the_index_neighbours(self):
        _, query, params = self._run(max_results=37)
        assert f"LIMIT {SEARCH_INDEX_LIMIT}" in query
        assert query.rstrip().endswith("LIMIT $max_results")
        # Sorting before the LIMIT would read all the neighbours of the index
        assert "ORDER BY" not in query
        assert "VECTOR INDEX codelist_name_embedding_index" in query
        assert params == {"embedding": [0.1, 0.2], "max_results": 37}

    def test_max_results_is_coerced_to_int(self):
        with pytest.raises(ValueError):
            self._run(max_results="50; MATCH (n) DETACH DELETE n")

    def test_empty_result(self):
        result, _, _ = self._run(max_results=5)
        assert result == {}

    def test_returns_scores_by_uid_in_decreasing_order(self):
        result, _, _ = self._run(
            rows=[["CTCodelist_000002", 0.9], ["CTCodelist_000001", 0.4]],
            max_results=5,
        )
        assert list(result.items()) == [
            ("CTCodelist_000002", 0.9),
            ("CTCodelist_000001", 0.4),
        ]

    def test_keeps_the_best_score_of_a_duplicated_uid(self):
        result, _, _ = self._run(
            rows=[["CTCodelist_000001", 0.9], ["CTCodelist_000001", 0.4]],
            max_results=5,
        )
        assert result == {"CTCodelist_000001": 0.9}


class TestCodelistUidsRestriction:
    def test_filter_statement_without_uids_is_unchanged(self):
        assert create_codelist_filter_statement() == ("", {})

    def test_filter_statement_restricts_to_uids(self):
        statement, params = create_codelist_filter_statement(
            codelist_uids=["CTCodelist_000001"]
        )
        assert statement == "WHERE codelist_root.uid IN $codelist_uids"
        assert params == {"codelist_uids": ["CTCodelist_000001"]}

    def test_filter_statement_combines_uids_with_other_filters(self):
        statement, _ = create_codelist_filter_statement(
            catalogue_name="SDTM CT", codelist_uids=["CTCodelist_000001"]
        )
        assert statement.startswith("WHERE codelist_root.uid IN $codelist_uids AND ")
        assert "$catalogue_name" in statement

    def test_no_minimal_count_query_when_restricted_to_uids(self):
        query, params = CTCodelistAggregatedRepository.__new__(
            CTCodelistAggregatedRepository
        ).minimal_count_query(
            catalogue_name=None,
            library=None,
            package=None,
            is_sponsor=False,
            filter_by=None,
            term_filter=None,
            codelist_uids=["CTCodelist_000001"],
        )
        assert (query, params) == (None, {})


class TestMatchClauseOfRestrictedCodelists:
    @staticmethod
    def _match_clause(**kwargs):
        with patch(f"{AGGREGATED_REPO_MODULE}.CypherQueryBuilder") as mock_builder:
            mock_builder.return_value.parameters = {}
            mock_builder.return_value.execute.return_value = ([], [])
            CTCodelistAggregatedRepository.__new__(
                CTCodelistAggregatedRepository
            ).find_all_aggregated_result(
                codelist_uids=["CTCodelist_000001"], total_count=True, **kwargs
            )
        return " ".join(mock_builder.call_args.kwargs["match_clause"].split())

    def test_restriction_is_part_of_the_match(self):
        match_clause = self._match_clause()
        assert match_clause.endswith("WHERE codelist_root.uid IN $codelist_uids")
        assert "WITH *" not in match_clause

    def test_restriction_after_a_call_subquery_needs_a_with(self):
        # Sponsor codelists without library are matched by a CALL subquery,
        # which cannot be directly followed by a WHERE
        match_clause = self._match_clause(is_sponsor=True, package="Sponsor package")
        assert match_clause.endswith(
            "} WITH * WHERE codelist_root.uid IN $codelist_uids"
        )

    def test_restriction_after_a_with_does_not_need_another_one(self):
        match_clause = self._match_clause(
            is_sponsor=True, package="Sponsor package", library="Sponsor"
        )
        assert match_clause.endswith("WHERE codelist_root.uid IN $codelist_uids")
        assert "WITH *" not in match_clause


class TestGetAllCodelistsRankedSearch:
    @staticmethod
    def _search(
        scores,
        aggregated_uids,
        embedding_enabled=True,
        catalogue_exists=True,
        search_mode=SearchMode.SEMANTIC,
        **kwargs,
    ):
        service = CTCodelistService.__new__(CTCodelistService)
        service._repos = MagicMock()
        service._repos.ct_catalogue_repository.catalogue_exists.return_value = (
            catalogue_exists
        )
        repo = service._repos.ct_codelist_aggregated_repository
        repo.search_semantic_scores.return_value = scores
        repo.search_fulltext_scores.return_value = scores
        repo.find_all_aggregated_result.return_value = (
            [
                (
                    SimpleNamespace(uid=uid),
                    MagicMock(),
                    SimpleNamespace(
                        paired_codes_codelist_uid=None, paired_names_codelist_uid=None
                    ),
                )
                for uid in aggregated_uids
            ],
            len(aggregated_uids),
        )
        with (
            patch(f"{SERVICE_MODULE}.settings") as mock_settings,
            patch(f"{SERVICE_MODULE}.embed_text", return_value=[0.1]),
            patch(f"{SERVICE_MODULE}.PreferencesRepository") as mock_preferences,
            patch(
                f"{SERVICE_MODULE}.CTCodelistListItem.from_ct_codelist_ar",
                side_effect=lambda name_ar, *_, **__: SimpleNamespace(
                    codelist_uid=name_ar.uid, score=None
                ),
            ),
        ):
            mock_settings.embedding_enabled = embedding_enabled
            mock_preferences.return_value.get_global_preferences.return_value = {
                "semantic_search_max_results": 42,
                "fulltext_search_max_results": 17,
            }
            result = service.get_all_codelists(
                search="severity", search_mode=search_mode, **kwargs
            )
        return result, repo

    def test_results_are_ordered_by_decreasing_score_by_default(self):
        result, _ = self._search(
            scores={"A": 0.5, "B": 0.9, "C": 0.7},
            aggregated_uids=["A", "B", "C"],
        )
        assert [item.codelist_uid for item in result.items] == ["B", "C", "A"]
        assert [item.score for item in result.items] == [0.9, 0.7, 0.5]

    def test_explicit_sorting_overrides_the_score_order(self):
        result, repo = self._search(
            scores={"B": 0.9, "C": 0.7, "A": 0.5},
            aggregated_uids=["A", "B", "C"],
            sort_by={"codelist_uid": True},
        )
        assert [item.codelist_uid for item in result.items] == ["A", "B", "C"]
        assert repo.find_all_aggregated_result.call_args.kwargs["sort_by"] == {
            "codelist_uid": True
        }

    def test_nearest_neighbours_are_limited_by_the_preference(self):
        _, repo = self._search(scores={"A": 0.5}, aggregated_uids=["A"])
        assert repo.search_semantic_scores.call_args.kwargs["max_results"] == 42
        repo.search_fulltext_scores.assert_not_called()

    def test_fulltext_matches_are_limited_by_the_preference(self):
        _, repo = self._search(
            scores={"A": 5.0},
            aggregated_uids=["A"],
            search_mode=SearchMode.FULLTEXT,
        )
        kwargs = repo.search_fulltext_scores.call_args.kwargs
        assert kwargs["max_results"] == 17
        assert kwargs["fields"] == ["name.name", "attributes.nci_preferred_name"]
        assert kwargs["search_string"] == "severity"
        repo.search_semantic_scores.assert_not_called()

    def test_fulltext_fields_are_the_requested_ones(self):
        _, repo = self._search(
            scores={"A": 5.0},
            aggregated_uids=["A"],
            search_mode=SearchMode.FULLTEXT,
            search_fields="attributes.submission_value,name.name",
        )
        assert repo.search_fulltext_scores.call_args.kwargs["fields"] == [
            "attributes.submission_value",
            "name.name",
        ]

    def test_filters_are_applied_to_the_best_matches_only(self):
        filters = {"name.name": {"v": ["x"], "op": "eq"}}
        _, repo = self._search(
            scores={"B": 0.9, "A": 0.5},
            aggregated_uids=["B"],
            filter_by=filters,
            filter_operator=FilterOperator.OR,
        )
        kwargs = repo.find_all_aggregated_result.call_args.kwargs
        assert kwargs["codelist_uids"] == ["B", "A"]
        assert kwargs["filter_by"] == filters
        assert kwargs["filter_operator"] == FilterOperator.OR
        assert kwargs["page_size"] == 0
        assert kwargs["search_term"] is None

    def test_catalogue_filter_is_applied(self):
        _, repo = self._search(
            scores={"A": 0.5}, aggregated_uids=["A"], catalogue_name="SDTM CT"
        )
        kwargs = repo.find_all_aggregated_result.call_args.kwargs
        assert kwargs["catalogue_name"] == "SDTM CT"

    def test_unknown_catalogue(self):
        with pytest.raises(NotFoundException):
            self._search(
                scores={"A": 0.5},
                aggregated_uids=["A"],
                catalogue_name="Unknown CT",
                catalogue_exists=False,
            )

    def test_scope_filters_are_applied(self):
        term_filter = {"term_uids": ["CTTerm_000001"], "operator": "or"}
        _, repo = self._search(
            scores={"A": 0.5},
            aggregated_uids=["A"],
            library="Sponsor",
            package="SDTM CT 2020-03-27",
            is_sponsor=True,
            term_filter=term_filter,
        )
        kwargs = repo.find_all_aggregated_result.call_args.kwargs
        assert kwargs["library"] == "Sponsor"
        assert kwargs["package"] == "SDTM CT 2020-03-27"
        assert kwargs["is_sponsor"] is True
        assert kwargs["term_filter"] == term_filter

    def test_pagination(self):
        scores = {uid: 1 - index / 10 for index, uid in enumerate("ABCDE")}
        result, _ = self._search(
            scores=scores,
            aggregated_uids=list("ABCDE"),
            page_number=2,
            page_size=2,
            total_count=True,
        )
        assert [item.codelist_uid for item in result.items] == ["C", "D"]
        assert result.total == 5

    def test_total_is_only_returned_when_requested(self):
        result, _ = self._search(scores={"A": 0.5}, aggregated_uids=["A"])
        assert result.total == 0

    def test_no_match(self):
        result, repo = self._search(scores={}, aggregated_uids=[], total_count=True)
        assert (result.items, result.total) == ([], 0)
        repo.find_all_aggregated_result.assert_not_called()

    def test_disabled_semantic_search(self):
        with pytest.raises(ValidationException, match="disabled"):
            self._search(scores={}, aggregated_uids=[], embedding_enabled=False)

    def test_field_that_semantic_search_cannot_use(self):
        with pytest.raises(ValidationException, match=r"attributes\.name"):
            self._search(
                scores={},
                aggregated_uids=[],
                search_fields="attributes.name",
            )


class TestGetAllCodelistsUnrankedSearch:
    @staticmethod
    def _search(**kwargs):
        service = CTCodelistService.__new__(CTCodelistService)
        service._repos = MagicMock()
        repo = service._repos.ct_codelist_aggregated_repository
        repo.find_all_aggregated_result.return_value = ([], 0)
        service.get_all_codelists(**kwargs)
        return repo.find_all_aggregated_result.call_args.kwargs

    def test_without_search_nothing_is_searched(self):
        kwargs = self._search(page_number=2, page_size=5)
        assert kwargs["search_term"] is None
        assert kwargs["search_fields"] is None
        assert kwargs["page_number"] == 2
        assert kwargs["page_size"] == 5

    def test_contains_searches_the_default_fields_and_is_paginated_by_the_query(self):
        kwargs = self._search(search="sev", page_number=2, page_size=5)
        assert kwargs["search_term"] == "sev"
        assert kwargs["search_fields"] == ["name.name", "attributes.nci_preferred_name"]
        assert kwargs["search_whole_words"] is False
        assert kwargs["codelist_uids"] is None
        assert kwargs["page_number"] == 2
        assert kwargs["page_size"] == 5

    def test_opt_in_fields_can_be_searched(self):
        kwargs = self._search(
            search="sev", search_fields="name.name,attributes.nci_preferred_name"
        )
        assert kwargs["search_fields"] == ["name.name", "attributes.nci_preferred_name"]

    def test_word_mode_searches_whole_words(self):
        kwargs = self._search(search="sev", search_mode=SearchMode.WORD)
        assert kwargs["search_whole_words"] is True

    def test_a_field_that_cannot_be_searched_is_refused(self):
        with pytest.raises(ValidationException, match=r"name\.status"):
            self._search(search="sev", search_fields="name.status")

    def test_an_unknown_field_is_refused(self):
        with pytest.raises(ValidationException, match="nonexistent"):
            self._search(search="sev", search_fields="name.name,nonexistent")

    def test_search_fields_without_search_are_ignored(self):
        kwargs = self._search(search_fields="name.status")
        assert kwargs["search_fields"] is None


class TestSaveEmbedding:
    @staticmethod
    def _repo():
        return CTCodelistNameRepository.__new__(CTCodelistNameRepository)

    def test_embedding_is_stored_on_the_node(self):
        value = MagicMock(element_id="4:abc:1")
        value.name = "Severity"
        with (
            patch(f"{NAME_REPO_MODULE}.db") as mock_db,
            patch(f"{NAME_REPO_MODULE}.embed_text", return_value=[0.5, 0.6]) as embed,
        ):
            self._repo()._save_embedding(value)
        embed.assert_called_once_with("Severity")
        params = mock_db.cypher_query.call_args.args[1]
        assert params == {"element_id": "4:abc:1", "embedding": [0.5, 0.6]}

    def test_disabled_embedding_does_nothing(self):
        value = MagicMock()
        value.name = "Severity"
        with (
            patch(f"{NAME_REPO_MODULE}.db") as mock_db,
            patch(f"{NAME_REPO_MODULE}.embed_text") as embed,
            patch(f"{NAME_REPO_MODULE}.settings") as mock_settings,
        ):
            mock_settings.embedding_enabled = False
            self._repo()._save_embedding(value)
        embed.assert_not_called()
        mock_db.cypher_query.assert_not_called()

    def test_embedding_failure_does_not_break_the_save(self):
        value = MagicMock(element_id="4:abc:1")
        value.name = "Severity"
        with (
            patch(f"{NAME_REPO_MODULE}.db"),
            patch(f"{NAME_REPO_MODULE}.embed_text", side_effect=RuntimeError("boom")),
        ):
            self._repo()._save_embedding(value)
