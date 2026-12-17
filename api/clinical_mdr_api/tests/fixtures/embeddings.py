import logging

import pytest

from common.config import settings

__all__ = ["mock_embeddings", "real_embeddings"]

log = logging.getLogger(__name__)


@pytest.fixture(scope="session", autouse=True)
def mock_embeddings(request: pytest.FixtureRequest):
    """Use the embedding mock instead of the sentence-transformers model.

    Every codelist and term name save embeds the name, so without this each
    pytest-xdist worker loads the model (several seconds and about 0.5 GB).
    Tests that check meaning-based ranking opt back in with `real_embeddings`.
    """
    log.info("%s fixture: mocking embeddings", request.fixturename)
    with pytest.MonkeyPatch.context() as monkeypatch:
        monkeypatch.setattr(settings, "embedding_mock", True)
        yield


@pytest.fixture(scope="module")
def real_embeddings(request: pytest.FixtureRequest):
    """Use the real embedding model for a whole test module.

    Apply it with `pytestmark = pytest.mark.usefixtures("real_embeddings")` so
    it is set up before the module's test data, whose names must be embedded
    with the real model too.
    """
    log.info("%s fixture: using the real embedding model", request.fixturename)
    with pytest.MonkeyPatch.context() as monkeypatch:
        monkeypatch.setattr(settings, "embedding_mock", False)
        yield
