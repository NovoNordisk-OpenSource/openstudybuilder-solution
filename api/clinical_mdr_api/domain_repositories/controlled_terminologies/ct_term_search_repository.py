"""
Ranked search of the CT terms: the terms found by full-text or semantic search, with their score.

The score only ranks the terms: the listings of terms then apply their filters, sorting and
pagination to the terms found (see CTTermService and CTCodelistService).
"""

from enum import StrEnum

from neomodel import db

from clinical_mdr_api.domain_repositories._fulltext_search_utils import (
    SEARCH_INDEX_LIMIT,
    build_fulltext_field_query,
)
from clinical_mdr_api.domain_repositories.controlled_terminologies.ct_get_all_query_utils import (
    create_codelist_root_match_clause,
)
from common.exceptions import ValidationException

TERM_FULLTEXT_INDEX = "term_fulltext_index"
TERM_VECTOR_INDEX = "term_name_embedding_index"

# Indexed fields of the terms, as (label of the indexed node, property): the nodes the index finds,
# and the way to go from them to the root of their term.
# They must match the `fulltext` flags of the models of the listings, and the index in db/db_schema.py
TERM_NODE_TO_ROOT = {
    "CTTermNameValue": "(node)<-[:LATEST]-(:CTTermNameRoot)<-[:HAS_NAME_ROOT]-(term_root:CTTermRoot)",
    "CTTermAttributesValue": "(node)<-[:LATEST]-(:CTTermAttributesRoot)<-[:HAS_ATTRIBUTES_ROOT]-(term_root:CTTermRoot)",
    "CTCodelistTerm": "(node)-[:HAS_TERM_ROOT]->(term_root:CTTermRoot)",
}

# Full-text indexed fields of the listing of the terms (GET /ct/terms): field key -> (label of the indexed node, property).
# Must match the `fulltext` flags of the model of the listing.
TERMS_FULLTEXT_FIELDS = {
    "name.sponsor_preferred_name": ("CTTermNameValue", "name"),
    "attributes.concept_id": ("CTTermAttributesValue", "concept_id"),
    "attributes.nci_preferred_name": ("CTTermAttributesValue", "preferred_term"),
    "attributes.synonyms": ("CTTermAttributesValue", "synonyms"),
    "attributes.definition": ("CTTermAttributesValue", "definition"),
}
# Same for the listing of the terms of a codelist (GET /ct/codelists/{codelist_uid}/terms)
CODELIST_TERMS_FULLTEXT_FIELDS = {
    "sponsor_preferred_name": ("CTTermNameValue", "name"),
    "concept_id": ("CTTermAttributesValue", "concept_id"),
    "nci_preferred_name": ("CTTermAttributesValue", "preferred_term"),
    "definition": ("CTTermAttributesValue", "definition"),
    "submission_value": ("CTCodelistTerm", "submission_value"),
}
# Fields compared to the vector index on CTTermNameValue.embedding. Must match the `semantic` flags.
TERMS_SEMANTIC_FIELDS = frozenset({"name.sponsor_preferred_name"})
CODELIST_TERMS_SEMANTIC_FIELDS = frozenset({"sponsor_preferred_name"})


class TermListing(StrEnum):
    """The listings of terms that can be searched, each one with its own fields"""

    TERMS = "terms"
    CODELIST_TERMS = "codelist_terms"


FULLTEXT_FIELDS = {
    TermListing.TERMS: TERMS_FULLTEXT_FIELDS,
    TermListing.CODELIST_TERMS: CODELIST_TERMS_FULLTEXT_FIELDS,
}


class CTTermSearchRepository:
    def search_fulltext_scores(
        self,
        search_string: str,
        fields: list[str],
        max_results: int,
        listing: TermListing,
        codelist_uid: str | None = None,
        codelist_submission_value: str | None = None,
        codelist_name: str | None = None,
    ) -> dict[str, float]:
        """
        Full-text search in the given fields of the latest version of the terms.

        :param search_string: The words to look for, tolerating typos and partial words
        :param fields: Keys of the fields to search, among those of the listing (see FULLTEXT_FIELDS)
        :param max_results: Number of best terms returned for each field, after the filter on the latest
            versions and on the codelist
        :param listing: The listing of terms that is searched, which gives the keys of its fields
        :param codelist_uid: If one of the codelist parameters is provided (uid, submission value or name),
            only the terms of this codelist are returned. A submission value is the one of the term in the codelist.
        :return: Full-text score by term uid, the best one if several fields match, by decreasing score
        """
        indexed_fields_by_key = FULLTEXT_FIELDS[listing]
        unsupported = [field for field in fields if field not in indexed_fields_by_key]
        ValidationException.raise_if(
            unsupported,
            msg=f"Fields not supported by full-text search: {', '.join(unsupported)}",
        )
        codelist_root_match = self._codelist_root_match(
            codelist_uid, codelist_submission_value, codelist_name
        )

        scores: dict[str, float] = {}
        for field in fields:
            label, indexed_property = indexed_fields_by_key[field]
            lucene_query = build_fulltext_field_query(search_string, indexed_property)
            if lucene_query is None:
                continue
            scope = ""
            scope_parameters: dict[str, str] = {}
            if codelist_root_match:
                root_match, scope_parameters = codelist_root_match
                if label == "CTCodelistTerm":
                    # The term may be in other codelists, with another submission value
                    scope = f"{root_match} MATCH (codelist_root)-[:HAS_TERM]->(node)"
                else:
                    scope = (
                        f"{root_match} MATCH (codelist_root)-[:HAS_TERM]->"
                        "(:CTCodelistTerm)-[:HAS_TERM_ROOT]->(term_root)"
                    )
            # The index covers several labels and properties: the label of the MATCH restricts to the one searched
            query = f"""
                CYPHER 25
                MATCH (node:{label})
                SEARCH node IN (
                    FULLTEXT INDEX {TERM_FULLTEXT_INDEX}
                    FOR $lucene_query
                    LIMIT {SEARCH_INDEX_LIMIT}
                ) SCORE AS score
                MATCH {TERM_NODE_TO_ROOT[label]}
                {scope}
                RETURN term_root.uid AS uid, score
                LIMIT $max_results
            """
            result, _ = db.cypher_query(
                query,
                {
                    "lucene_query": lucene_query,
                    "max_results": int(max_results),
                    **scope_parameters,
                },
            )
            for uid, score in result:
                scores[uid] = max(score, scores.get(uid, score))
        return dict(sorted(scores.items(), key=lambda item: item[1], reverse=True))

    @staticmethod
    def _codelist_root_match(
        codelist_uid: str | None,
        codelist_submission_value: str | None,
        codelist_name: str | None,
    ) -> tuple[str, dict[str, str]] | None:
        if not (codelist_uid or codelist_submission_value or codelist_name):
            return None
        return create_codelist_root_match_clause(
            codelist_uid, codelist_submission_value, codelist_name
        )

    def search_semantic_scores(
        self,
        embedding: list[float],
        max_results: int,
        codelist_uid: str | None = None,
        codelist_submission_value: str | None = None,
        codelist_name: str | None = None,
    ) -> dict[str, float]:
        """
        Semantic search on the name of the latest version of the terms,
        using the vector index on CTTermNameValue.embedding.

        :param embedding: Embedding of the search string, produced by the same model as the stored embeddings
        :param max_results: Number of nearest terms returned, among those of the codelist if the search
            is limited to one, or among the latest versions of all the terms otherwise
        :param codelist_uid: If one of the codelist parameters is provided (uid, submission value or name),
            only the terms of this codelist are returned
        :return: Cosine similarity score by term uid, ordered by decreasing score
        """
        max_results = int(max_results)
        codelist_root_match = self._codelist_root_match(
            codelist_uid, codelist_submission_value, codelist_name
        )

        if codelist_root_match:
            # A codelist has too few of the terms for the nearest ones of the index to belong to it:
            # its terms are compared one by one
            root_match, parameters = codelist_root_match
            query = f"""
                CYPHER 25
                {root_match}
                MATCH (codelist_root)-[:HAS_TERM]->(:CTCodelistTerm)-[:HAS_TERM_ROOT]->(term_root:CTTermRoot)
                    -[:HAS_NAME_ROOT]->(:CTTermNameRoot)-[:LATEST]->(name_value:CTTermNameValue)
                WHERE name_value.embedding IS NOT NULL
                RETURN term_root.uid AS uid, vector.similarity.cosine(name_value.embedding, $embedding) AS score
                ORDER BY score DESC
                LIMIT $max_results
            """
        else:
            parameters = {}
            query = f"""
                CYPHER 25
                MATCH (name_value:CTTermNameValue)
                SEARCH name_value IN (
                    VECTOR INDEX {TERM_VECTOR_INDEX}
                    FOR $embedding
                    LIMIT {SEARCH_INDEX_LIMIT}
                ) SCORE AS score
                MATCH (name_value)<-[:LATEST]-(:CTTermNameRoot)<-[:HAS_NAME_ROOT]-(term_root:CTTermRoot)
                RETURN term_root.uid AS uid, score
                LIMIT $max_results
            """

        result, _ = db.cypher_query(
            query, {"embedding": embedding, "max_results": max_results, **parameters}
        )

        scores: dict[str, float] = {}
        for uid, score in sorted(result, key=lambda row: row[1], reverse=True):
            scores.setdefault(uid, score)
        return scores
