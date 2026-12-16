"""neomodel-based database helpers.

Provides the subset the correction framework uses: ``get_db_connection``,
``execute_statements``, ``drop_indexes_and_constraints``. These operate on the
neomodel global ``db`` connection. Duplicated here so the framework is
self-contained; deduped later when migrations adopt this framework.
"""

import time

import neo4j.exceptions
from neomodel import config as neoconfig
from neomodel import db

from .log import get_logger, load_env

logger = get_logger(__name__)


def get_db_connection():
    db_url = load_env("DATABASE_URL")
    db_name = load_env("DATABASE_NAME")
    create_db = load_env("CREATE_DB", "False")

    logger.info(
        "Getting db connection from ENV params [url, name]: [%s, %s]",
        db_url,
        db_name,
    )

    neoconfig.DATABASE_URL = db_url
    db.set_connection(neoconfig.DATABASE_URL)

    if db_name:
        neoconfig.DATABASE_URL = f"{db_url}/{db_name}"
        logger.info(
            "Creating database '%s' if it doesn't exist",
            db_name,
        )
        if create_db == "true":
            # Without WAIT the command returns while the new database is still
            # starting, and the first query against it can fail with
            # DatabaseNotFound.
            db.cypher_query("CREATE DATABASE $db IF NOT EXISTS WAIT", {"db": db_name})
        db.set_connection(neoconfig.DATABASE_URL)

    try_cnt = 1
    db_exists = False
    while try_cnt < 10 and not db_exists:
        try:
            try_cnt = try_cnt + 1
            db.cypher_query("MATCH (n) RETURN n LIMIT 3")
            db_exists = True
        except neo4j.exceptions.ClientError as exc:
            logger.info(
                "Database '%s' still not reachable (%s), pausing for 2 seconds",
                db_name,
                exc.code,
            )
            time.sleep(2)
    if not db_exists:
        raise RuntimeError(f"Database '{db_name}' is not available")

    return db


def execute_statements(statements: str):
    """Splits multiple cypher statements delimited by `;\n`
    and executes them one by one"""
    for statement in statements.split(";\n"):
        if statement.strip():
            logger.info("Cypher statement: %s", statement.strip())
            db.cypher_query(statement.strip())


def drop_indexes_and_constraints():
    """Drops all indexes and constraints"""
    constraints, _ = db.cypher_query("SHOW ALL CONSTRAINTS YIELD name")
    for constraint in constraints:
        drop_statement = "DROP CONSTRAINT " + constraint[0]
        print(drop_statement)
        db.cypher_query(drop_statement)

    indexes, _ = db.cypher_query(
        "SHOW ALL INDEXES YIELD name, type, indexProvider, labelsOrTypes, properties"
    )
    for (
        index_name,
        index_type,
        index_provider,
        index_labels,
        index_properties,
    ) in indexes:
        if (
            index_type == "LOOKUP"
            and index_provider.startswith("token-lookup")
            and index_labels is None
            and index_properties is None
        ):
            print(f"Keeping default index {index_name}")
        else:
            drop_statement = "DROP INDEX " + index_name
            print(drop_statement)
            db.cypher_query(drop_statement)
