"""Schema migrations needed to enable semantic search on the names of codelists and terms.

Creates the vector indexes on CTCodelistNameValue.embedding and CTTermNameValue.embedding and computes
the embedding of the name of every existing CTCodelistNameValue and CTTermNameValue node.
Also re-creates the full-text indexes, of which the search of codelists and terms need the `classic` analyzer.

Needs the dependencies of the `semantic` group: `uv sync --group semantic`,
then `uv run --group semantic poe migrate_semantic`.
"""

import functools
import os

from db.db_schema import FULLTEXT_INDEXES, VECTOR_INDEXES
from sentence_transformers import SentenceTransformer

from migrations.common import migrate_indexes_and_constraints
from migrations.utils.utils import (
    SchemaMigrationNode,
    get_db_connection,
    get_db_driver,
    get_logger,
    load_env,
    print_counters_table,
    run_cypher_query,
)

logger = get_logger(os.path.basename(__file__))
DB_DRIVER = get_db_driver()
DB_CONNECTION = get_db_connection()
MIGRATION_DESC = "schema-migration-semantic-search"

# (label of the nodes with a name to embed, vector index on their embedding, readable name of the entity)
EMBEDDED_NAMES = [
    ("CTCodelistNameValue", "codelist_name_embedding_index", "codelist"),
    ("CTTermNameValue", "term_name_embedding_index", "term"),
]

# The embeddings must be computed the same way as in the API (api/common/embeddings.py):
# same model (EMBEDDING_MODEL_NAME is read by both), truncated to the size of the vector index.
EMBEDDING_MODEL_NAME = load_env(
    "EMBEDDING_MODEL_NAME", "NeuML/pubmedbert-base-embeddings-matryoshka"
)
EMBEDDING_DIMENSIONS = next(
    index[3] for index in VECTOR_INDEXES if index[2] == EMBEDDED_NAMES[0][1]
)
assert all(
    index[3] == EMBEDDING_DIMENSIONS
    for index in VECTOR_INDEXES
    if index[2] in [vector_index for _, vector_index, _ in EMBEDDED_NAMES]
), "The vector indexes must have the same number of dimensions"

# Number of distinct names embedded and written to the database at once
EMBEDDING_BATCH_SIZE = 64

INDEX_ONLINE_TIMEOUT_SECONDS = 600


@functools.cache
def load_embedding_model() -> SentenceTransformer:
    """Loaded once, and only if there is a name to embed"""
    return SentenceTransformer(EMBEDDING_MODEL_NAME, truncate_dim=EMBEDDING_DIMENSIONS)


def create_name_embeddings(db_driver, log, label, entity) -> bool:
    """
    Compute and store the embedding of the name of each node with the given label.

    Nodes that already have an embedding of the expected size are left untouched,
    so the migration can safely be run again after a failure.
    Names are embedded once, whatever the number of nodes sharing them.
    """

    log.info("Looking for %s nodes without embedding", label)
    records, _ = run_cypher_query(
        db_driver,
        f"""
        MATCH (value:{label})
        WHERE value.name IS NOT NULL AND value.name <> ''
            AND (value.embedding IS NULL OR size(value.embedding) <> $dimensions)
        RETURN DISTINCT value.name AS name
        ORDER BY name
        """,
        {"dimensions": EMBEDDING_DIMENSIONS},
    )
    names = [record["name"] for record in records]
    if not names:
        log.info("All %s nodes already have an embedding", label)
        return False

    log.info(
        "Computing embeddings of %s distinct %s names with model '%s' (%s dimensions)",
        len(names),
        entity,
        EMBEDDING_MODEL_NAME,
        EMBEDDING_DIMENSIONS,
    )
    model = load_embedding_model()

    contains_updates = False
    for start in range(0, len(names), EMBEDDING_BATCH_SIZE):
        batch = names[start : start + EMBEDDING_BATCH_SIZE]
        embeddings = model.encode(batch, convert_to_numpy=True)
        rows = [
            {"name": name, "embedding": embedding.tolist()}
            for name, embedding in zip(batch, embeddings)
        ]
        _, summary = run_cypher_query(
            db_driver,
            f"""
            UNWIND $rows AS row
            MATCH (value:{label} {{name: row.name}})
            WHERE value.embedding IS NULL OR size(value.embedding) <> $dimensions
            CALL db.create.setNodeVectorProperty(value, 'embedding', row.embedding)
            """,
            {"rows": rows, "dimensions": EMBEDDING_DIMENSIONS},
        )
        contains_updates = contains_updates or summary.counters.contains_updates
        log.info("Embedded %s/%s %s names", start + len(batch), len(names), entity)
        print_counters_table(summary.counters)

    return contains_updates


def await_indexes(db_driver, log) -> None:
    """Wait for the indexes to be populated, so that the search is usable once the migration is done."""

    for index_name in [vector_index for _, vector_index, _ in EMBEDDED_NAMES] + [
        index[2] for index in FULLTEXT_INDEXES
    ]:
        log.info("Waiting for index '%s' to be online", index_name)
        run_cypher_query(
            db_driver,
            "CALL db.awaitIndex($index_name, $timeout)",
            {"index_name": index_name, "timeout": INDEX_ONLINE_TIMEOUT_SECONDS},
        )


def main():
    logger.info("Running migration on DB '%s'", os.environ["DATABASE_NAME"])

    with SchemaMigrationNode(filename=__file__, driver=DB_DRIVER):
        ### Common migrations (also creates the vector and full-text indexes)
        migrate_indexes_and_constraints(DB_CONNECTION, logger)

        ### Release specific migrations
        for label, _, entity in EMBEDDED_NAMES:
            create_name_embeddings(DB_DRIVER, logger, label, entity)
        await_indexes(DB_DRIVER, logger)


if __name__ == "__main__":
    main()
