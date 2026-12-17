"""Unit tests for ``load_test_data``: no database needed.

Each test builds a throwaway task package under ``tmp_path`` with a unique
name, so nothing clashes in ``sys.modules`` between tests.
"""

import logging
import uuid

import pytest

from db_change_framework.tasks import load_test_data


def _make_package(tmp_path, monkeypatch, data_source=None):
    name = f"fake_task_{uuid.uuid4().hex}"
    package_dir = tmp_path / name
    package_dir.mkdir()
    (package_dir / "__init__.py").write_text("")
    if data_source is not None:
        (package_dir / "data.py").write_text(data_source)
    monkeypatch.syspath_prepend(str(tmp_path))
    return name


def test_returns_test_data_when_data_module_exists(tmp_path, monkeypatch):
    package = _make_package(tmp_path, monkeypatch, 'TEST_DATA = "CREATE (:Seed);"\n')
    assert load_test_data(package) == "CREATE (:Seed);"


def test_returns_none_and_warns_when_data_module_is_absent(
    tmp_path, monkeypatch, caplog
):
    package = _make_package(tmp_path, monkeypatch)
    with caplog.at_level(logging.WARNING):
        assert load_test_data(package) is None
    assert "No test data available" in caplog.text


def test_import_error_inside_data_module_propagates(tmp_path, monkeypatch):
    package = _make_package(
        tmp_path, monkeypatch, "import module_that_does_not_exist\nTEST_DATA = ''\n"
    )
    with pytest.raises(ModuleNotFoundError, match="module_that_does_not_exist"):
        load_test_data(package)


def test_syntax_error_in_data_module_propagates(tmp_path, monkeypatch):
    package = _make_package(tmp_path, monkeypatch, "TEST_DATA = (\n")
    with pytest.raises(SyntaxError):
        load_test_data(package)


def test_missing_attribute_raises(tmp_path, monkeypatch):
    package = _make_package(tmp_path, monkeypatch, "OTHER = 1\n")
    with pytest.raises(AttributeError, match="does not define TEST_DATA"):
        load_test_data(package)


def test_custom_module_and_attribute(tmp_path, monkeypatch):
    package = _make_package(tmp_path, monkeypatch)
    (tmp_path / package / "seed.py").write_text('CYPHER = "MATCH (n) RETURN n;"\n')
    assert (
        load_test_data(package, module="seed", attr="CYPHER") == "MATCH (n) RETURN n;"
    )
