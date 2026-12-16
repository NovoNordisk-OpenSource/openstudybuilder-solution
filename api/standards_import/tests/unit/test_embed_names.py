"""Embedding the names of imported codelists and terms, with the database stubbed out."""

from unittest import mock

import pytest

from standards_import.repositories import mdr_repository

LABELS = ("CTTermRoot", "CTTermNameRoot", "CTTermNameValue")


@pytest.fixture
def mdr_query(monkeypatch):
    query = mock.Mock()
    monkeypatch.setattr(mdr_repository, "mdr_query", query)
    return query


@pytest.fixture
def embed_texts(monkeypatch):
    embed = mock.Mock(side_effect=lambda texts: [[float(len(t))] for t in texts])
    monkeypatch.setattr(mdr_repository, "embed_texts", embed)
    return embed


@pytest.fixture(autouse=True)
def enabled(monkeypatch):
    monkeypatch.setattr(mdr_repository.settings, "embedding_enabled", True)


def test_each_distinct_name_is_embedded_once_and_stored_on_every_node(
    mdr_query, embed_texts
):
    mdr_query.side_effect = [
        [
            {"element_id": "1", "name": "Male"},
            {"element_id": "2", "name": "Female"},
            {"element_id": "3", "name": "Male"},
        ],
        [],
    ]

    count = mdr_repository.embed_names(*LABELS, ["T1", "T2", "T3"])

    assert count == 3
    embed_texts.assert_called_once_with(["Female", "Male"])
    rows = mdr_query.call_args_list[1].args[1]["rows"]
    assert rows == [
        {"element_id": "1", "embedding": [4.0]},
        {"element_id": "2", "embedding": [6.0]},
        {"element_id": "3", "embedding": [4.0]},
    ]


def test_nothing_is_done_when_embeddings_are_disabled(
    mdr_query, embed_texts, monkeypatch
):
    monkeypatch.setattr(mdr_repository.settings, "embedding_enabled", False)

    assert mdr_repository.embed_names(*LABELS, ["T1"]) == 0

    mdr_query.assert_not_called()
    embed_texts.assert_not_called()


def test_nothing_is_done_without_concepts(mdr_query, embed_texts):
    assert mdr_repository.embed_names(*LABELS, []) == 0

    mdr_query.assert_not_called()
    embed_texts.assert_not_called()


def test_no_model_is_loaded_when_no_name_is_found(mdr_query, embed_texts):
    mdr_query.return_value = []

    assert mdr_repository.embed_names(*LABELS, ["T1"]) == 0

    embed_texts.assert_not_called()


def test_a_failing_model_does_not_fail_the_import(mdr_query, embed_texts):
    mdr_query.return_value = [{"element_id": "1", "name": "Male"}]
    embed_texts.side_effect = RuntimeError("model unavailable")

    assert mdr_repository.embed_names(*LABELS, ["T1"]) == 0

    assert mdr_query.call_count == 1
