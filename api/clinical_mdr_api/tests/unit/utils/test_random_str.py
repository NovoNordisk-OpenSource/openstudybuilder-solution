"""Tests for TestUtils.random_str, the integration tests' random test data helper."""

import itertools
from unittest import mock

import pytest

from clinical_mdr_api.tests.integration.utils import utils as integration_utils
from clinical_mdr_api.tests.integration.utils.utils import TestUtils


@pytest.fixture(autouse=True)
def fresh_issued_values(monkeypatch):
    monkeypatch.setattr(TestUtils, "_issued_random_strs", {})


def test_random_str_format_unchanged():
    value = TestUtils.random_str(6, "submission_value-")
    assert value.startswith("submission_value-")
    suffix = value.removeprefix("submission_value-")
    assert len(suffix) == 6
    assert suffix.isdigit()


def test_random_str_never_repeats_until_space_exhausted():
    values = [TestUtils.random_str(2, "x") for _ in range(100)]
    assert len(set(values)) == 100
    with pytest.raises(RuntimeError, match="all 100 values"):
        TestUtils.random_str(2, "x")


def test_random_str_redraws_on_collision():
    # Every number is drawn twice in a row, so the old code would repeat values.
    repeated_draws = itertools.chain.from_iterable((n, n) for n in itertools.count())
    with mock.patch.object(
        integration_utils, "randint", side_effect=lambda *_: next(repeated_draws)
    ):
        values = [TestUtils.random_str(2, "tst") for _ in range(5)]
    assert values == ["tst00", "tst01", "tst02", "tst03", "tst04"]


def test_random_str_tracks_prefix_and_length_separately():
    assert len({TestUtils.random_str(1, "a") for _ in range(10)}) == 10
    # Other prefixes and lengths have their own value space.
    TestUtils.random_str(1, "b")
    TestUtils.random_str(2, "a")
