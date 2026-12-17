"""Test-support DB helpers.

Provides ``clear_db``. The neomodel connection is obtained lazily on the first
``clear_db()`` call and memoized, rather than at module import time. Opening it
at import scope (``db = get_db_connection()``) would trigger a live network
round-trip — and up to ~20s of retries, or a hard failure — merely on import
(e.g. during ``pytest --collect-only``). Deferring it means importing this
module (or ``testing.suite``) never touches the DB.
"""

from ..core.db import drop_indexes_and_constraints, get_db_connection
from ..core.log import get_logger

logger = get_logger(__name__)

MAX_NBR_NODES_TO_CLEAR = 50000

_db = None


def _get_db():
    """Open (once) and return the neomodel connection.

    Deferred so importing this module has no import-time DB dependency.
    """
    global _db
    if _db is None:
        _db = get_db_connection()
    return _db


def clear_db():
    """Clear test db"""
    db = _get_db()
    result, _meta = db.cypher_query("MATCH (n) RETURN count(n) AS nbr_nodes")
    nbr_nodes = result[0][0]
    if nbr_nodes > MAX_NBR_NODES_TO_CLEAR:
        raise RuntimeError(
            f"The database has too many nodes! Found nodes {nbr_nodes}, limit: {MAX_NBR_NODES_TO_CLEAR}: Is this a real database? Not clearing data."
        )

    logger.info("Clearing database")
    # Delete nodes and relationships
    db.cypher_query("MATCH (n) DETACH DELETE n")
    # Delete indexes and constraints
    drop_indexes_and_constraints()
