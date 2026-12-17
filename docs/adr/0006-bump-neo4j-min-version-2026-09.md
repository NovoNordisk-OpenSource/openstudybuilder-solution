# Bump neo4j minimum version requirement to 2026.09

## Status

Accepted

## Context

OpenStudyBuilder will now leverage vector search. Cypher 25 introduced a new syntax for 
vector and fulltext search, better optimized than the previous procedure-based onse. Additionally, the procedure-based ones are now deprecated.

```cypher
# New syntax is pure Cypher
MATCH (m:Movie {title: 'Godfather, The'})
MATCH (movie: Movie)
  SEARCH movie IN (
    VECTOR INDEX moviePlots
    FOR m.embedding
    LIMIT 5
  ) SCORE AS score
RETURN movie, score

# Previous syntax is a procedure
MATCH (m:Movie {title: 'Godfather, The'})
CALL db.index.vector.queryNodes('moviePlots', 5, m.embedding)
YIELD node AS movie, score
RETURN movie, score
```

## Decision

Introduce this new syntax instead of the deprecated one to avoid adding technical debt
on a brand new feature of OSB.

## Consequences

Bump minimum required version of OSB to 2026.09 (2026.01 for vector, 2026.09 for fulltext)
Note: 2026.09 also introduces Vector indexes with similar recall but lower RAM footprint.