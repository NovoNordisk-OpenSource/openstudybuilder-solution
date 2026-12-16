"""The embedding mock must behave like the model without loading it."""

import math

import pytest

from common import embeddings


@pytest.fixture
def mock_enabled(monkeypatch):
    monkeypatch.setattr(embeddings.settings, "embedding_mock", True)
    monkeypatch.setattr(embeddings, "_model", None)

    def no_model():
        raise AssertionError("the mock must not load the model")

    monkeypatch.setattr(embeddings, "_get_model", no_model)


def test_mock_embedding_has_the_configured_size_and_unit_length(mock_enabled):
    vector = embeddings.embed_text("Blood pressure")

    assert len(vector) == embeddings.settings.embedding_dimensions
    assert math.isclose(sum(x * x for x in vector), 1.0, rel_tol=1e-9)


def test_mock_embedding_is_deterministic_per_text(mock_enabled):
    # So a semantic search for an exact name finds that item.
    assert embeddings.embed_text("Heart rate") == embeddings.embed_text("Heart rate")
    assert embeddings.embed_text("Heart rate") != embeddings.embed_text("Body weight")


def test_mock_embed_texts_matches_embed_text(mock_enabled):
    texts = ["Heart rate", "Body weight"]

    assert embeddings.embed_texts(texts) == [embeddings.embed_text(t) for t in texts]
