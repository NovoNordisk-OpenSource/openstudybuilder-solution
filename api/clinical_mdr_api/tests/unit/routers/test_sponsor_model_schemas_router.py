from fastapi.testclient import TestClient

from clinical_mdr_api.main import app
from common.config import settings


def test_schema_version_wider_than_64_bits_is_rejected():
    # Used to reach the Neo4j query and fail with a 500.
    response = TestClient(app).get(
        f"/standards/sponsor-models/schema/{settings.max_int_neo4j + 1}"
    )

    assert response.status_code == 400
    details = response.json()["details"]
    assert [d["field"] for d in details] == [["path", "schema_version"]]
