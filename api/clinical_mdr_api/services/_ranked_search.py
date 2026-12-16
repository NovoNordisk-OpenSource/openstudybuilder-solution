from collections.abc import Callable, Iterable
from typing import Protocol

from clinical_mdr_api.models.utils import GenericFilteringReturn


class _Scored(Protocol):
    score: float | None


def merge_best_scores(
    searches: Iterable[dict[str, float]], max_results: int | None = None
) -> dict[str, float]:
    """
    Merges the results of several ranked searches of the same kind, an item found by several
    of them keeping its best score.

    :param searches: Score by uid of the items found by each search
    :param max_results: If provided, only this number of best items is kept
    :return: Score by uid, by decreasing score
    """
    scores: dict[str, float] = {}
    for search in searches:
        for uid, score in search.items():
            scores[uid] = max(score, scores.get(uid, score))
    ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    if max_results is not None:
        ranked = ranked[:max_results]
    return dict(ranked)


def finish_ranked_search[ScoredItem: _Scored](
    items: list[ScoredItem],
    scores: dict[str, float],
    get_uid: Callable[[ScoredItem], str],
    sort_by: dict[str, bool] | None,
    page_number: int,
    page_size: int,
    total_count: bool,
) -> GenericFilteringReturn[ScoredItem]:
    """
    Gives their score to the items found by a ranked search (full-text or semantic), then orders and paginates them.

    The ranked searches find a small set of items, which are all fetched with the generic filtering and sorting.
    Without explicit sorting they must be ordered by score, which the query that fetched them does not know.

    :param scores: Score by uid of the items found by the search
    :param get_uid: Gives the uid of an item
    :param sort_by: Explicit sorting of the request, which overrides the order by score
    :return: The requested page. The total is only returned if total_count is True
    """
    for item in items:
        item.score = scores[get_uid(item)]
    if not sort_by:
        items.sort(key=lambda item: item.score or 0.0, reverse=True)

    total = len(items)
    if page_size > 0:
        first = (page_number - 1) * page_size
        items = items[first : first + page_size]
    return GenericFilteringReturn(items=items, total=total if total_count else 0)
