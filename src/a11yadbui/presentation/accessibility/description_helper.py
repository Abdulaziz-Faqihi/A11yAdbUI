"""Accessible description helpers for presentation widgets."""

from __future__ import annotations

from collections.abc import Mapping

from PySide6.QtGui import QAccessible, QAccessibleEvent
from PySide6.QtWidgets import QWidget


def configure_accessible_description(widget: QWidget, desc: str, *, enabled: bool = True) -> None:
    """Apply an accessible description to a widget if enabled, or clear it if disabled.

    When enabled is False, sets accessibleDescription to an empty string (""), which
    clears the description in Qt's accessibility architecture and prevents screen readers
    from reading verbose descriptions while preserving accessible name and role.
    """
    widget.setAccessibleDescription(desc if enabled else "")
    if QAccessible.isActive():
        event = QAccessibleEvent(widget, QAccessible.Event.DescriptionChanged)
        QAccessible.updateAccessibility(event)


def apply_accessible_descriptions(
    descriptions: Mapping[QWidget, str],
    *,
    enabled: bool = True,
) -> None:
    """Apply or clear multiple accessible descriptions across a collection of widgets."""
    for widget, desc in descriptions.items():
        widget.setAccessibleDescription(desc if enabled else "")
        if QAccessible.isActive():
            event = QAccessibleEvent(widget, QAccessible.Event.DescriptionChanged)
            QAccessible.updateAccessibility(event)
