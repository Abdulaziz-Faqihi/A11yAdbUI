"""Unit tests for runtime localization, PO file loading, and language fallbacks."""

from __future__ import annotations

import json
from pathlib import Path

from a11yadbui.application.services.language_service import LanguageService
from a11yadbui.localization import (
    Translator,
    _,
    get_current_language,
    gettext,
    load_po_file,
    ngettext,
    pgettext,
    set_language,
)


def test_po_file_parsing(tmp_path: Path) -> None:
    """Verify load_po_file correctly parses msgid and msgstr entries including multi-line."""
    po_content = """# Test PO File
msgid ""
msgstr ""
"Project-Id-Version: 0.1.0\\n"
"Content-Type: text/plain; charset=UTF-8\\n"

#: test.py:10
msgid "&Devices"
msgstr "الأ&جهزة"

#: test.py:20
msgid "Multi-line "
"English text"
msgstr "نص عربي "
"متعدد الأسطر"

# Empty translation should be ignored or handled
msgid "Untranslated key"
msgstr ""
"""
    po_file = tmp_path / "test.po"
    po_file.write_text(po_content, encoding="utf-8")

    catalog = load_po_file(po_file)
    assert catalog.get("&Devices") == "الأ&جهزة"
    assert catalog.get("Multi-line English text") == "نص عربي متعدد الأسطر"
    assert "Untranslated key" not in catalog


def test_translator_fallback_to_english_on_missing_key() -> None:
    """Verify Translator returns original msgid when translation is missing or language is en."""
    translator = Translator()
    translator.set_language("en")

    assert translator.gettext("&Devices") == "&Devices"
    assert translator.gettext("Nonexistent String") == "Nonexistent String"


def test_translator_with_arabic_catalog(tmp_path: Path) -> None:
    """Verify Translator resolves Arabic strings when loaded from directory."""
    ar_dir = tmp_path / "ar"
    ar_dir.mkdir()
    (ar_dir / "a11yadbui.po").write_text(
        """msgid ""
msgstr ""
"Content-Type: text/plain; charset=UTF-8\\n"

msgid "&About"
msgstr "&حول"

msgid "Ready"
msgstr "جاهز"
""",
        encoding="utf-8",
    )

    translator = Translator(languages_dir=tmp_path)
    translator.set_language("ar")

    assert translator.get_current_language() == "ar"
    assert translator.gettext("&About") == "&حول"
    assert translator.gettext("Ready") == "جاهز"
    # Fallback for missing key
    assert translator.gettext("Not Translated") == "Not Translated"


def test_translator_dynamic_new_language(tmp_path: Path) -> None:
    """Verify adding a new language (e.g. French) works dynamically."""
    fr_dir = tmp_path / "fr"
    fr_dir.mkdir()
    (fr_dir / "language.json").write_text(
        json.dumps({"code": "fr", "name": "French", "native_name": "Français"}),
        encoding="utf-8",
    )
    (fr_dir / "a11yadbui.po").write_text(
        """msgid ""
msgstr ""
"Content-Type: text/plain; charset=UTF-8\\n"

msgid "&Devices"
msgstr "&Appareils"

msgid "&Settings"
msgstr "&Paramètres"
""",
        encoding="utf-8",
    )

    service = LanguageService(languages_dir=tmp_path)
    discovered = service.discover_languages()
    assert any(lang.code == "fr" for lang in discovered)

    translator = Translator(languages_dir=tmp_path)
    translator.set_language("fr")

    assert translator.gettext("&Devices") == "&Appareils"
    assert translator.gettext("&Settings") == "&Paramètres"


def test_translator_corrupt_po_file_does_not_crash(tmp_path: Path) -> None:
    """Verify malformed PO file does not raise exception and falls back to original text."""
    corrupt_dir = tmp_path / "bad"
    corrupt_dir.mkdir()
    (corrupt_dir / "a11yadbui.po").write_text(
        "random invalid content without msgid", encoding="utf-8"
    )

    translator = Translator(languages_dir=tmp_path)
    translator.set_language("bad")

    assert translator.gettext("Hello") == "Hello"


def test_global_gettext_and_underscore_helpers() -> None:
    """Verify global gettext, _, ngettext, and pgettext functions work as expected."""
    set_language("en")
    assert get_current_language() == "en"
    assert _("&Devices") == "&Devices"
    assert gettext("&Devices") == "&Devices"
    assert ngettext("1 device", "%d devices", 1) == "1 device"
    assert ngettext("1 device", "%d devices", 5) == "%d devices"
    assert pgettext("context", "Message") == "Message"


def test_bundled_arabic_and_english_packages_loadable() -> None:
    """Verify bundled repo languages/ar and languages/en load and translate actual UI strings."""
    repo_root = Path(__file__).resolve().parents[2]
    lang_dir = repo_root / "languages"

    translator = Translator(languages_dir=lang_dir)

    # English check
    translator.set_language("en")
    assert translator.gettext("&Devices") == "&Devices"
    assert translator.gettext("A&bout") == "A&bout"

    # Arabic check: Arabic labels reuse the English mnemonic letter as "(&X)" so the
    # Alt keys stay unique and work with any keyboard layout.
    translator.set_language("ar")
    assert translator.gettext("&Devices") == "الأجهزة (&D)"
    assert translator.gettext("A&bout") == "حول (&B)"
    assert translator.gettext("&Apps") == "التطبيقات (&A)"
    assert translator.gettext("S&ettings") == "الإعدادات (&E)"

    # Arabic plural forms come from the bundled catalog (six forms).
    singular = "{count} device detected. No active device selected."
    plural = "{count} devices detected. No active device selected."
    assert "جهاز واحد" in translator.ngettext(singular, plural, 1)
    assert "جهازين" in translator.ngettext(singular, plural, 2)
    assert "أجهزة" in translator.ngettext(singular, plural, 5)


def test_arabic_mnemonics_match_english_letters() -> None:
    """Every Arabic label must use the same Alt letter as its English source string."""
    import re

    from a11yadbui.localization import load_po_file

    repo_root = Path(__file__).resolve().parents[2]
    catalog = load_po_file(repo_root / "languages" / "ar" / "a11yadbui.po")
    mnemonic = re.compile(r"&([^\s&])")
    for msgid, msgstr in catalog.items():
        source = mnemonic.search(msgid)
        if source is None:
            continue
        found = mnemonic.findall(msgstr)
        assert found == [source.group(1).upper()], (msgid, msgstr)
