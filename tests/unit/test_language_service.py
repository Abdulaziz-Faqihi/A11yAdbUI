"""Unit tests for language discovery, metadata parsing, and fallback behaviors."""

import json
from pathlib import Path

from a11yadbui.application.services.language_service import (
    DEFAULT_LANGUAGE,
    LanguageService,
)
from a11yadbui.core.models.language import LanguageInfo


def test_language_info_display_name() -> None:
    """Verify LanguageInfo display_name formatting."""
    arabic = LanguageInfo(code="ar", name="Arabic", native_name="العربية")
    assert arabic.display_name == "العربية (Arabic)"

    english = LanguageInfo(code="en", name="English", native_name="English")
    assert english.display_name == "English"

    fallback = LanguageInfo(code="xx", name="Unknown", native_name="")
    assert fallback.display_name == "Unknown"


def test_discover_initial_languages_ar_and_en() -> None:
    """Verify discovering initial bundled languages (ar and en) from repo."""
    service = LanguageService()
    discovered = service.discover_languages()
    codes = {lang.code for lang in discovered}

    assert "en" in codes
    assert "ar" in codes

    en_info = next(lang for lang in discovered if lang.code == "en")
    assert en_info.name == "English"
    assert en_info.native_name == "English"

    ar_info = next(lang for lang in discovered if lang.code == "ar")
    assert ar_info.name == "Arabic"
    assert ar_info.native_name == "العربية"


def test_discover_new_language_without_code_modification(tmp_path: Path) -> None:
    """Verify that adding a new directory with language.json is dynamically discovered."""
    lang_root = tmp_path / "languages"
    lang_root.mkdir()

    # Create en
    en_dir = lang_root / "en"
    en_dir.mkdir()
    (en_dir / "language.json").write_text(
        json.dumps({"code": "en", "name": "English", "native_name": "English"}),
        encoding="utf-8",
    )

    # Create newly added language: French
    fr_dir = lang_root / "fr"
    fr_dir.mkdir()
    (fr_dir / "language.json").write_text(
        json.dumps({"code": "fr", "name": "French", "native_name": "Français"}),
        encoding="utf-8",
    )

    # Create newly added language: German
    de_dir = lang_root / "de"
    de_dir.mkdir()
    (de_dir / "language.json").write_text(
        json.dumps({"code": "de", "name": "German", "native_name": "Deutsch"}),
        encoding="utf-8",
    )

    service = LanguageService(languages_dir=lang_root)
    discovered = service.discover_languages()
    codes = [lang.code for lang in discovered]

    assert codes == ["de", "en", "fr"]
    fr_info = next(lang for lang in discovered if lang.code == "fr")
    assert fr_info.name == "French"
    assert fr_info.native_name == "Français"
    assert fr_info.display_name == "Français (French)"


def test_missing_languages_directory(tmp_path: Path) -> None:
    """A missing languages directory safely falls back to DEFAULT_LANGUAGE without crashing."""
    non_existent = tmp_path / "does_not_exist"
    service = LanguageService(languages_dir=non_existent)
    discovered = service.discover_languages()

    assert len(discovered) == 1
    assert discovered[0] == DEFAULT_LANGUAGE


def test_empty_languages_directory(tmp_path: Path) -> None:
    """An empty languages directory safely falls back to DEFAULT_LANGUAGE."""
    empty_dir = tmp_path / "empty_languages"
    empty_dir.mkdir()

    service = LanguageService(languages_dir=empty_dir)
    discovered = service.discover_languages()

    assert len(discovered) == 1
    assert discovered[0] == DEFAULT_LANGUAGE


def test_malformed_and_incomplete_language_packages(tmp_path: Path) -> None:
    """Invalid JSON, missing fields, or empty files are ignored gracefully."""
    lang_root = tmp_path / "languages"
    lang_root.mkdir()

    # 1. Subdirectory with no language.json
    (lang_root / "empty_subdir").mkdir()

    # 2. Corrupt JSON syntax
    bad_json_dir = lang_root / "corrupt"
    bad_json_dir.mkdir()
    (bad_json_dir / "language.json").write_text("{invalid json", encoding="utf-8")

    # 3. Not a JSON object (array instead)
    array_dir = lang_root / "array"
    array_dir.mkdir()
    (array_dir / "language.json").write_text("[]", encoding="utf-8")

    # 4. Missing required 'code' field
    missing_code_dir = lang_root / "no_code"
    missing_code_dir.mkdir()
    (missing_code_dir / "language.json").write_text(
        json.dumps({"name": "No Code", "native_name": "No Code"}),
        encoding="utf-8",
    )

    # 5. One valid language
    valid_dir = lang_root / "es"
    valid_dir.mkdir()
    (valid_dir / "language.json").write_text(
        json.dumps({"code": "es", "name": "Spanish", "native_name": "Español"}),
        encoding="utf-8",
    )

    service = LanguageService(languages_dir=lang_root)
    discovered = service.discover_languages()

    assert len(discovered) == 1
    assert discovered[0].code == "es"
    assert discovered[0].name == "Spanish"


def test_resolve_effective_language_saved_exists() -> None:
    """When saved language exists in available list, it is used."""
    langs = [
        LanguageInfo(code="ar", name="Arabic", native_name="العربية"),
        LanguageInfo(code="en", name="English", native_name="English"),
    ]
    service = LanguageService()
    resolved = service.resolve_effective_language("ar", langs)
    assert resolved.code == "ar"


def test_resolve_effective_language_saved_no_longer_exists_fallback_to_english() -> None:
    """When saved language is missing, falls back to English if English is available."""
    langs = [
        LanguageInfo(code="ar", name="Arabic", native_name="العربية"),
        LanguageInfo(code="en", name="English", native_name="English"),
    ]
    service = LanguageService()
    resolved = service.resolve_effective_language("fr", langs)
    assert resolved.code == "en"


def test_resolve_effective_language_no_english_falls_back_to_first_available() -> None:
    """When saved language and English are missing, falls back to first available language."""
    langs = [
        LanguageInfo(code="ar", name="Arabic", native_name="العربية"),
        LanguageInfo(code="de", name="German", native_name="Deutsch"),
    ]
    service = LanguageService()
    resolved = service.resolve_effective_language("fr", langs)
    assert resolved.code == "ar"


def test_resolve_effective_language_empty_available_falls_back_to_builtin() -> None:
    """When available languages list is empty, returns built-in DEFAULT_LANGUAGE."""
    service = LanguageService()
    resolved = service.resolve_effective_language("nonexistent", [])
    assert resolved == DEFAULT_LANGUAGE
