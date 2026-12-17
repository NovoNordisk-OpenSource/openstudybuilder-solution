"""
Ranked (full-text) search of activities and activity instances, on their name.
"""

from neomodel import db

from clinical_mdr_api.domain_repositories._fulltext_search_utils import (
    SEARCH_INDEX_LIMIT,
    build_fulltext_field_query,
)

ACTIVITY_FULLTEXT_INDEX = "activity_fulltext_index"
ACTIVITY_INSTANCE_FULLTEXT_INDEX = "activity_instance_fulltext_index"


class ActivitySearchRepository:
    def search_activity_scores(
        self, search_string: str, max_results: int
    ) -> dict[str, float]:
        """Full-text search in the name of the latest version of the activities."""
        return self._search_name(
            search_string,
            max_results,
            index_name=ACTIVITY_FULLTEXT_INDEX,
            value_label="ActivityValue",
            root_label="ActivityRoot",
        )

    def search_activity_instance_scores(
        self, search_string: str, max_results: int
    ) -> dict[str, float]:
        """Full-text search in the name of the latest version of the activity instances."""
        return self._search_name(
            search_string,
            max_results,
            index_name=ACTIVITY_INSTANCE_FULLTEXT_INDEX,
            value_label="ActivityInstanceValue",
            root_label="ActivityInstanceRoot",
        )

    @staticmethod
    def _search_name(
        search_string: str,
        max_results: int,
        index_name: str,
        value_label: str,
        root_label: str,
    ) -> dict[str, float]:
        """
        :param max_results: Number of best activities returned, as the matches are filtered
            on the latest versions before being limited
        :return: Score by uid, ordered by decreasing score. Empty if the search string has no word to look for
        """
        lucene_query = build_fulltext_field_query(search_string, "name")
        if lucene_query is None:
            return {}
        query = f"""
            CYPHER 25
            MATCH (node:{value_label})
            SEARCH node IN (
                FULLTEXT INDEX {index_name}
                FOR $lucene_query
                LIMIT {SEARCH_INDEX_LIMIT}
            ) SCORE AS score
            MATCH (node)<-[:LATEST]-(root:{root_label})
            RETURN root.uid AS uid, score
            LIMIT $max_results
        """
        result, _ = db.cypher_query(
            query, {"lucene_query": lucene_query, "max_results": int(max_results)}
        )
        return dict(sorted(result, key=lambda row: row[1], reverse=True))
