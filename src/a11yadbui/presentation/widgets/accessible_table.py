"""Accessible table widget providing seamless keyboard navigation."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import QItemSelectionModel, Qt
from PySide6.QtGui import QContextMenuEvent, QKeyEvent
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
    - Support for Menu key and Shift+F10 context menu invocation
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

    def selectRow(self, row: int) -> None:
        """Select a table row reliably in both LTR and RTL layout directions."""
        if 0 <= row < self.rowCount() and self.columnCount() > 0:
            selection_model = self.selectionModel()
            model = self.model()
            if selection_model is not None and model is not None:
                selection_model.setCurrentIndex(
                    model.index(row, 0),
                    QItemSelectionModel.SelectionFlag.ClearAndSelect
                    | QItemSelectionModel.SelectionFlag.Rows,
                )
                return
        super().selectRow(row)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        """Handle key events to allow Tab/Shift+Tab navigation and Menu/Shift+F10 context menu."""
        key = event.key()
        modifiers = event.modifiers()

        is_shift = bool(modifiers & Qt.KeyboardModifier.ShiftModifier)
        is_ctrl = bool(modifiers & Qt.KeyboardModifier.ControlModifier)
        is_alt = bool(modifiers & Qt.KeyboardModifier.AltModifier)
        is_backtab = key == Qt.Key.Key_Backtab or (key == Qt.Key.Key_Tab and is_shift)
        is_tab = key == Qt.Key.Key_Tab and not is_shift
        is_menu_key = key == Qt.Key.Key_Menu or (
            key == Qt.Key.Key_F10 and is_shift and not (is_ctrl or is_alt)
        )

        if is_tab:
            if self.focusNextPrevChild(True):
                event.accept()
                return
        elif is_backtab:
            if self.focusNextPrevChild(False):
                event.accept()
                return
        elif is_menu_key:
            cur_item = self.currentItem()
            if cur_item is None and self.currentRow() >= 0:
                cur_item = self.item(self.currentRow(), 0)

            if cur_item is not None:
                pos = self.visualItemRect(cur_item).center()
            else:
                pos = self.viewport().rect().center()

            if self.contextMenuPolicy() == Qt.ContextMenuPolicy.CustomContextMenu:
                self.customContextMenuRequested.emit(pos)
                event.accept()
                return

            global_pos = self.viewport().mapToGlobal(pos)
            c_event = QContextMenuEvent(QContextMenuEvent.Reason.Keyboard, pos, global_pos)
            self.contextMenuEvent(c_event)
            if c_event.isAccepted():
                event.accept()
                return

        super().keyPressEvent(event)

    def contextMenuEvent(self, event: QContextMenuEvent) -> None:
        """Forward context menu events to customContextMenuRequested when policy is
        CustomContextMenu.
        """
        if self.contextMenuPolicy() == Qt.ContextMenuPolicy.CustomContextMenu:
            pos = event.pos()
            if pos.x() < 0 or pos.y() < 0:
                cur_item = self.currentItem()
                if cur_item is None and self.currentRow() >= 0:
                    cur_item = self.item(self.currentRow(), 0)
                if cur_item is not None:
                    pos = self.visualItemRect(cur_item).center()
                else:
                    pos = self.viewport().rect().center()
            self.customContextMenuRequested.emit(pos)
            event.accept()
            return
        super().contextMenuEvent(event)
