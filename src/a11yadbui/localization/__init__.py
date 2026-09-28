"""Localization module supporting gettext translation."""

from __future__ import annotations

from pathlib import Path

from a11yadbui.localization.translator import Translator, load_po_file

_global_translator = Translator()


def get_translator() -> Translator:
    """Return the global Translator instance."""
    return _global_translator


def set_language(lang_code: str, languages_dir: Path | None = None) -> None:
    """Activate the specified language code across the application."""
    _global_translator.set_language(lang_code, languages_dir=languages_dir)


def get_current_language() -> str:
    """Return the active language code."""
    return _global_translator.get_current_language()


def gettext(message: str) -> str:
    """Translate message into current active language, with fallback to English."""
    return _global_translator.gettext(message)


def _(message: str) -> str:
    """Convenience alias for gettext."""
    return _global_translator.gettext(message)


def ngettext(singular: str, plural: str, n: int) -> str:
    """Translate plural message into current active language."""
    return _global_translator.ngettext(singular, plural, n)


def pgettext(context: str, message: str) -> str:
    """Translate message with context into current active language."""
    return _global_translator.pgettext(context, message)


__all__ = [
    "Translator",
    "_",
    "get_current_language",
    "get_translator",
    "gettext",
    "load_po_file",
    "ngettext",
    "pgettext",
    "set_language",
]
