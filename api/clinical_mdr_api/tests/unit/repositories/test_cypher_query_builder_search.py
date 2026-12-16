import pytest

from clinical_mdr_api.repositories._utils import (
    CypherQueryBuilder,
    FilterDict,
    FilterOperator,
    whole_words_regex,
)
from common.exceptions import ValidationException


def _builder(filters=None, operator=FilterOperator.AND, **kwargs):
    return CypherQueryBuilder(
        match_clause="MATCH (n:Node)",
        alias_clause="n",
        filter_by=FilterDict.model_validate({"elements": filters or {}}),
        filter_operator=operator,
        **kwargs,
    )


def test_no_search_adds_no_filter():
    assert _builder().filter_clause == ""


def test_contains_search_in_any_of_the_properties():
    builder = _builder(search_term="Sev", search_properties=["n.name", "n.code"])

    assert builder.filter_clause == (
        "WHERE (toLower(toString(n.name)) CONTAINS $search_term "
        "OR toLower(toString(n.code)) CONTAINS $search_term)"
    )
    assert builder.parameters["search_term"] == "sev"
    assert "WHERE (toLower" in builder.full_query
    assert "WHERE (toLower" in builder.count_query


def test_whole_words_search_uses_a_regular_expression():
    builder = _builder(
        search_term="Sev", search_properties=["n.name"], search_whole_words=True
    )

    assert builder.filter_clause == "WHERE (toString(n.name) =~ $search_pattern)"
    assert builder.parameters["search_pattern"] == whole_words_regex("Sev")
    assert "search_term" not in builder.parameters


def test_contains_search_in_a_list_property_looks_at_each_item():
    builder = _builder(
        search_term="Sev",
        search_properties=["n.name", "n.synonyms"],
        search_list_properties=["n.synonyms"],
    )

    assert builder.filter_clause == (
        "WHERE (toLower(toString(n.name)) CONTAINS $search_term "
        "OR any(item IN n.synonyms WHERE toLower(item) CONTAINS $search_term))"
    )


def test_whole_words_search_in_a_list_property_looks_at_each_item():
    builder = _builder(
        search_term="Sev",
        search_properties=["n.synonyms"],
        search_list_properties=["n.synonyms"],
        search_whole_words=True,
    )

    assert builder.filter_clause == (
        "WHERE (any(item IN n.synonyms WHERE item =~ $search_pattern))"
    )


@pytest.mark.parametrize("operator", [FilterOperator.AND, FilterOperator.OR])
def test_search_is_anded_with_the_filters_whatever_the_operator(operator):
    builder = _builder(
        filters={"n.code": {"v": ["A"]}, "n.kind": {"v": ["B"]}},
        operator=operator,
        search_term="sev",
        search_properties=["n.name"],
    )

    # The filters are grouped, so that the OR does not extend to the search
    assert builder.filter_clause.endswith(
        ") AND (toLower(toString(n.name)) CONTAINS $search_term)"
    )
    assert builder.filter_clause.startswith("WHERE (")
    assert f" {operator.value.upper()} " in builder.filter_clause


def test_search_without_properties_or_term_is_ignored():
    assert _builder(search_term="sev").filter_clause == ""
    assert _builder(search_properties=["n.name"]).filter_clause == ""


def test_search_properties_are_validated():
    with pytest.raises(ValidationException):
        _builder(search_term="sev", search_properties=["n.name) OR (1=1"])


def test_whole_words_regex_takes_the_search_string_literally():
    pattern = whole_words_regex("a.b (c)")

    assert pattern.startswith("(?is).*")
    assert "\\Qa.b (c)\\E" in pattern


def test_whole_words_regex_is_not_broken_by_the_end_of_a_quotation():
    pattern = whole_words_regex("a\\Eb")

    assert "\\Qa\\E\\\\E\\Qb\\E" in pattern
