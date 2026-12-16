"""
Unit tests for the restriction of the codelists listing to the response codelists
(`only_response_codelists` of GET /ct/codelists): the codelists valid for items,
linked by HAS_VALID_CODELIST_FOR_ITEMS
"""

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from clinical_mdr_api.domain_repositories.controlled_terminologies.ct_codelist_aggregated_repository import (
    CTCodelistAggregatedRepository,
)
from clinical_mdr_api.domain_repositories.controlled_terminologies.ct_get_all_query_utils import (
    create_codelist_filter_statement,
)
from clinical_mdr_api.models.table_schema import SearchMode
from clinical_mdr_api.services.controlled_terminologies.ct_codelist import (
    CTCodelistService,
)

AGGREGATED_REPO_MODULE = "clinical_mdr_api.domain_repositories.controlled_terminologies.ct_codelist_aggregated_repository"
SERVICE_MODULE = "clinical_mdr_api.services.controlled_terminologies.ct_codelist"

RESPONSE_CODELISTS = (
    "EXISTS { MATCH (codelist_root)<-[:HAS_VALID_CODELIST_FOR_ITEMS]-() }"
)


def new_repository() -> CTCodelistAggregatedRepository:
    return CTCodelistAggregatedRepository.__new__(CTCodelistAggregatedRepository)


class TestFilterStatement:
    def test_not_restricted_by_default(self):
        assert create_codelist_filter_statement(only_response_codelists=False) == (
            "",
            {},
        )

    def test_restricted_to_the_response_codelists(self):
        statement, params = create_codelist_filter_statement(
            only_response_codelists=True
        )
        assert statement == f"WHERE {RESPONSE_CODELISTS}"
        assert params == {}

    def test_combined_with_the_other_restrictions(self):
        statement, params = create_codelist_filter_statement(
            catalogue_name="SDTM CT",
            library_name="Sponsor",
            package="SDTM CT 2020-03-27",
            codelist_uids=["CTCodelist_000001"],
            only_response_codelists=True,
        )
        assert statement.startswith("WHERE ")
        parts = [part.strip() for part in statement[len("WHERE ") :].split(" AND ")]
        assert parts[0] == "codelist_root.uid IN $codelist_uids"
        assert parts[1] == RESPONSE_CODELISTS
        assert "package.name=$package_name" in parts
        assert any("$catalogue_name" in part for part in parts)
        assert any("$library_name" in part for part in parts)
        assert params == {
            "codelist_uids": ["CTCodelist_000001"],
            "catalogue_name": "SDTM CT",
            "package_name": "SDTM CT 2020-03-27",
            "library_name": "Sponsor",
        }

    def test_sponsor_package_keeps_its_scope_in_the_match_clause(self):
        # The package and library of a sponsor listing are matched by the match clause,
        # so the restriction is the only part of the statement
        statement, _ = create_codelist_filter_statement(
            library_name="Sponsor",
            package="Sponsor package",
            is_sponsor=True,
            only_response_codelists=True,
        )
        assert statement == f"WHERE {RESPONSE_CODELISTS}"


class TestMinimalCountQuery:
    @staticmethod
    def _minimal_count_query(**kwargs):
        return new_repository().minimal_count_query(
            catalogue_name=None,
            library=kwargs.pop("library", None),
            package=None,
            is_sponsor=False,
            filter_by=None,
            term_filter=None,
            **kwargs,
        )

    def test_is_used_without_restriction(self):
        query, _ = self._minimal_count_query(library="Sponsor")
        assert query is not None

    def test_is_not_used_for_the_response_codelists(self):
        # The shortcut count ignores the restriction: the total would be the one of all the codelists
        assert self._minimal_count_query(
            library="Sponsor", only_response_codelists=True
        ) == (None, {})


class TestMatchClause:
    @staticmethod
    def _build(**kwargs):
        with (
            patch(f"{AGGREGATED_REPO_MODULE}.CypherQueryBuilder") as mock_builder,
            patch(f"{AGGREGATED_REPO_MODULE}.db") as mock_db,
        ):
            mock_builder.return_value.parameters = {}
            mock_builder.return_value.execute.return_value = ([], [])
            new_repository().find_all_aggregated_result(
                only_response_codelists=True, **kwargs
            )
        builder_kwargs = mock_builder.call_args.kwargs
        match_clause = " ".join(builder_kwargs["match_clause"].split())
        return match_clause, builder_kwargs, mock_db

    def test_restriction_is_part_of_the_match(self):
        match_clause, _, _ = self._build()
        assert match_clause.endswith(f"WHERE {RESPONSE_CODELISTS}")
        assert "WITH *" not in match_clause

    def test_restriction_with_a_package(self):
        match_clause, _, _ = self._build(package="SDTM CT 2020-03-27")
        assert match_clause.endswith(
            f"WHERE {RESPONSE_CODELISTS} AND package.name=$package_name"
        )

    def test_restriction_after_a_call_subquery_needs_a_with(self):
        # Sponsor codelists without library are matched by a CALL subquery,
        # which cannot be directly followed by a WHERE
        match_clause, _, _ = self._build(is_sponsor=True, package="Sponsor package")
        assert match_clause.endswith(f"}} WITH * WHERE {RESPONSE_CODELISTS}")

    def test_restriction_after_a_with_does_not_need_another_one(self):
        match_clause, _, _ = self._build(
            is_sponsor=True, package="Sponsor package", library="Sponsor"
        )
        assert match_clause.endswith(
            f"attr_v_rel, name_v_rel WHERE {RESPONSE_CODELISTS}"
        )
        assert "WITH *" not in match_clause

    def test_restriction_with_the_ranked_search_uids(self):
        match_clause, _, _ = self._build(codelist_uids=["CTCodelist_000001"])
        assert match_clause.endswith(
            f"WHERE codelist_root.uid IN $codelist_uids AND {RESPONSE_CODELISTS}"
        )

    def test_restriction_with_the_search_and_the_filters(self):
        filters = {"name.is_ordinal": {"v": [True]}}
        match_clause, builder_kwargs, _ = self._build(
            search_term="severity",
            search_fields=["name.name"],
            filter_by=filters,
        )
        assert match_clause.endswith(f"WHERE {RESPONSE_CODELISTS}")
        assert builder_kwargs["search_term"] == "severity"
        assert builder_kwargs["filter_by"].elements.keys() == filters.keys()

    def test_total_is_counted_by_the_restricted_query(self):
        # Without the shortcut count, an extra element is fetched to compute the total
        _, builder_kwargs, mock_db = self._build(
            library="Sponsor", total_count=True, page_size=10
        )
        assert builder_kwargs["one_element_extra"] is True
        mock_db.cypher_query.assert_not_called()


class TestGetAllCodelists:
    @staticmethod
    def _service():
        service = CTCodelistService.__new__(CTCodelistService)
        service._repos = MagicMock()
        repo = service._repos.ct_codelist_aggregated_repository
        repo.find_all_aggregated_result.return_value = ([], 0)
        return service, repo

    def test_not_restricted_by_default(self):
        service, repo = self._service()
        service.get_all_codelists()
        kwargs = repo.find_all_aggregated_result.call_args.kwargs
        assert kwargs["only_response_codelists"] is False

    def test_restriction_with_the_unranked_search(self):
        service, repo = self._service()
        service.get_all_codelists(
            search="severity",
            only_response_codelists=True,
            filter_by={"name.is_ordinal": {"v": [True]}},
        )
        kwargs = repo.find_all_aggregated_result.call_args.kwargs
        assert kwargs["only_response_codelists"] is True
        assert kwargs["search_term"] == "severity"
        assert kwargs["codelist_uids"] is None
        assert kwargs["filter_by"] == {"name.is_ordinal": {"v": [True]}}

    def test_restriction_with_the_ranked_search(self):
        service, repo = self._service()
        repo.search_fulltext_scores.return_value = {"A": 2.0, "B": 1.0}
        repo.find_all_aggregated_result.return_value = (
            [
                (
                    SimpleNamespace(uid="B"),
                    MagicMock(),
                    SimpleNamespace(
                        paired_codes_codelist_uid=None, paired_names_codelist_uid=None
                    ),
                )
            ],
            1,
        )
        with (
            patch(f"{SERVICE_MODULE}.PreferencesRepository") as mock_preferences,
            patch(
                f"{SERVICE_MODULE}.CTCodelistListItem.from_ct_codelist_ar",
                side_effect=lambda name_ar, *_, **__: SimpleNamespace(
                    codelist_uid=name_ar.uid, score=None
                ),
            ),
        ):
            mock_preferences.return_value.get_global_preferences.return_value = {
                "fulltext_search_max_results": 17,
            }
            result = service.get_all_codelists(
                search="severity",
                search_mode=SearchMode.FULLTEXT,
                only_response_codelists=True,
                total_count=True,
            )
        kwargs = repo.find_all_aggregated_result.call_args.kwargs
        # The best matches are restricted to the response codelists by the aggregated query
        assert kwargs["only_response_codelists"] is True
        assert kwargs["codelist_uids"] == ["A", "B"]
        assert [item.codelist_uid for item in result.items] == ["B"]
        assert result.total == 1
