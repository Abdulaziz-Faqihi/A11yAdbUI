"""Keep keyboard focus predictable while controls are temporarily disabled."""

from __future__ import annotations

from collections.abc import Iterable, Sequence

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QWidget


class FocusKeeper:
    """Parks focus on a fallback widget while the focused control is disabled.

    When Qt disables the focused widget it moves focus to an arbitrary widget, which makes
    screen reader users lose their place. Call ``park`` before disabling controls and
    ``restore`` after re-enabling them: focus returns to the original control if the user
    has not moved focus elsewhere in the meantime.
    """

    def __init__(self, fallback: QWidget) -> None:
        self._fallback = fallback
        self._saved: QWidget | None = None
        if fallback.focusPolicy() == Qt.FocusPolicy.NoFocus:
            # Focusable programmatically and by mouse without adding a Tab stop.
            fallback.setFocusPolicy(Qt.FocusPolicy.ClickFocus)

    def park(self, widgets_to_disable: Iterable[QWidget]) -> None:
        """Move focus to the fallback if it is inside one of the widgets about to be disabled."""
        focused = QApplication.focusWidget()
        if focused is None:
            return
        for widget in widgets_to_disable:
            if focused is widget or widget.isAncestorOf(focused):
                if self._saved is None:
                    self._saved = focused
                self._fallback.setFocus(Qt.FocusReason.OtherFocusReason)
                return

    def restore(self, alternatives: Sequence[QWidget] = ()) -> None:
        """Return focus to the parked control (or the first enabled alternative) if possible."""
        saved = self._saved
        if saved is None:
            return
        focused = QApplication.focusWidget()
        if focused is not None and focused is not self._fallback:
            # The user moved on; do not steal focus.
            self._saved = None
            return
        for candidate in (saved, *alternatives):
            if candidate.isEnabled() and candidate.isVisible():
                self._saved = None
                candidate.setFocus(Qt.FocusReason.OtherFocusReason)
                return
