"""GNU gettext-compatible PO file parser and runtime translator."""

from __future__ import annotations

import logging
import threading
from pathlib import Path

logger = logging.getLogger(__name__)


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


def load_po_file(file_path: Path) -> dict[str, str]:
    """Parse a GNU gettext .po file and return a dictionary mapping msgid to msgstr.

    Handles multi-line strings, comments, and standard escape sequences safely.
    """
    if not file_path.is_file():
        return {}

    translations: dict[str, str] = {}
    try:
        content = file_path.read_text(encoding="utf-8")
    except OSError as e:
        logger.warning("Failed to read PO translation file '%s': %s", file_path, e)
        return {}

    lines = content.splitlines()
    current_msgid: list[str] = []
    current_msgstr: list[str] = []
    in_msgid = False
    in_msgstr = False

    def flush_entry() -> None:
        nonlocal current_msgid, current_msgstr, in_msgid, in_msgstr
        if current_msgid is not None:
            full_id = "".join(current_msgid)
            full_str = "".join(current_msgstr)
            # Ignore empty msgid (PO header block)
            if full_id and full_str:
                translations[full_id] = full_str
        current_msgid = []
        current_msgstr = []
        in_msgid = False
        in_msgstr = False

    for raw_line in lines:
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue

        if line.startswith('msgid "') and line.endswith('"'):
            flush_entry()
            in_msgid = True
            in_msgstr = False
            extracted = line[7:-1]
            current_msgid.append(_unescape_po_string(extracted))
        elif line.startswith('msgstr "') and line.endswith('"'):
            in_msgid = False
            in_msgstr = True
            extracted = line[8:-1]
            current_msgstr.append(_unescape_po_string(extracted))
        elif line.startswith('"') and line.endswith('"'):
            extracted = line[1:-1]
            unescaped = _unescape_po_string(extracted)
            if in_msgid:
                current_msgid.append(unescaped)
            elif in_msgstr:
                current_msgstr.append(unescaped)

    flush_entry()
    return translations


class Translator:
    """Thread-safe translation manager for runtime string localization."""

    def __init__(self, languages_dir: Path | None = None) -> None:
        self._languages_dir = languages_dir
        self._current_language = "en"
        self._catalog: dict[str, str] = {}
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

            if po_path.is_file():
                self._catalog = load_po_file(po_path)
            else:
                logger.debug("No PO file found at '%s' for language '%s'", po_path, normalized)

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
        """Translate plural forms (standard fallback based on count)."""
        target = singular if n == 1 else plural
        return self.gettext(target)

    def pgettext(self, context: str, message: str) -> str:
        """Translate message with context discriminator."""
        # Key format in gettext for context is "context\x04message"
        key = f"{context}\x04{message}"
        with self._lock:
            translated = self._catalog.get(key)
            if translated and translated.strip():
                return translated
            return self.gettext(message)
