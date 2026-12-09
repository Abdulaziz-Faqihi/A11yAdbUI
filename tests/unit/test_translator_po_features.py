"""Unit tests for PO contexts, plural forms, and fuzzy handling in the translator."""

from __future__ import annotations

from pathlib import Path

import pytest

from a11yadbui.localization.translator import (
    Translator,
    load_po_catalog,
    load_po_file,
    parse_plural_forms,
    plural_rule_for_language,
)

ARABIC_PLURAL_HEADER = (
    "nplurals=6; plural=(n==0 ? 0 : n==1 ? 1 : n==2 ? 2 : "
    "n%100>=3 && n%100<=10 ? 3 : n%100>=11 ? 4 : 5);"
)

AR_PO = f"""# Arabic test catalog
msgid ""
msgstr ""
"Content-Type: text/plain; charset=UTF-8\\n"
"Plural-Forms: {ARABIC_PLURAL_HEADER}\\n"

msgid "Ready"
msgstr "جاهز"

msgctxt "button"
msgid "Open"
msgstr "افتح"

msgctxt "menu"
msgid "Open"
msgstr "فتح القائمة"

#, fuzzy
msgid "Fuzzy entry"
msgstr "ترجمة غير مؤكدة"

#, python-format, fuzzy
msgctxt "status"
msgid "Fuzzy with context"
msgstr "غير مؤكد"

msgid "{{count}} device"
msgid_plural "{{count}} devices"
msgstr[0] "لا أجهزة"
msgstr[1] "جهاز واحد"
msgstr[2] "جهازان"
msgstr[3] "{{count}} أجهزة"
msgstr[4] "{{count}} جهازًا"
msgstr[5] "{{count}} جهاز"

msgid "After plural"
msgstr "بعد الجمع"
"""


@pytest.fixture
def ar_translator(tmp_path: Path) -> Translator:
    ar_dir = tmp_path / "ar"
    ar_dir.mkdir()
    (ar_dir / "a11yadbui.po").write_text(AR_PO, encoding="utf-8")
    translator = Translator(languages_dir=tmp_path)
    translator.set_language("ar")
    return translator


def test_catalog_parses_contexts_plurals_headers_and_skips_fuzzy(tmp_path: Path) -> None:
    po = tmp_path / "ar.po"
    po.write_text(AR_PO, encoding="utf-8")

    catalog = load_po_catalog(po)

    assert catalog.messages["Ready"] == "جاهز"
    assert catalog.messages["button\x04Open"] == "افتح"
    assert catalog.messages["menu\x04Open"] == "فتح القائمة"
    assert "Open" not in catalog.messages
    assert "Fuzzy entry" not in catalog.messages
    assert "status\x04Fuzzy with context" not in catalog.messages
    assert len(catalog.plurals["{count} device"]) == 6
    assert catalog.messages["After plural"] == "بعد الجمع"
    assert "nplurals=6" in catalog.headers["Plural-Forms"]


def test_fuzzy_entries_can_be_included_explicitly(tmp_path: Path) -> None:
    po = tmp_path / "ar.po"
    po.write_text(AR_PO, encoding="utf-8")

    assert load_po_file(po, include_fuzzy=True)["Fuzzy entry"] == "ترجمة غير مؤكدة"
    assert "Fuzzy entry" not in load_po_file(po)


def test_pgettext_uses_context_key(ar_translator: Translator) -> None:
    assert ar_translator.pgettext("button", "Open") == "افتح"
    assert ar_translator.pgettext("menu", "Open") == "فتح القائمة"
    assert ar_translator.pgettext("unknown", "Open") == "Open"
    assert ar_translator.gettext("Open") == "Open"


def test_fuzzy_entries_are_not_used_at_runtime(ar_translator: Translator) -> None:
    assert ar_translator.gettext("Fuzzy entry") == "Fuzzy entry"


@pytest.mark.parametrize(
    ("n", "expected"),
    [
        (0, "لا أجهزة"),
        (1, "جهاز واحد"),
        (2, "جهازان"),
        (3, "{count} أجهزة"),
        (10, "{count} أجهزة"),
        (11, "{count} جهازًا"),
        (99, "{count} جهازًا"),
        (100, "{count} جهاز"),
        (102, "{count} جهاز"),
        (103, "{count} أجهزة"),
    ],
)
def test_arabic_plural_selection(ar_translator: Translator, n: int, expected: str) -> None:
    assert ar_translator.ngettext("{count} device", "{count} devices", n) == expected


def test_ngettext_falls_back_to_english_rule_when_untranslated(
    ar_translator: Translator,
) -> None:
    assert ar_translator.ngettext("{n} file", "{n} files", 1) == "{n} file"
    assert ar_translator.ngettext("{n} file", "{n} files", 0) == "{n} files"
    assert ar_translator.ngettext("{n} file", "{n} files", 2) == "{n} files"


def test_arabic_rule_used_without_plural_forms_header(tmp_path: Path) -> None:
    ar_dir = tmp_path / "ar"
    ar_dir.mkdir()
    (ar_dir / "a11yadbui.po").write_text(
        AR_PO.replace(f'"Plural-Forms: {ARABIC_PLURAL_HEADER}\\n"\n', ""), encoding="utf-8"
    )
    translator = Translator(languages_dir=tmp_path)
    translator.set_language("ar")
    assert translator.ngettext("{count} device", "{count} devices", 2) == "جهازان"


def test_parse_plural_forms_known_and_unknown() -> None:
    english = parse_plural_forms("nplurals=2; plural=(n != 1);")
    assert english is not None
    assert [english(n) for n in (0, 1, 2)] == [1, 0, 1]

    arabic = parse_plural_forms(ARABIC_PLURAL_HEADER)
    assert arabic is not None
    assert [arabic(n) for n in (0, 1, 2, 5, 50, 200)] == [0, 1, 2, 3, 4, 5]

    assert parse_plural_forms("nplurals=3; plural=__import__('os');") is None
    assert parse_plural_forms("") is None


def test_plural_rule_for_language_defaults_to_english() -> None:
    assert plural_rule_for_language("ar")(2) == 2
    assert plural_rule_for_language("ar_EG")(0) == 0
    assert plural_rule_for_language("xx")(1) == 0
    assert plural_rule_for_language("xx")(5) == 1
