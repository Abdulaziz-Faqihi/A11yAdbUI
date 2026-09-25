"""Accessible table widget that prevents keyboard focus traps."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QAbstractItemView, QTableWidget


class AccessibleTableWidget(QTableWidget):
    """A QTableWidget subclass designed for accessibility and keyboard navigation.

    Default QTableWidget behaviour traps Tab / Shift+Tab navigation inside the table
    to navigate between cells or edit controls. This subclass disables internal tab key
    navigation and forwards Tab and Shift+Tab (Backtab) to focusNextPrevChild, allowing
    keyboard and screen reader users to move focus seamlessly to adjacent controls outside
    the table, while arrow keys, Home, End, PageUp, and PageDown remain available for
    cell and row navigation.

    Accessible defaults:
    - Row-level selection behavior (SelectRows)
    - Single selection mode (SingleSelection)
    - Direct cell editing disabled (NoEditTriggers)
    - Helper methods for accessible name and description
    """

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.setTabKeyNavigation(False)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)

    def set_accessible_name(self, name: str) -> None:
        """Set accessible name for assistive technologies."""
        self.setAccessibleName(name)

    def set_accessible_description(self, desc: str) -> None:
        """Set accessible description for assistive technologies."""
        self.setAccessibleDescription(desc)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        """Handle key events to allow Tab and Shift+Tab to move focus out of the table."""
        key = event.key()
        modifiers = event.modifiers()

        is_shift = bool(modifiers & Qt.KeyboardModifier.ShiftModifier)
        is_backtab = key == Qt.Key.Key_Backtab or (key == Qt.Key.Key_Tab and is_shift)
        is_tab = key == Qt.Key.Key_Tab and not is_shift

        if is_tab:
            if self.focusNextPrevChild(True):
                event.accept()
                return
        elif is_backtab:
            if self.focusNextPrevChild(False):
                event.accept()
                return

        super().keyPressEvent(event)
