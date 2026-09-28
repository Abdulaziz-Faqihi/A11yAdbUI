"""Unit tests validating the canonical translation template (POT) and language PO files."""

from __future__ import annotations

from pathlib import Path

from a11yadbui.localization import load_po_file


def test_pot_file_exists_and_has_valid_headers() -> None:
    """Verify languages/a11yadbui.pot exists and contains valid gettext headers."""
    repo_root = Path(__file__).resolve().parents[2]
    pot_path = repo_root / "languages" / "a11yadbui.pot"

    assert pot_path.is_file(), "languages/a11yadbui.pot must exist"
    content = pot_path.read_text(encoding="utf-8")

    assert "Project-Id-Version: A11yAdbUI" in content
    assert "Content-Type: text/plain; charset=UTF-8" in content
    assert 'msgid "&About"' in content
    assert 'msgid "&Devices"' in content
    assert 'msgid "&Apps"' in content
    assert 'msgid "&Shell"' in content
    assert 'msgid "&Logcat"' in content
    assert 'msgid "S&creen"' in content
    assert 'msgid "S&ettings"' in content
    assert 'msgid "Application Information"' in content
    assert 'msgid "ADB Information"' in content
    assert 'msgid "&Copy Application Information"' in content
    assert 'msgid "Copy &ADB Information"' in content


def test_po_files_match_pot_entries() -> None:
    """Verify en and ar PO files contain translations for all main template entries."""
    repo_root = Path(__file__).resolve().parents[2]
    pot_path = repo_root / "languages" / "a11yadbui.pot"
    en_po_path = repo_root / "languages" / "en" / "a11yadbui.po"
    ar_po_path = repo_root / "languages" / "ar" / "a11yadbui.po"

    assert pot_path.is_file(), "languages/a11yadbui.pot must exist"
    assert en_po_path.is_file(), "languages/en/a11yadbui.po must exist"
    assert ar_po_path.is_file(), "languages/ar/a11yadbui.po must exist"

    en_catalog = load_po_file(en_po_path)
    ar_catalog = load_po_file(ar_po_path)

    # Core navigation keys
    core_keys = [
        "&Devices",
        "&Apps",
        "&Shell",
        "&Logcat",
        "S&creen",
        "S&ettings",
        "&About",
        "Application Information",
        "ADB Information",
        "&Copy Application Information",
        "Copy &ADB Information",
        "Create a desktop shortcut",
        "Create a Start Menu folder",
    ]

    for key in core_keys:
        assert key in en_catalog, f"Key '{key}' missing from English PO file"
        assert key in ar_catalog, f"Key '{key}' missing from Arabic PO file"
        assert ar_catalog[key].strip() != "", f"Arabic translation for '{key}' cannot be empty"
