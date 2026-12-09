"""Apply the application-wide layout direction for the active UI language."""

from __future__ import annotations

from PySide6.QtCore import QLocale, Qt
from PySide6.QtWidgets import QApplication

from a11yadbui.localization import get_current_language


def layout_direction_for_language(lang_code: str) -> Qt.LayoutDirection:
    """Return RightToLeft for right-to-left languages (e.g. Arabic), else LeftToRight."""
    code = (lang_code or "en").strip().replace("-", "_")
    if QLocale(code).textDirection() == Qt.LayoutDirection.RightToLeft:
        return Qt.LayoutDirection.RightToLeft
    return Qt.LayoutDirection.LeftToRight


def apply_layout_direction(lang_code: str | None = None) -> Qt.LayoutDirection:
    """Set the QApplication layout direction for ``lang_code`` (default: active language)."""
    direction = layout_direction_for_language(lang_code or get_current_language())
    app = QApplication.instance()
    if isinstance(app, QApplication):
        app.setLayoutDirection(direction)
    return direction
