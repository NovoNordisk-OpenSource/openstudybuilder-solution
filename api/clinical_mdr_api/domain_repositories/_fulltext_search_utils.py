"""
Building blocks shared by the full-text and semantic search of any listing: the Lucene query construction,
and the limit of the SEARCH clauses.
"""

import re

from clinical_mdr_api.repositories._utils import escape_lucene_special_chars

# SEARCH needs a literal LIMIT: set high so matches stream by score and the RETURN's LIMIT caps (no sort/aggregation before it)
SEARCH_INDEX_LIMIT = 100_000

# Words that the analyzer of the full-text indexes (classic) leaves out of the index:
# a term for one of them can never match, so it must not be required
FULLTEXT_STOP_WORDS = frozenset(
    {
        "a", "an", "and", "are", "as", "at", "be", "but", "by", "for", "if", "in",
        "into", "is", "it", "no", "not", "of", "on", "or", "such", "that", "the",
        "their", "then", "there", "these", "they", "this", "to", "was", "will", "with",
    }
)  # fmt: skip
# Longest words in which no typo, then a single typo, is tolerated by the full-text search
FULLTEXT_NO_TYPO_MAX_LENGTH = 2
FULLTEXT_ONE_TYPO_MAX_LENGTH = 5


def build_fulltext_field_query(search_string: str, indexed_property: str) -> str | None:
    """
    Builds the Lucene query looking for the search string in one property of a full-text index.

    Each word of the search string, as separated by spaces, has to be found, whatever the order, either:
    - as the analyzer of the index reads it (a phrase): it cuts words on hyphens and underscores,
      but keeps together what holds digits, e.g. `COVID-19` or `2020-03-27`, so it is not for us to split them
    - with typos, or as the start of a word (partial words)
    - inside a word, if it holds digits (a version or a number in a code).
    Possessives ('s) are removed, as the index does, and stop words are left out, as they are not indexed.

    :return: The query, or None if the search string has no word to look for
    """
    words = [
        word
        for word in re.sub(r"['\u2019]s\b", "", search_string).split()
        if re.search(r"[^\W_]", word)
        and re.sub(r"\W", "", word).lower() not in FULLTEXT_STOP_WORDS
    ]
    if not words:
        return None
    clauses = []
    for word in words:
        escaped = escape_lucene_special_chars(word)
        phrase = word.replace("\\", "\\\\").replace('"', '\\"')
        alternatives = [f'"{phrase}"']
        # Number of typos tolerated, depending on the length of the word
        typos = (
            0
            if len(word) <= FULLTEXT_NO_TYPO_MAX_LENGTH
            else 1 if len(word) <= FULLTEXT_ONE_TYPO_MAX_LENGTH else 2
        )
        if typos:
            alternatives.append(f"{escaped}~{typos}")
        alternatives.append(f"{escaped}*")
        if any(character.isdigit() for character in word):
            alternatives.append(f"*{escaped}*")
        clauses.append(f"({' OR '.join(alternatives)})")
    return f"{indexed_property}:({' AND '.join(clauses)})"
