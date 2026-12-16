import pytest
from pydantic import ValidationError

from clinical_mdr_api.models.preferences import UserPreferencesPatchInput
from common.config import settings


@pytest.fixture
def french_enabled(monkeypatch):
    monkeypatch.setattr(settings, "ENV_SUPPORTED_LANGUAGES", "en, fr")


def test_language_defaults_to_english_only(monkeypatch):
    monkeypatch.setattr(settings, "ENV_SUPPORTED_LANGUAGES", "en")
    assert settings.supported_languages == ["en"]
    assert UserPreferencesPatchInput(language="en").language == "en"
    with pytest.raises(ValidationError) as exc_info:
        UserPreferencesPatchInput(language="fr")
    assert exc_info.value.errors()[0]["type"] == "literal_error"


def test_language_accepts_configured_languages(french_enabled):
    assert settings.supported_languages == ["en", "fr"]
    assert UserPreferencesPatchInput(language="fr").language == "fr"


def test_language_rejects_unconfigured_language(french_enabled):
    with pytest.raises(ValidationError) as exc_info:
        UserPreferencesPatchInput(language="de")
    error = exc_info.value.errors()[0]
    assert error["type"] == "literal_error"
    assert error["ctx"]["expected"] == "'en', 'fr'"


def test_language_is_optional():
    assert UserPreferencesPatchInput().language is None


@pytest.mark.parametrize("raw", ["", " , "])
def test_blank_setting_falls_back_to_english(monkeypatch, raw):
    monkeypatch.setattr(settings, "ENV_SUPPORTED_LANGUAGES", raw)
    assert settings.supported_languages == ["en"]
