"""Accessible multi-line text editor and read-only display widgets."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QPlainTextEdit, QWidget


class AccessibleTextEdit(QPlainTextEdit):
    """Accessible multi-line text edit widget supporting editable and read-only modes.

    Enhances QPlainTextEdit with:
    - Non-trapping Tab/Shift+Tab focus navigation by default
      (via tabChangesFocus and focusNextPrevChild).
    - Dynamic textInteractionFlags updating according to read-only state, ensuring
      keyboard and screen reader selection and navigation are always enabled even when read-only.
    - Helper methods for accessible names, descriptions, and common text operations.
    """

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        read_only: bool = False,
        tab_changes_focus: bool = True,
    ) -> None:
        super().__init__(parent)
        self.setTabChangesFocus(tab_changes_focus)
        self.setReadOnly(read_only)

    def setReadOnly(self, ro: bool) -> None:
        """Set read-only state and update text interaction flags accordingly."""
        super().setReadOnly(ro)
        if ro:
            self.setTextInteractionFlags(
                Qt.TextInteractionFlag.TextSelectableByKeyboard
                | Qt.TextInteractionFlag.TextSelectableByMouse
            )
        else:
            self.setTextInteractionFlags(Qt.TextInteractionFlag.TextEditorInteraction)

    def set_accessible_name(self, name: str) -> None:
        """Set accessible name for assistive technologies."""
        self.setAccessibleName(name)

    def set_accessible_description(self, desc: str) -> None:
        """Set accessible description for assistive technologies."""
        self.setAccessibleDescription(desc)

    def set_text(self, text: str) -> None:
        """Set plain text content."""
        self.setPlainText(text)

    def get_text(self) -> str:
        """Return plain text content."""
        return self.toPlainText()

    def append_text(self, text: str) -> None:
        """Append text to the end of the document."""
        self.appendPlainText(text)

    def clear_text(self) -> None:
        """Clear all content."""
        self.clear()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        """Handle key events, ensuring Tab / Shift+Tab move focus when tabChangesFocus is True."""
        if self.tabChangesFocus():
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


class AccessibleTextEditReadOnly(AccessibleTextEdit):
    """Accessible read-only multi-line text display widget.

    Designed for logs, command outputs, and reports:
    - Read-only by default.
    - Text is selectable by keyboard and mouse for copying and screen reader review.
    - Arrow keys, Home, End, PageUp, PageDown remain available for navigation.
    - Tab and Shift+Tab move focus to adjacent widgets instead of trapping focus.
    """

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        tab_changes_focus: bool = True,
    ) -> None:
        super().__init__(
            parent=parent,
            read_only=True,
            tab_changes_focus=tab_changes_focus,
        )
