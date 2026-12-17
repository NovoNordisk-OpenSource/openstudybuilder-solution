"""
Unit tests for the restriction of the codelists of the terms listing (GET /ct/terms):
`only_response_codelists` (codelists valid for items, linked by HAS_VALID_CODELIST_FOR_ITEMS)
and `only_ordinal_codelists` (ordinal codelists). The `codelists` of each term are restricted
to the matching ones, and the terms left without codelist are not listed.
"""

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from clinical_mdr_api.domain_repositories.controlled_terminologies.ct_term_aggregated_repository import (
    ORDINAL_CODELIST_PREDICATE,
    RESPONSE_CODELIST_PREDICATE,
    CTTermAggregatedRepository,
    create_codelist_restriction_predicate,
)
from clinical_mdr_api.models.table_schema import SearchMode
from clinical_mdr_api.services.controlled_terminologies.ct_term import CTTermService

REPO_MODULE = "clinical_mdr_api.domain_repositories.controlled_terminologies.ct_term_aggregated_repository"
SERVICE_MODULE = "clinical_mdr_api.services.controlled_terminologies.ct_term"

BOTH = f"{RESPONSE_CODELIST_PREDICATE} AND {ORDINAL_CODELIST_PREDICATE}"
TS_TERM_FROM_CODELISTS = (
    "ANY(cl IN codelists WHERE cl.codelist_uid IN $ts_codelist_uids)"
)
TERMS_RESTRICTION = "WHERE size(codelists) > 0"


def normalize(query: str) -> str:
    return " ".join(query.split())


class TestRestrictionPredicate:
    def test_no_restriction_by_default(self):
        assert create_codelist_restriction_predicate() == ""

    def test_response_codelists(self):
        assert (
            create_codelist_restriction_predicate(only_response_codelists=True)
            == "EXISTS { MATCH (codelist_root)<-[:HAS_VALID_CODELIST_FOR_ITEMS]-() }"
        )

    def test_ordinal_codelists(self):
        assert (
            create_codelist_restriction_predicate(only_ordinal_codelists=True)
            == "codelist_name_value.is_ordinal = true"
        )

    def test_both_restrictions_must_match(self):
        assert (
            create_codelist_restriction_predicate(
                only_response_codelists=True, only_ordinal_codelists=True
            )
            == BOTH
        )


@pytest.mark.parametrize("alias_clause", ["generic", "sponsor"])
class TestAliasClause:
    @staticmethod
    def _clause(alias_clause, **kwargs):
        repository = CTTermAggregatedRepository()
        method = (
            repository.generic_alias_clause
            if alias_clause == "generic"
            else repository.sponsor_alias_clause
        )
        return normalize(method(**kwargs))

    def test_not_restricted_by_default(self, alias_clause):
        clause = self._clause(alias_clause)
        assert TERMS_RESTRICTION not in clause
        assert "HAS_VALID_CODELIST_FOR_ITEMS" not in clause
        assert "is_ordinal" not in clause
        assert f"{TS_TERM_FROM_CODELISTS} AS _is_ts_term" in clause
        assert "IS_TS_TERM_EXPRESSION" not in clause

    def test_the_collected_codelists_are_restricted(self, alias_clause):
        clause = self._clause(alias_clause, codelist_restriction=BOTH)
        assert (
            "(codelist_attributes_value:CTCodelistAttributesValue) "
            f"WHERE {BOTH} RETURN {{ codelist_uid: codelist_root.uid,"
        ) in clause
        assert clause.count(BOTH) == 1

    def test_the_terms_without_codelist_are_dropped(self, alias_clause):
        clause = self._clause(alias_clause, codelist_restriction=BOTH)
        assert (
            f"head([(lib)-[:CONTAINS_TERM]->(term_root) | lib]) AS library {TERMS_RESTRICTION}"
            in clause
        )

    def test_trial_summary_terms_are_found_in_all_their_codelists(self, alias_clause):
        # The restricted codelists may not include the TS codelists
        clause = self._clause(alias_clause, codelist_restriction=BOTH)
        assert TS_TERM_FROM_CODELISTS not in clause
        assert (
            "WHERE ts_codelist.uid IN $ts_codelist_uids AND ts_rel.end_date IS NULL } "
            "AS _is_ts_term"
        ) in clause

    def test_a_package_includes_the_removed_codelists(self, alias_clause):
        clause = self._clause(
            alias_clause, package="SDTM CT 2020-03-27", codelist_restriction=BOTH
        )
        assert "rel_term.end_date IS NULL" not in clause
        assert "ts_rel.end_date IS NULL" not in clause
        assert "(term_root) MATCH (codelist_name_value" in clause


class TestFindAllAggregatedResult:
    @staticmethod
    def _find(result_count=0, **kwargs):
        repository = CTTermAggregatedRepository()
        with (
            patch(f"{REPO_MODULE}.CypherQueryBuilder") as mock_builder,
            patch(f"{REPO_MODULE}.db") as mock_db,
            patch.object(
                repository,
                "_create_term_aggregate_instances_from_cypher_result",
                return_value=(MagicMock(), MagicMock(), MagicMock()),
            ),
        ):
            mock_builder.return_value.parameters = {}
            mock_builder.return_value.execute.return_value = (
                [[]] * result_count,
                [],
            )
            mock_db.cypher_query.return_value = ([[1234]], ["total_count"])
            _, total = repository.find_all_aggregated_result(**kwargs)
        return mock_builder.call_args.kwargs, mock_db, total

    def test_not_restricted_by_default(self):
        builder_kwargs, _, _ = self._find()
        alias_clause = normalize(builder_kwargs["alias_clause"])
        assert TERMS_RESTRICTION not in alias_clause
        assert builder_kwargs["one_element_extra"] is False

    def test_all_the_terms_are_counted_without_restriction(self):
        _, mock_db, total = self._find(result_count=10, total_count=True, page_size=10)
        mock_db.cypher_query.assert_called_once()
        assert total == 1234

    @pytest.mark.parametrize(
        "flags, predicate",
        [
            ({"only_response_codelists": True}, RESPONSE_CODELIST_PREDICATE),
            ({"only_ordinal_codelists": True}, ORDINAL_CODELIST_PREDICATE),
            (
                {"only_response_codelists": True, "only_ordinal_codelists": True},
                BOTH,
            ),
        ],
    )
    def test_restriction(self, flags, predicate):
        builder_kwargs, _, _ = self._find(**flags)
        alias_clause = normalize(builder_kwargs["alias_clause"])
        assert f"WHERE {predicate} RETURN" in alias_clause
        assert TERMS_RESTRICTION in alias_clause

    def test_restricted_terms_are_not_counted_by_the_count_of_all_the_terms(self):
        # An extra element is fetched to know if there are more restricted terms
        builder_kwargs, mock_db, total = self._find(
            result_count=11,
            total_count=True,
            page_size=10,
            only_response_codelists=True,
        )
        assert builder_kwargs["one_element_extra"] is True
        mock_db.cypher_query.assert_not_called()
        assert total == -1

    def test_restricted_terms_are_all_counted_when_fetched_at_once(self):
        _, mock_db, total = self._find(
            result_count=3, total_count=True, page_size=0, only_ordinal_codelists=True
        )
        mock_db.cypher_query.assert_not_called()
        assert total == 3

    def test_restriction_with_the_search_and_the_filters(self):
        filters = {"name.sponsor_preferred_name": {"v": ["Mild"]}}
        builder_kwargs, _, _ = self._find(
            search_term="mild",
            search_fields=["name.sponsor_preferred_name"],
            filter_by=filters,
            only_response_codelists=True,
            only_ordinal_codelists=True,
        )
        assert builder_kwargs["search_term"] == "mild"
        assert builder_kwargs["filter_by"].elements.keys() == filters.keys()
        assert TERMS_RESTRICTION in normalize(builder_kwargs["alias_clause"])

    def test_sponsor_package_restriction(self):
        builder_kwargs, _, _ = self._find(
            is_sponsor=True, package="Sponsor package", only_ordinal_codelists=True
        )
        alias_clause = normalize(builder_kwargs["alias_clause"])
        assert f"WHERE {ORDINAL_CODELIST_PREDICATE} RETURN" in alias_clause
        assert TERMS_RESTRICTION in alias_clause


class TestGetAllTerms:
    @staticmethod
    def _get_all_terms(scores=None, found_uids=(), **kwargs):
        service = CTTermService.__new__(CTTermService)
        service._repos = MagicMock()
        search_repository = service._repos.ct_term_search_repository
        search_repository.search_fulltext_scores.return_value = scores or {}
        search_repository.search_semantic_scores.return_value = scores or {}
        listing = (
            service._repos.ct_term_aggregated_repository.find_all_aggregated_result
        )
        listing.return_value = (
            [
                (SimpleNamespace(uid=uid), MagicMock(), MagicMock())
                for uid in found_uids
            ],
            len(found_uids),
        )
        with (
            patch(f"{SERVICE_MODULE}.settings") as mock_settings,
            patch(f"{SERVICE_MODULE}.embed_text", return_value=[0.1]),
            patch(f"{SERVICE_MODULE}.PreferencesRepository") as mock_preferences,
            patch(
                f"{SERVICE_MODULE}.CTTermListItem.from_ct_term_ars",
                side_effect=lambda ct_term_name_ar, **_: SimpleNamespace(
                    term_uid=ct_term_name_ar.uid, score=None
                ),
            ),
        ):
            mock_settings.embedding_enabled = True
            mock_preferences.return_value.get_global_preferences.return_value = {
                "semantic_search_max_results": 42,
                "fulltext_search_max_results": 17,
            }
            result = service.get_all_terms(
                codelist_uid=None,
                codelist_name=None,
                library=None,
                package=None,
                **kwargs,
            )
        return result, listing.call_args.kwargs

    def test_not_restricted_by_default(self):
        _, kwargs = self._get_all_terms()
        assert kwargs["only_response_codelists"] is False
        assert kwargs["only_ordinal_codelists"] is False

    def test_restriction_with_the_unranked_search(self):
        _, kwargs = self._get_all_terms(
            search="mild",
            only_response_codelists=True,
            only_ordinal_codelists=True,
            page_size=10,
        )
        assert kwargs["only_response_codelists"] is True
        assert kwargs["only_ordinal_codelists"] is True
        assert kwargs["search_term"] == "mild"
        assert kwargs["term_uids"] is None
        assert kwargs["page_size"] == 10

    @pytest.mark.parametrize("search_mode", [SearchMode.FULLTEXT, SearchMode.SEMANTIC])
    def test_restriction_with_the_ranked_search(self, search_mode):
        # The best matches are restricted by the aggregated query, then paginated by score
        result, kwargs = self._get_all_terms(
            scores={"A": 3.0, "B": 2.0, "C": 1.0},
            found_uids=("C", "A"),
            search="mild",
            search_mode=search_mode,
            only_ordinal_codelists=True,
            total_count=True,
            page_size=1,
        )
        assert kwargs["only_ordinal_codelists"] is True
        assert kwargs["only_response_codelists"] is False
        assert kwargs["term_uids"] == ["A", "B", "C"]
        assert kwargs["page_size"] == 0
        assert [item.term_uid for item in result.items] == ["A"]
        assert result.total == 2
