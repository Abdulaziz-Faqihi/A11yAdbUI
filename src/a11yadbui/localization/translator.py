"""GNU gettext-compatible PO file parser and runtime translator."""

from __future__ import annotations

import logging
import re
import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

logger = logging.getLogger(__name__)

CONTEXT_SEPARATOR = "\x04"
"""Separator placed between a message context and its msgid in catalog keys (as in gettext)."""

PluralRule = Callable[[int], int]


def _unescape_po_string(raw: str) -> str:
    """Unescape standard PO string escape sequences without altering unicode characters."""
    result: list[str] = []
    i = 0
    n = len(raw)
    while i < n:
        if raw[i] == "\\" and i + 1 < n:
            c = raw[i + 1]
            if c == "n":
                result.append("\n")
                i += 2
            elif c == "t":
                result.append("\t")
                i += 2
            elif c == "r":
                result.append("\r")
                i += 2
            elif c == '"':
                result.append('"')
                i += 2
            elif c == "\\":
                result.append("\\")
                i += 2
            else:
                result.append(raw[i : i + 2])
                i += 2
        else:
            result.append(raw[i])
            i += 1
    return "".join(result)


# --- Plural forms -------------------------------------------------------------------------


def _plural_english(n: int) -> int:
    return 0 if n == 1 else 1


def _plural_french(n: int) -> int:
    return 0 if n <= 1 else 1


def _plural_single_form(n: int) -> int:
    return 0


def _plural_arabic(n: int) -> int:
    if n == 0:
        return 0
    if n == 1:
        return 1
    if n == 2:
        return 2
    if 3 <= n % 100 <= 10:
        return 3
    if n % 100 >= 11:
        return 4
    return 5


# Known ``Plural-Forms`` expressions (whitespace and parentheses stripped) mapped to
# equivalent Python implementations. Plural expressions are never evaluated dynamically.
_KNOWN_PLURAL_EXPRESSIONS: dict[str, PluralRule] = {
    "n!=1": _plural_english,
    "n>1": _plural_french,
    "0": _plural_single_form,
    "n==0?0:n==1?1:n==2?2:n%100>=3&&n%100<=10?3:n%100>=11?4:5": _plural_arabic,
}

# Built-in rules used when a catalog has no usable ``Plural-Forms`` header.
_LANGUAGE_PLURAL_RULES: dict[str, PluralRule] = {
    "en": _plural_english,
    "ar": _plural_arabic,
    "fr": _plural_french,
}


def parse_plural_forms(header_value: str) -> PluralRule | None:
    """Return the plural rule for a known ``Plural-Forms`` header value.

    Only well-known expressions are supported; unknown or malformed values return None.
    """
    match = re.search(r"plural\s*=\s*([^;]+)", header_value)
    if match is None:
        return None
    normalized = re.sub(r"[\s()]", "", match.group(1))
    rule = _KNOWN_PLURAL_EXPRESSIONS.get(normalized)
    if rule is None:
        logger.debug("Unsupported Plural-Forms expression: %s", match.group(1))
    return rule


def plural_rule_for_language(lang_code: str) -> PluralRule:
    """Return the built-in plural rule for a language code, defaulting to the English rule."""
    base = (lang_code or "en").strip().lower().replace("-", "_").split("_")[0]
    return _LANGUAGE_PLURAL_RULES.get(base, _plural_english)


# --- PO parsing ---------------------------------------------------------------------------


@dataclass
class PoCatalog:
    """Parsed contents of a PO file."""

    messages: dict[str, str] = field(default_factory=dict)
    """Translations keyed by msgid, or by ``context + CONTEXT_SEPARATOR + msgid``."""

    plurals: dict[str, list[str]] = field(default_factory=dict)
    """Plural translations (``msgstr[n]``) keyed like ``messages`` by the singular msgid."""

    headers: dict[str, str] = field(default_factory=dict)
    """Header fields from the entry with an empty msgid."""


@dataclass
class _PoEntry:
    fuzzy: bool = False
    context: list[str] | None = None
    msgid: list[str] | None = None
    msgid_plural: list[str] | None = None
    msgstr: list[str] = field(default_factory=list)
    msgstr_plural: dict[int, list[str]] = field(default_factory=dict)

    @property
    def is_empty(self) -> bool:
        return self.context is None and self.msgid is None


_PLURAL_MSGSTR_RE = re.compile(r'^msgstr\[(\d+)\]\s*"(.*)"$')


def _parse_headers(raw_header: str) -> dict[str, str]:
    headers: dict[str, str] = {}
    for header_line in raw_header.split("\n"):
        name, sep, value = header_line.partition(":")
        if sep and name.strip():
            headers[name.strip()] = value.strip()
    return headers


def _store_entry(catalog: PoCatalog, entry: _PoEntry, include_fuzzy: bool) -> None:
    msgid = "".join(entry.msgid or [])
    if not msgid and entry.context is None:
        catalog.headers.update(_parse_headers("".join(entry.msgstr)))
        return
    if not msgid or (entry.fuzzy and not include_fuzzy):
        return

    key = msgid if entry.context is None else f"{''.join(entry.context)}{CONTEXT_SEPARATOR}{msgid}"
    if entry.msgid_plural is not None:
        count = max(entry.msgstr_plural, default=-1) + 1
        forms = ["".join(entry.msgstr_plural.get(i, [])) for i in range(count)]
        if any(form.strip() for form in forms):
            catalog.plurals[key] = forms
            if forms[0]:
                catalog.messages[key] = forms[0]
        return

    translated = "".join(entry.msgstr)
    if translated:
        catalog.messages[key] = translated


def load_po_catalog(file_path: Path, *, include_fuzzy: bool = False) -> PoCatalog:
    """Parse a GNU gettext .po file including contexts, plural forms, and header fields.

    Entries flagged ``#, fuzzy`` are skipped unless ``include_fuzzy`` is True, matching
    gettext's runtime behavior. Empty translations are ignored.
    """
    catalog = PoCatalog()
    if not file_path.is_file():
        return catalog

    try:
        content = file_path.read_text(encoding="utf-8")
    except OSError as e:
        logger.warning("Failed to read PO translation file '%s': %s", file_path, e)
        return catalog

    entry = _PoEntry()
    target: list[str] | None = None
    pending_fuzzy = False

    def start_entry() -> None:
        nonlocal entry, target, pending_fuzzy
        if not entry.is_empty:
            _store_entry(catalog, entry, include_fuzzy)
        entry = _PoEntry(fuzzy=pending_fuzzy)
        pending_fuzzy = False
        target = None

    for raw_line in content.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("#"):
            if line.startswith("#,") and "fuzzy" in {f.strip() for f in line[2:].split(",")}:
                pending_fuzzy = True
            continue

        plural_match = _PLURAL_MSGSTR_RE.match(line)
        if line.startswith('msgctxt "') and line.endswith('"'):
            start_entry()
            entry.context = [_unescape_po_string(line[9:-1])]
            target = entry.context
        elif line.startswith('msgid "') and line.endswith('"'):
            if entry.msgid is not None or entry.context is None:
                start_entry()
            entry.msgid = [_unescape_po_string(line[7:-1])]
            target = entry.msgid
        elif line.startswith('msgid_plural "') and line.endswith('"'):
            entry.msgid_plural = [_unescape_po_string(line[14:-1])]
            target = entry.msgid_plural
        elif line.startswith('msgstr "') and line.endswith('"'):
            entry.msgstr = [_unescape_po_string(line[8:-1])]
            target = entry.msgstr
        elif plural_match is not None:
            form = [_unescape_po_string(plural_match.group(2))]
            entry.msgstr_plural[int(plural_match.group(1))] = form
            target = form
        elif line.startswith('"') and line.endswith('"') and target is not None:
            target.append(_unescape_po_string(line[1:-1]))

    start_entry()
    return catalog


def load_po_file(file_path: Path, *, include_fuzzy: bool = False) -> dict[str, str]:
    """Parse a GNU gettext .po file and return a dictionary mapping msgid to msgstr.

    Context entries are keyed as ``context + "\\x04" + msgid`` and plural entries map
    their singular msgid to ``msgstr[0]``. Use ``load_po_catalog`` for full plural data.
    """
    return load_po_catalog(file_path, include_fuzzy=include_fuzzy).messages


class Translator:
    """Thread-safe translation manager for runtime string localization."""

    def __init__(self, languages_dir: Path | None = None) -> None:
        self._languages_dir = languages_dir
        self._current_language = "en"
        self._catalog: dict[str, str] = {}
        self._plurals: dict[str, list[str]] = {}
        self._plural_rule: PluralRule = _plural_english
        self._lock = threading.RLock()

    def set_languages_directory(self, languages_dir: Path | None) -> None:
        """Set or update the base directory containing language packages."""
        with self._lock:
            self._languages_dir = languages_dir

    def get_current_language(self) -> str:
        """Return the active language code."""
        with self._lock:
            return self._current_language

    def set_language(self, lang_code: str, languages_dir: Path | None = None) -> None:
        """Load and activate translations for the specified language code."""
        with self._lock:
            if languages_dir is not None:
                self._languages_dir = languages_dir

            normalized = (lang_code or "en").strip().lower()
            self._current_language = normalized
            self._catalog = {}
            self._plurals = {}
            self._plural_rule = plural_rule_for_language(normalized)

            if normalized == "en":
                # English is the default source language; no translation mapping needed
                return

            if self._languages_dir is None:
                return

            po_path = self._languages_dir / normalized / "a11yadbui.po"
            if not po_path.is_file():
                # Check for alternative messages.po filename
                alt_path = self._languages_dir / normalized / "messages.po"
                if alt_path.is_file():
                    po_path = alt_path

            if not po_path.is_file():
                logger.debug("No PO file found at '%s' for language '%s'", po_path, normalized)
                return

            catalog = load_po_catalog(po_path)
            self._catalog = catalog.messages
            self._plurals = catalog.plurals
            header_rule = parse_plural_forms(catalog.headers.get("Plural-Forms", ""))
            if header_rule is not None:
                self._plural_rule = header_rule

    def gettext(self, message: str) -> str:
        """Look up translation for message string. Falls back to original message if missing."""
        if not message:
            return ""
        with self._lock:
            translated = self._catalog.get(message)
            if translated and translated.strip():
                return translated
            return message

    def ngettext(self, singular: str, plural: str, n: int) -> str:
        """Translate a message with plural forms using the active language's plural rule."""
        with self._lock:
            forms = self._plurals.get(singular)
            if forms:
                index = self._plural_rule(n)
                if 0 <= index < len(forms) and forms[index].strip():
                    return forms[index]
        return singular if n == 1 else plural

    def pgettext(self, context: str, message: str) -> str:
        """Translate message with context discriminator (falls back to the untranslated text)."""
        key = f"{context}{CONTEXT_SEPARATOR}{message}"
        with self._lock:
            translated = self._catalog.get(key)
            if translated and translated.strip():
                return translated
            return message
