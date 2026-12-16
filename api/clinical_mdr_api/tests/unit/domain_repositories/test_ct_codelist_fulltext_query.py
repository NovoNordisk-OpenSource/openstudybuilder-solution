"""
Unit tests for the full-text search of the codelists listing: the Lucene query and the call to the index
"""

import re
from unittest.mock import patch

import pytest

from clinical_mdr_api.domain_repositories._fulltext_search_utils import (
    SEARCH_INDEX_LIMIT,
    build_fulltext_field_query,
)
from clinical_mdr_api.domain_repositories.controlled_terminologies.ct_codelist_aggregated_repository import (
    CTCodelistAggregatedRepository,
)
from common.exceptions import ValidationException

AGGREGATED_REPO_MODULE = "clinical_mdr_api.domain_repositories.controlled_terminologies.ct_codelist_aggregated_repository"


def build(search_string, indexed_property="name"):
    return build_fulltext_field_query(search_string, indexed_property)


@pytest.mark.parametrize(
    ("search_string", "expected"),
    [
        # A word is looked for as the index reads it, with typos, or as the start of a word
        ("Alzheimer", 'name:(("Alzheimer" OR Alzheimer~2 OR Alzheimer*))'),
        # All the words are required, in any order
        (
            "Alzheimer diseases",
            'name:(("Alzheimer" OR Alzheimer~2 OR Alzheimer*) AND ("diseases" OR diseases~2 OR diseases*))',
        ),
        # The number of typos tolerated depends on the length of the word
        ("ab", 'name:(("ab" OR ab*))'),
        ("abc", 'name:(("abc" OR abc~1 OR abc*))'),
        ("abcde", 'name:(("abcde" OR abcde~1 OR abcde*))'),
        ("abcdef", 'name:(("abcdef" OR abcdef~2 OR abcdef*))'),
        # The possessive is not indexed
        ("Alzheimer's", 'name:(("Alzheimer" OR Alzheimer~2 OR Alzheimer*))'),
        (
            "Doctor\u2019s note",
            'name:(("Doctor" OR Doctor~2 OR Doctor*) AND ("note" OR note~1 OR note*))',
        ),
        # Words are not cut on hyphens or underscores: the index does it, but not for what holds digits
        ("T-cell", 'name:(("T-cell" OR T\\-cell~2 OR T\\-cell*))'),
        ("LB_TEST", 'name:(("LB_TEST" OR LB_TEST~2 OR LB_TEST*))'),
        # A word with digits is also looked for inside the words
        (
            "C66742",
            'name:(("C66742" OR C66742~2 OR C66742* OR *C66742*))',
        ),
        (
            "COVID-19",
            'name:(("COVID-19" OR COVID\\-19~2 OR COVID\\-19* OR *COVID\\-19*))',
        ),
        # Stop words are not indexed: requiring them would find nothing
        (
            "severity of the disease",
            'name:(("severity" OR severity~2 OR severity*) AND ("disease" OR disease~2 OR disease*))',
        ),
    ],
)
def test_lucene_query(search_string, expected):
    assert build(search_string) == expected


@pytest.mark.parametrize("search_string", ["of the", "  ", "-", "'s", "", "of, the."])
def test_nothing_to_look_for(search_string):
    assert build(search_string) is None


@pytest.mark.parametrize(
    "search_string",
    [
        'a" OR name:*',
        "x) OR (y",
        "name:secret",
        "a\\b",
        "a~9",
        "a^5",
        "*:*",
        "a AND b",
        '"; DROP',
        "{a TO z}",
        "[1 TO 5]",
        "a&&b || !c",
    ],
)
def test_lucene_syntax_cannot_be_injected(search_string):
    query = build(search_string)
    if query is None:
        return
    # Without the escaped characters and the content of the phrases, which are literal text,
    # only the operators put by the builder remain
    skeleton = re.sub(r'"[^"]*"', '""', re.sub(r"\\.", "", query))
    word = r'[^\s"~*?:^()\[\]{}!+\-&|/\\]*'
    clause = rf'\(""( OR {word}~[12])?( OR {word}\*)( OR \*{word}\*)?\)'
    assert re.fullmatch(rf"name:\({clause}( AND {clause})*\)", skeleton), skeleton


def run_search(search_string, fields, rows=None):
    with patch(f"{AGGREGATED_REPO_MODULE}.db") as mock_db:
        mock_db.cypher_query.return_value = (rows or [], None)
        result = CTCodelistAggregatedRepository.__new__(
            CTCodelistAggregatedRepository
        ).search_fulltext_scores(search_string, fields=fields, max_results=25)
    return result, mock_db.cypher_query.call_args_list


def test_the_index_is_queried_once_per_field_and_restricted_to_it():
    _, calls = run_search("Alzheimer", ["name.name", "attributes.submission_value"])
    assert len(calls) == 2

    (name_query, name_params), (submission_query, submission_params) = (
        call.args for call in calls
    )
    for query, label in [
        (name_query, "CTCodelistNameValue"),
        (submission_query, "CTCodelistAttributesValue"),
    ]:
        assert query.lstrip().startswith("CYPHER 25")
        assert f"MATCH (node:{label})" in query
        assert "FULLTEXT INDEX codelist_fulltext_index" in query
        assert f"LIMIT {SEARCH_INDEX_LIMIT}" in query
        # The limit of the results applies to the latest versions, without sorting nor aggregating before
        assert query.rstrip().endswith("LIMIT $max_results")
        assert "ORDER BY" not in query
        assert "max(" not in query
    assert name_params == {
        "lucene_query": 'name:(("Alzheimer" OR Alzheimer~2 OR Alzheimer*))',
        "max_results": 25,
    }
    assert submission_params == {
        "lucene_query": 'submission_value:(("Alzheimer" OR Alzheimer~2 OR Alzheimer*))',
        "max_results": 25,
    }


def test_the_index_is_not_queried_without_words():
    result, calls = run_search("of the", ["name.name"])
    assert result == {}
    assert calls == []


def test_best_score_by_decreasing_order():
    result, _ = run_search(
        "Alzheimer",
        ["name.name"],
        rows=[["CTCodelist_000001", 0.4], ["CTCodelist_000002", 0.9]],
    )
    assert list(result.items()) == [
        ("CTCodelist_000002", 0.9),
        ("CTCodelist_000001", 0.4),
    ]


def test_a_field_that_is_not_in_the_index_is_refused():
    with pytest.raises(ValidationException, match=r"attributes\.name"):
        run_search("Alzheimer", ["attributes.name"])
