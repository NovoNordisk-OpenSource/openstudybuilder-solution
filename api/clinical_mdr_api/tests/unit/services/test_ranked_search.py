from types import SimpleNamespace

from clinical_mdr_api.services._ranked_search import (
    finish_ranked_search,
    merge_best_scores,
)


def item(uid):
    return SimpleNamespace(uid=uid, score=None)


def run(uids, scores, **kwargs):
    arguments = {
        "sort_by": None,
        "page_number": 1,
        "page_size": 0,
        "total_count": True,
    } | kwargs
    return finish_ranked_search(
        [item(uid) for uid in uids], scores, lambda found: found.uid, **arguments
    )


def test_items_get_their_score_and_are_ordered_by_decreasing_score():
    result = run("ABC", {"A": 0.5, "B": 0.9, "C": 0.7})

    assert [found.uid for found in result.items] == ["B", "C", "A"]
    assert [found.score for found in result.items] == [0.9, 0.7, 0.5]


def test_explicit_sorting_keeps_the_order_of_the_items_but_gives_the_scores():
    result = run("ABC", {"A": 0.5, "B": 0.9, "C": 0.7}, sort_by={"uid": True})

    assert [found.uid for found in result.items] == ["A", "B", "C"]
    assert [found.score for found in result.items] == [0.5, 0.9, 0.7]


def test_pagination():
    scores = {uid: 1 - index / 10 for index, uid in enumerate("ABCDE")}

    result = run("ABCDE", scores, page_number=2, page_size=2)

    assert [found.uid for found in result.items] == ["C", "D"]
    assert result.total == 5


def test_no_page_size_returns_everything():
    assert len(run("ABC", {"A": 1, "B": 2, "C": 3}).items) == 3


def test_total_is_only_returned_when_requested():
    assert run("A", {"A": 1}, total_count=False).total == 0


def test_merged_searches_keep_the_best_score_of_an_item_found_several_times():
    merged = merge_best_scores([{"A": 0.5, "B": 0.9}, {"A": 0.8, "C": 0.1}])

    assert merged == {"B": 0.9, "A": 0.8, "C": 0.1}
    assert list(merged) == ["B", "A", "C"]


def test_merged_searches_can_be_limited_to_the_best_items():
    merged = merge_best_scores(
        [{"A": 0.5, "B": 0.9}, {"A": 0.8, "C": 0.95}], max_results=2
    )

    assert list(merged) == ["C", "B"]


def test_merging_no_search_finds_nothing():
    assert merge_best_scores([]) == {}
    assert merge_best_scores([{}, {}], max_results=3) == {}
