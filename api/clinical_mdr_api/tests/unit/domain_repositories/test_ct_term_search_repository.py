"""
Unit tests for the ranked search of the terms: the queries and what is done of their result
"""

from unittest.mock import patch

import pytest

from clinical_mdr_api.domain_repositories._fulltext_search_utils import (
    SEARCH_INDEX_LIMIT,
)
from clinical_mdr_api.domain_repositories.controlled_terminologies.ct_term_search_repository import (
    CODELIST_TERMS_FULLTEXT_FIELDS,
    CODELIST_TERMS_SEMANTIC_FIELDS,
    TERM_NODE_TO_ROOT,
    TERMS_FULLTEXT_FIELDS,
    TERMS_SEMANTIC_FIELDS,
    CTTermSearchRepository,
    TermListing,
)
from clinical_mdr_api.models.controlled_terminologies.ct_codelist import (
    CTCodelistTermListItem,
)
from clinical_mdr_api.models.controlled_terminologies.ct_term import CTTermListItem
from clinical_mdr_api.models.table_schema import SearchMode, build_table_schema
from common.exceptions import ValidationException

MODULE = "clinical_mdr_api.domain_repositories.controlled_terminologies.ct_term_search_repository"


def run_fulltext(search_string="mild", fields=None, rows=None, **kwargs):
    with patch(f"{MODULE}.db") as mock_db:
        mock_db.cypher_query.return_value = (rows or [], None)
        result = CTTermSearchRepository().search_fulltext_scores(
            search_string,
            fields or ["name.sponsor_preferred_name"],
            kwargs.pop("max_results", 25),
            kwargs.pop("listing", TermListing.TERMS),
            **kwargs,
        )
    return result, [call.args for call in mock_db.cypher_query.call_args_list]


def run_semantic(rows=None, **kwargs):
    with patch(f"{MODULE}.db") as mock_db:
        mock_db.cypher_query.return_value = (rows or [], None)
        result = CTTermSearchRepository().search_semantic_scores(
            [0.1, 0.2], kwargs.pop("max_results", 25), **kwargs
        )
    return result, mock_db.cypher_query.call_args.args


class TestFulltext:
    def test_the_index_is_queried_once_per_field_and_restricted_to_its_label(self):
        _, calls = run_fulltext(
            fields=["name.sponsor_preferred_name", "attributes.nci_preferred_name"]
        )

        assert len(calls) == 2
        (name_query, name_params), (nci_query, nci_params) = calls
        assert name_query.lstrip().startswith("CYPHER 25")
        assert "MATCH (node:CTTermNameValue)" in name_query
        assert "FULLTEXT INDEX term_fulltext_index" in name_query
        assert f"LIMIT {SEARCH_INDEX_LIMIT}" in name_query
        assert name_params["lucene_query"].startswith("name:(")
        assert "MATCH (node:CTTermAttributesValue)" in nci_query
        # The property in the node is not named like the field of the listing
        assert nci_params["lucene_query"].startswith("preferred_term:(")

    @pytest.mark.parametrize(
        ("field", "listing", "label", "traversal"),
        [
            (
                "name.sponsor_preferred_name",
                TermListing.TERMS,
                "CTTermNameValue",
                "(:CTTermNameRoot)<-[:HAS_NAME_ROOT]-(term_root:CTTermRoot)",
            ),
            (
                "attributes.definition",
                TermListing.TERMS,
                "CTTermAttributesValue",
                "(:CTTermAttributesRoot)<-[:HAS_ATTRIBUTES_ROOT]-(term_root:CTTermRoot)",
            ),
            (
                "submission_value",
                TermListing.CODELIST_TERMS,
                "CTCodelistTerm",
                "-[:HAS_TERM_ROOT]->(term_root:CTTermRoot)",
            ),
        ],
    )
    def test_the_term_of_the_node_is_found_the_way_the_node_is_linked(
        self, field, listing, label, traversal
    ):
        _, ((query, _),) = run_fulltext(fields=[field], listing=listing)

        assert f"MATCH (node:{label})" in query
        assert traversal in query

    def test_only_the_latest_versions_are_found(self):
        _, calls = run_fulltext(
            fields=["name.sponsor_preferred_name", "attributes.definition"]
        )
        assert all("[:LATEST]" in query for query, _ in calls)

    def test_scores_by_term_by_decreasing_score(self):
        result, _ = run_fulltext(rows=[["CTTerm_1", 0.4], ["CTTerm_2", 0.9]])

        assert list(result.items()) == [("CTTerm_2", 0.9), ("CTTerm_1", 0.4)]

    def test_the_best_score_of_the_fields_is_kept(self):
        with patch(f"{MODULE}.db") as mock_db:
            mock_db.cypher_query.side_effect = [
                ([["CTTerm_1", 0.4]], None),
                ([["CTTerm_1", 1.5]], None),
            ]
            result = CTTermSearchRepository().search_fulltext_scores(
                "mild",
                ["name.sponsor_preferred_name", "attributes.definition"],
                25,
                TermListing.TERMS,
            )
        assert result == {"CTTerm_1": 1.5}

    def test_without_words_the_index_is_not_queried(self):
        result, calls = run_fulltext(search_string="of the")
        assert (result, calls) == ({}, [])

    def test_a_field_that_is_not_in_the_index_is_refused(self):
        with pytest.raises(ValidationException, match=r"name\.status"):
            run_fulltext(fields=["name.status"])
        # The submission value is the one of the term in a codelist: not in the merged listing
        with pytest.raises(ValidationException, match="submission_value"):
            run_fulltext(fields=["submission_value"], listing=TermListing.TERMS)

    def test_the_limit_of_the_results_applies_to_the_latest_versions(self):
        _, ((query, params),) = run_fulltext(max_results=25)

        assert f"LIMIT {SEARCH_INDEX_LIMIT}" in query
        assert query.rstrip().endswith("LIMIT $max_results")
        # Sorting or aggregating before the LIMIT would read all the matches of the index
        assert "ORDER BY" not in query
        assert "max(" not in query
        assert "codelist_root" not in query
        assert set(params) == {"lucene_query", "max_results"}
        assert params["max_results"] == 25

    @pytest.mark.parametrize(
        "scope",
        [
            {"codelist_uid": "CTCodelist_000001"},
            {"codelist_submission_value": "SEVGRADE"},
            {"codelist_name": "Severity Grade"},
        ],
    )
    def test_in_a_codelist_only_its_terms_are_found_among_many_matches(self, scope):
        _, ((query, params),) = run_fulltext(max_results=25, **scope)

        # The codelist is matched before the LIMIT of the results, so the best matches of other codelists don't count
        assert query.index("(term_root)") < query.index("LIMIT $max_results")
        assert (
            "MATCH (codelist_root)-[:HAS_TERM]->(:CTCodelistTerm)-[:HAS_TERM_ROOT]->(term_root)"
            in query
        )
        assert query.rstrip().endswith("LIMIT $max_results")
        assert params["max_results"] == 25
        assert next(iter(scope.values())) in params.values()

    def test_in_a_codelist_a_submission_value_is_the_one_of_this_codelist(self):
        _, ((query, _),) = run_fulltext(
            fields=["submission_value"],
            listing=TermListing.CODELIST_TERMS,
            codelist_uid="CTCodelist_000001",
        )

        assert "MATCH (codelist_root)-[:HAS_TERM]->(node)" in query
        assert "(:CTCodelistTerm)-[:HAS_TERM_ROOT]->(term_root)" not in query.replace(
            "(node)-[:HAS_TERM_ROOT]->(term_root:CTTermRoot)", ""
        )


class TestSemantic:
    def test_without_codelist_the_vector_index_is_searched(self):
        _, (query, params) = run_semantic(max_results=37)

        assert query.lstrip().startswith("CYPHER 25")
        assert "VECTOR INDEX term_name_embedding_index" in query
        assert f"LIMIT {SEARCH_INDEX_LIMIT}" in query
        assert query.rstrip().endswith("LIMIT $max_results")
        # Sorting before the LIMIT would read all the neighbours of the index
        assert "ORDER BY" not in query
        assert params == {"embedding": [0.1, 0.2], "max_results": 37}

    def test_in_a_codelist_its_terms_are_compared_one_by_one(self):
        _, (query, params) = run_semantic(
            max_results=3, codelist_uid="CTCodelist_000001"
        )

        # The nearest terms of the index would rarely belong to the codelist
        assert "SEARCH" not in query
        assert "vector.similarity.cosine(name_value.embedding, $embedding)" in query
        assert query.rstrip().endswith("LIMIT $max_results")
        assert "MATCH (codelist_root)-[:HAS_TERM]->" in query
        assert params == {
            "embedding": [0.1, 0.2],
            "max_results": 3,
            "codelist_uid": "CTCodelist_000001",
        }

    def test_max_results_is_coerced_to_int(self):
        with pytest.raises(ValueError):
            run_semantic(max_results="50; MATCH (n) DETACH DELETE n")
        with pytest.raises(ValueError):
            run_semantic(
                max_results="50; MATCH (n) DETACH DELETE n", codelist_name="Severity"
            )

    def test_scores_by_term(self):
        result, _ = run_semantic(
            rows=[["CTTerm_2", 0.9], ["CTTerm_1", 0.4], ["CTTerm_2", 0.1]]
        )
        assert list(result.items()) == [("CTTerm_2", 0.9), ("CTTerm_1", 0.4)]


class TestFlagsAndMappingsAgree:
    """The flags of the models say what a field can do, the repository how"""

    @pytest.mark.parametrize(
        ("model", "fulltext_fields", "semantic_fields"),
        [
            (CTTermListItem, TERMS_FULLTEXT_FIELDS, TERMS_SEMANTIC_FIELDS),
            (
                CTCodelistTermListItem,
                CODELIST_TERMS_FULLTEXT_FIELDS,
                CODELIST_TERMS_SEMANTIC_FIELDS,
            ),
        ],
    )
    def test_flags_and_mappings(self, model, fulltext_fields, semantic_fields):
        fields = {field.key: field for field in build_table_schema(model).fields}

        assert {key for key, field in fields.items() if field.fulltext} == set(
            fulltext_fields
        )
        assert {key for key, field in fields.items() if field.semantic} == set(
            semantic_fields
        )

    def test_every_indexed_node_is_linked_to_its_term(self):
        labels = {
            label
            for mapping in (TERMS_FULLTEXT_FIELDS, CODELIST_TERMS_FULLTEXT_FIELDS)
            for label, _ in mapping.values()
        }
        assert labels <= set(TERM_NODE_TO_ROOT)

    def test_modes_of_the_schemas(self):
        for model in (CTTermListItem, CTCodelistTermListItem):
            modes = {mode.mode: mode for mode in build_table_schema(model).search.modes}
            assert set(modes) == set(SearchMode)
            assert len(modes[SearchMode.SEMANTIC].fields) == 1
