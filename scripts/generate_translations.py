#!/usr/bin/env python3
"""Lightweight gettext extraction and PO catalog synchronization script for A11yAdbUI.

Follows standard GNU gettext workflow:
1. Extracts all translatable strings (_("..."), gettext("...")) from src/ and installer.
2. Generates/updates languages/a11yadbui.pot (template).
3. Merges new strings into existing languages/<lang>/a11yadbui.po catalogs without
   overwriting existing translations.
4. Validates placeholder consistency (e.g. {serial}, %s) for all translated strings.
"""

from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
LANG_DIR = REPO_ROOT / "languages"

# Ensure src is on sys.path to import project translation utilities
sys.path.insert(0, str(SRC_DIR))
from a11yadbui.localization.translator import load_po_file  # noqa: E402

PLACEHOLDER_REGEX = re.compile(r"\{([a-zA-Z0-9_]+(?::[0-9a-zA-Z_.]+)?)\}|(%[sd])")

INSTALLER_MESSAGES = [
    "Create a desktop shortcut",
    "Create a Start Menu folder",
    "Open Application Directory",
    "Launch A11yAdbUI",
    "Visit A11yAdbUI website",
    "Remove A11yAdbUI settings and user data",
    "Are you sure you want to completely remove A11yAdbUI and all of its components?",
]


def extract_placeholders(text: str) -> set[str]:
    """Extract formatting placeholders (e.g. {count}, {time:.2f}, %s) from a string."""
    matches = PLACEHOLDER_REGEX.findall(text)
    placeholders: set[str] = set()
    for m in matches:
        if m[0]:
            base_key = m[0].split(":")[0]
            placeholders.add(base_key)
        elif m[1]:
            placeholders.add(m[1])
    return placeholders


def escape_str(s: str) -> str:
    """Escape string content for PO/POT file formatting."""
    return s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def format_po_entry(
    msgid: str,
    msgstr: str = "",
    references: list[str] | None = None,
    comments: list[str] | None = None,
) -> str:
    """Format a single gettext PO/POT entry with references and multi-line escaping."""
    lines: list[str] = []

    if comments:
        for c in comments:
            lines.append(f"# {c}")

    if references:
        lines.append("#: " + " ".join(references))

    if "\n" in msgid:
        lines.append('msgid ""')
        parts = msgid.split("\n")
        for i, part in enumerate(parts):
            suffix = "\\n" if i < len(parts) - 1 else ""
            lines.append(f'"{escape_str(part)}{suffix}"')
    else:
        lines.append(f'msgid "{escape_str(msgid)}"')

    if "\n" in msgstr:
        lines.append('msgstr ""')
        parts = msgstr.split("\n")
        for i, part in enumerate(parts):
            suffix = "\\n" if i < len(parts) - 1 else ""
            lines.append(f'"{escape_str(part)}{suffix}"')
    else:
        lines.append(f'msgstr "{escape_str(msgstr)}"')

    return "\n".join(lines)


def extract_strings_from_code() -> dict[str, list[str]]:
    """Scan all Python files in src/ using AST and extract _(...) string calls."""
    all_strings: dict[str, list[str]] = {}

    for py_file in sorted(SRC_DIR.rglob("*.py")):
        try:
            content = py_file.read_text(encoding="utf-8")
            tree = ast.parse(content, filename=str(py_file))
        except (SyntaxError, UnicodeDecodeError) as err:
            print(f"[WARNING] Failed to parse {py_file}: {err}")
            continue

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
                    rel_path = py_file.relative_to(REPO_ROOT).as_posix()
                    all_strings.setdefault(val, []).append(f"{rel_path}:{node.lineno}")

    # Include installer strings
    for s in INSTALLER_MESSAGES:
        all_strings.setdefault(s, ["installer/A11yAdbUI.iss:1"])

    return all_strings


def update_pot_file(pot_path: Path, strings: dict[str, list[str]]) -> None:
    """Generate the template languages/a11yadbui.pot file."""
    lines: list[str] = [
        "# A11yAdbUI Translation Template",
        "# Copyright (C) 2026 tecwindow & A11yAdbUI Contributors",
        "# This file is distributed under the GNU GPLv3 license.",
        'msgid ""',
        'msgstr ""',
        '"Project-Id-Version: A11yAdbUI 1.0.0\\n"',
        '"Report-Msgid-Bugs-To: https://github.com/MesterPerfect/A11yAdbUI/issues\\n"',
        '"MIME-Version: 1.0\\n"',
        '"Content-Type: text/plain; charset=UTF-8\\n"',
        '"Content-Transfer-Encoding: 8bit\\n"',
        "",
    ]

    for msgid, refs in sorted(strings.items()):
        lines.append(format_po_entry(msgid=msgid, msgstr="", references=refs))
        lines.append("")

    pot_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Updated POT template: {pot_path.name} ({len(strings)} entries)")


def sync_po_file(
    po_path: Path,
    lang_code: str,
    lang_name: str,
    strings: dict[str, list[str]],
) -> None:
    """Merge newly extracted strings into an existing PO file, preserving translations."""
    existing_translations: dict[str, str] = {}
    if po_path.is_file():
        existing_translations = load_po_file(po_path)

    translated_count = 0
    untranslated_count = 0

    lines: list[str] = [
        f"# A11yAdbUI {lang_name} Translation Catalog",
        "# Copyright (C) 2026 tecwindow & A11yAdbUI Contributors",
        "# This file is distributed under the GNU GPLv3 license.",
        'msgid ""',
        'msgstr ""',
        '"Project-Id-Version: A11yAdbUI 1.0.0\\n"',
        '"Report-Msgid-Bugs-To: https://github.com/MesterPerfect/A11yAdbUI/issues\\n"',
        f'"Language: {lang_code}\\n"',
        '"MIME-Version: 1.0\\n"',
        '"Content-Type: text/plain; charset=UTF-8\\n"',
        '"Content-Transfer-Encoding: 8bit\\n"',
        "",
    ]

    for msgid, refs in sorted(strings.items()):
        if lang_code == "en":
            msgstr = msgid
            translated_count += 1
        else:
            msgstr = existing_translations.get(msgid, "")
            if msgstr:
                translated_count += 1
                # Validate placeholder consistency
                id_ph = extract_placeholders(msgid)
                str_ph = extract_placeholders(msgstr)
                if id_ph != str_ph:
                    print(
                        f"[ERROR] [{lang_code}] Placeholder mismatch for {msgid!r}:\n"
                        f"  Expected: {id_ph}\n"
                        f"  Got:      {str_ph}"
                    )
                    sys.exit(1)
            else:
                untranslated_count += 1

        lines.append(format_po_entry(msgid=msgid, msgstr=msgstr, references=refs))
        lines.append("")

    po_path.parent.mkdir(parents=True, exist_ok=True)
    po_path.write_text("\n".join(lines), encoding="utf-8")

    pct = (translated_count / len(strings) * 100) if strings else 100.0
    status = f"{translated_count}/{len(strings)} ({pct:.1f}%)"
    if untranslated_count > 0:
        status += f" - {untranslated_count} untranslated"
    print(f"Synced [{lang_code}] catalog: {po_path.relative_to(REPO_ROOT)} [{status}]")


def main() -> None:
    """Extract code strings and synchronize all language catalogs."""
    print("Extracting strings from source files...")
    strings = extract_strings_from_code()
    print(f"Total unique strings extracted: {len(strings)}")

    pot_path = LANG_DIR / "a11yadbui.pot"
    update_pot_file(pot_path, strings)

    # Sync English catalog
    sync_po_file(LANG_DIR / "en" / "a11yadbui.po", "en", "English", strings)

    # Sync all other language catalogs found in languages/
    for lang_subdir in sorted(LANG_DIR.iterdir()):
        if lang_subdir.is_dir() and lang_subdir.name != "en":
            lang_code = lang_subdir.name
            po_file = lang_subdir / "a11yadbui.po"
            lang_name = "Arabic" if lang_code == "ar" else lang_code.capitalize()
            sync_po_file(po_file, lang_code, lang_name, strings)


if __name__ == "__main__":
    main()
