"""Shared helper for presenting status text to sighted and screen reader users alike."""

from __future__ import annotations

from PySide6.QtGui import QAccessible, QAccessibleEvent
from PySide6.QtWidgets import QLabel, QStatusBar, QWidget


def announce(widget: QWidget, text: str, *, alert: bool = True) -> None:
    """Show ``text`` in a status widget and notify assistive technologies.

    The widget's accessible name mirrors the text so screen readers read the current
    status when they query or focus it. With ``alert`` an accessibility Alert event is
    raised so NVDA, JAWS and Narrator speak the message without moving focus.
    """
    if isinstance(widget, QLabel):
        widget.setText(text)
    elif isinstance(widget, QStatusBar):
        widget.showMessage(text)
    widget.setAccessibleName(text)
    if alert and text and QAccessible.isActive():
        QAccessible.updateAccessibility(QAccessibleEvent(widget, QAccessible.Event.Alert))
