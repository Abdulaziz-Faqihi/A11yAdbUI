"""Unit tests validating the canonical translation template (POT) and language PO files."""

from __future__ import annotations

import ast
import re
from pathlib import Path

from a11yadbui.localization import load_po_file

PLACEHOLDER_REGEX = re.compile(r"\{([a-zA-Z0-9_]+(?::[0-9a-zA-Z_.]+)?)\}|(%[sd])")


def _extract_placeholders(text: str) -> set[str]:
    """Extract all formatting placeholders from a string."""
    matches = PLACEHOLDER_REGEX.findall(text)
    placeholders = set()
    for m in matches:
        if m[0]:
            base_key = m[0].split(":")[0]
            placeholders.add(base_key)
        elif m[1]:
            placeholders.add(m[1])
    return placeholders


def _parse_pot_msgids(pot_path: Path) -> set[str]:
    """Extract all msgid entries from a POT file."""
    msgids: set[str] = set()
    content = pot_path.read_text(encoding="utf-8")
    current_msgid: list[str] = []
    in_msgid = False

    for line in content.splitlines():
        line = line.strip()
        if line.startswith('msgid "'):
            in_msgid = True
            val = line[7:-1].replace('\\"', '"').replace("\\\\", "\\").replace("\\n", "\n")
            current_msgid = [val] if val else []
        elif in_msgid and line.startswith('"') and line.endswith('"'):
            val = line[1:-1].replace('\\"', '"').replace("\\\\", "\\").replace("\\n", "\n")
            current_msgid.append(val)
        elif line.startswith("msgstr"):
            if in_msgid and current_msgid:
                full_id = "".join(current_msgid)
                if full_id:  # skip header
                    msgids.add(full_id)
            in_msgid = False
            current_msgid = []
        elif not line:
            in_msgid = False

    return msgids


def test_pot_file_exists_and_has_valid_headers() -> None:
    """Verify languages/a11yadbui.pot exists and contains valid gettext headers."""
    repo_root = Path(__file__).resolve().parents[2]
    pot_path = repo_root / "languages" / "a11yadbui.pot"

    assert pot_path.is_file(), "languages/a11yadbui.pot must exist"
    content = pot_path.read_text(encoding="utf-8")

    assert "Project-Id-Version: A11yAdbUI" in content
    assert "Content-Type: text/plain; charset=UTF-8" in content
    assert 'msgid "A&bout"' in content
    assert 'msgid "&Devices"' in content
    assert 'msgid "&Apps"' in content
    assert 'msgid "&Shell"' in content
    assert 'msgid "&Logcat"' in content
    assert 'msgid "S&creen"' in content
    assert 'msgid "S&ettings"' in content
    assert 'msgid "Application Information"' in content
    assert 'msgid "ADB Information"' in content
    assert 'msgid "Co&py Application Information"' in content
    assert 'msgid "Cop&y ADB Information"' in content


def test_all_pot_entries_translated_in_po_files() -> None:
    """Verify that every single msgid in POT has a non-empty translation in en and ar PO files."""
    repo_root = Path(__file__).resolve().parents[2]
    pot_path = repo_root / "languages" / "a11yadbui.pot"
    en_po_path = repo_root / "languages" / "en" / "a11yadbui.po"
    ar_po_path = repo_root / "languages" / "ar" / "a11yadbui.po"

    pot_msgids = _parse_pot_msgids(pot_path)
    assert len(pot_msgids) > 100, f"Expected >100 entries in POT, found {len(pot_msgids)}"

    en_catalog = load_po_file(en_po_path)
    ar_catalog = load_po_file(ar_po_path)

    for msgid in pot_msgids:
        assert msgid in en_catalog, f"Missing English translation for: {msgid!r}"
        assert en_catalog[msgid].strip() != "", f"Empty English translation for: {msgid!r}"
        assert msgid in ar_catalog, f"Missing Arabic translation for: {msgid!r}"
        assert ar_catalog[msgid].strip() != "", f"Empty Arabic translation for: {msgid!r}"


def test_placeholder_consistency_in_all_translations() -> None:
    """Verify all formatting placeholders ({param}, %s, %d) match between msgid and msgstr."""
    repo_root = Path(__file__).resolve().parents[2]
    en_po_path = repo_root / "languages" / "en" / "a11yadbui.po"
    ar_po_path = repo_root / "languages" / "ar" / "a11yadbui.po"

    en_catalog = load_po_file(en_po_path)
    ar_catalog = load_po_file(ar_po_path)

    for msgid, msgstr in en_catalog.items():
        id_ph = _extract_placeholders(msgid)
        str_ph = _extract_placeholders(msgstr)
        assert id_ph == str_ph, f"English placeholder mismatch in {msgid!r}: {id_ph} != {str_ph}"

    for msgid, msgstr in ar_catalog.items():
        id_ph = _extract_placeholders(msgid)
        str_ph = _extract_placeholders(msgstr)
        assert id_ph == str_ph, f"Arabic placeholder mismatch in {msgid!r}: {id_ph} != {str_ph}"


def test_all_source_gettext_calls_present_in_pot() -> None:
    """Verify that all _() and gettext() string literals in src/ are present in the POT template."""
    repo_root = Path(__file__).resolve().parents[2]
    src_dir = repo_root / "src"
    pot_path = repo_root / "languages" / "a11yadbui.pot"

    pot_msgids = _parse_pot_msgids(pot_path)

    for p in src_dir.rglob("*.py"):
        content = p.read_text(encoding="utf-8")
        tree = ast.parse(content, filename=str(p))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                func = node.func
                is_gettext = False
                if isinstance(func, ast.Name) and func.id in ("_", "gettext"):
                    is_gettext = True
                elif isinstance(func, ast.Attribute) and func.attr in ("_", "gettext"):
                    is_gettext = True

                if (
                    is_gettext
                    and node.args
                    and isinstance(node.args[0], ast.Constant)
                    and isinstance(node.args[0].value, str)
                ):
                    val = node.args[0].value
                    assert val in pot_msgids, (
                        f"String literal '{val}' in {p.name}:{node.lineno} "
                        f"is missing from {pot_path.name}"
                    )


def test_all_source_ngettext_calls_present_in_pot_with_plural() -> None:
    """ngettext() literals must be extracted as plural entries (msgid + msgid_plural)."""
    repo_root = Path(__file__).resolve().parents[2]
    pot_content = (repo_root / "languages" / "a11yadbui.pot").read_text(encoding="utf-8")

    found = 0
    for p in (repo_root / "src").rglob("*.py"):
        tree = ast.parse(p.read_text(encoding="utf-8"), filename=str(p))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            name = func.id if isinstance(func, ast.Name) else getattr(func, "attr", None)
            if name != "ngettext" or len(node.args) < 2:
                continue
            singular, plural = node.args[0], node.args[1]
            if not (
                isinstance(singular, ast.Constant)
                and isinstance(plural, ast.Constant)
                and isinstance(singular.value, str)
                and isinstance(plural.value, str)
            ):
                continue
            found += 1
            assert f'msgid "{singular.value}"\nmsgid_plural "{plural.value}"' in pot_content, (
                f"Plural entry for {singular.value!r} missing from POT ({p.name}:{node.lineno})"
            )
    assert found > 0
