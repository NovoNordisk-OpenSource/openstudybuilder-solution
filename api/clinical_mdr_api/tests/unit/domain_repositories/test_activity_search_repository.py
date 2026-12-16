from unittest.mock import patch

import pytest

from clinical_mdr_api.domain_repositories._fulltext_search_utils import (
    SEARCH_INDEX_LIMIT,
)
from clinical_mdr_api.domain_repositories.concepts.activities.activity_search_repository import (
    ACTIVITY_FULLTEXT_INDEX,
    ACTIVITY_INSTANCE_FULLTEXT_INDEX,
    ActivitySearchRepository,
)

MODULE = "clinical_mdr_api.domain_repositories.concepts.activities.activity_search_repository"


def run(method, search_string="blood", rows=None, max_results=25):
    with patch(f"{MODULE}.db") as mock_db:
        mock_db.cypher_query.return_value = (rows or [], None)
        result = getattr(ActivitySearchRepository(), method)(search_string, max_results)
    return result, mock_db.cypher_query.call_args


def test_activities_are_searched_in_their_index_by_name():
    _, call = run("search_activity_scores")

    query, params = call.args
    assert query.lstrip().startswith("CYPHER 25")
    assert "MATCH (node:ActivityValue)" in query
    assert f"FULLTEXT INDEX {ACTIVITY_FULLTEXT_INDEX}" in query
    assert f"LIMIT {SEARCH_INDEX_LIMIT}" in query
    assert "(node)<-[:LATEST]-(root:ActivityRoot)" in query
    assert params["lucene_query"].startswith("name:(")


def test_max_results_limits_the_latest_versions_not_the_index_matches():
    _, call = run("search_activity_scores", max_results=25)

    query, params = call.args
    assert params["max_results"] == 25
    assert query.rstrip().endswith("LIMIT $max_results")
    # Sorting or aggregating before the LIMIT would read all the matches of the index
    assert "ORDER BY" not in query
    assert "max(" not in query


def test_instances_are_searched_in_their_index_by_name():
    _, call = run("search_activity_instance_scores")

    query, _ = call.args
    assert "MATCH (node:ActivityInstanceValue)" in query
    assert f"FULLTEXT INDEX {ACTIVITY_INSTANCE_FULLTEXT_INDEX}" in query
    assert "(node)<-[:LATEST]-(root:ActivityInstanceRoot)" in query


def test_scores_by_uid_by_decreasing_score():
    result, _ = run("search_activity_scores", rows=[["A_1", 0.4], ["A_2", 0.9]])
    assert list(result.items()) == [("A_2", 0.9), ("A_1", 0.4)]


def test_without_words_the_index_is_not_queried():
    with patch(f"{MODULE}.db") as mock_db:
        result = ActivitySearchRepository().search_activity_scores("of the", 25)
    assert result == {}
    mock_db.cypher_query.assert_not_called()


def test_max_results_is_coerced_to_int():
    with pytest.raises(ValueError):
        run("search_activity_scores", max_results="5; MATCH (n) DETACH DELETE n")
