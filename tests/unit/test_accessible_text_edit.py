"""Unit tests for AccessibleTextEdit and AccessibleTextEditReadOnly widgets."""

import pytest
from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QApplication, QLineEdit, QVBoxLayout, QWidget

from a11yadbui.presentation.widgets.accessible_text_edit import (
    AccessibleTextEdit,
    AccessibleTextEditReadOnly,
)


@pytest.fixture
def qapp() -> QApplication:
    """Fixture providing QApplication."""
    app = QApplication.instance()
    if not isinstance(app, QApplication):
        app = QApplication(["--platform", "offscreen"])
    return app


def test_accessible_text_edit_defaults(qapp: QApplication) -> None:
    """Verify default properties of AccessibleTextEdit."""
    widget = AccessibleTextEdit()
    assert widget.isReadOnly() is False
    assert widget.tabChangesFocus() is True
    flags = widget.textInteractionFlags()
    assert bool(flags & Qt.TextInteractionFlag.TextEditable)
    assert bool(flags & Qt.TextInteractionFlag.TextSelectableByKeyboard)
    assert bool(flags & Qt.TextInteractionFlag.TextSelectableByMouse)


def test_accessible_text_edit_dynamic_readonly(qapp: QApplication) -> None:
    """Verify textInteractionFlags toggle appropriately when read-only state changes."""
    widget = AccessibleTextEdit()

    # Switch to read-only
    widget.setReadOnly(True)
    assert widget.isReadOnly() is True
    flags = widget.textInteractionFlags()
    assert not bool(flags & Qt.TextInteractionFlag.TextEditable)
    assert bool(flags & Qt.TextInteractionFlag.TextSelectableByKeyboard)
    assert bool(flags & Qt.TextInteractionFlag.TextSelectableByMouse)

    # Switch back to editable
    widget.setReadOnly(False)
    assert widget.isReadOnly() is False
    flags = widget.textInteractionFlags()
    assert bool(flags & Qt.TextInteractionFlag.TextEditable)
    assert bool(flags & Qt.TextInteractionFlag.TextSelectableByKeyboard)
    assert bool(flags & Qt.TextInteractionFlag.TextSelectableByMouse)


def test_accessible_text_edit_helpers(qapp: QApplication) -> None:
    """Verify accessibility and text helper methods."""
    widget = AccessibleTextEdit()
    widget.set_accessible_name("Input Area")
    widget.set_accessible_description("Multi-line input for commands")
    assert widget.accessibleName() == "Input Area"
    assert widget.accessibleDescription() == "Multi-line input for commands"

    widget.set_text("Initial line")
    assert widget.get_text() == "Initial line"

    widget.append_text("Second line")
    assert "Initial line\nSecond line" in widget.get_text()

    widget.clear_text()
    assert widget.get_text() == ""


def test_accessible_text_edit_tab_moves_focus_forward(qapp: QApplication) -> None:
    """Verify Tab key moves focus to the next widget instead of inserting literal tab."""
    parent = QWidget()
    layout = QVBoxLayout(parent)

    before_edit = QLineEdit(parent)
    text_edit = AccessibleTextEdit(parent)
    after_edit = QLineEdit(parent)

    layout.addWidget(before_edit)
    layout.addWidget(text_edit)
    layout.addWidget(after_edit)
    parent.show()
    parent.activateWindow()
    qapp.processEvents()

    text_edit.setFocus()
    qapp.processEvents()

    tab_event = QKeyEvent(
        QEvent.Type.KeyPress,
        Qt.Key.Key_Tab,
        Qt.KeyboardModifier.NoModifier,
    )
    text_edit.keyPressEvent(tab_event)

    assert tab_event.isAccepted()
    assert after_edit.hasFocus()
    parent.close()


def test_accessible_text_edit_shift_tab_moves_focus_backward(qapp: QApplication) -> None:
    """Verify Shift+Tab / Backtab moves focus to the previous widget."""
    parent = QWidget()
    layout = QVBoxLayout(parent)

    before_edit = QLineEdit(parent)
    text_edit = AccessibleTextEdit(parent)
    after_edit = QLineEdit(parent)

    layout.addWidget(before_edit)
    layout.addWidget(text_edit)
    layout.addWidget(after_edit)
    parent.show()
    parent.activateWindow()
    qapp.processEvents()

    text_edit.setFocus()
    qapp.processEvents()

    shift_tab_event = QKeyEvent(
        QEvent.Type.KeyPress,
        Qt.Key.Key_Backtab,
        Qt.KeyboardModifier.ShiftModifier,
    )
    text_edit.keyPressEvent(shift_tab_event)

    assert shift_tab_event.isAccepted()
    assert before_edit.hasFocus()
    parent.close()


def test_accessible_text_edit_readonly_defaults(qapp: QApplication) -> None:
    """Verify AccessibleTextEditReadOnly is read-only and selectable by default."""
    ro_widget = AccessibleTextEditReadOnly()
    assert ro_widget.isReadOnly() is True
    assert ro_widget.tabChangesFocus() is True
    flags = ro_widget.textInteractionFlags()
    assert not bool(flags & Qt.TextInteractionFlag.TextEditable)
    assert bool(flags & Qt.TextInteractionFlag.TextSelectableByKeyboard)
    assert bool(flags & Qt.TextInteractionFlag.TextSelectableByMouse)


def test_accessible_text_edit_readonly_selection_and_copy(qapp: QApplication) -> None:
    """Verify text is selectable and copyable in read-only mode."""
    ro_widget = AccessibleTextEditReadOnly()
    ro_widget.set_text("Line 1\nLine 2\nLine 3")

    # Select all text programmatically
    ro_widget.selectAll()
    cursor = ro_widget.textCursor()
    assert cursor.hasSelection()
    selected = cursor.selectedText()
    assert "Line 1" in selected and "Line 3" in selected


def test_accessible_text_edit_readonly_large_buffer(qapp: QApplication) -> None:
    """Verify large buffer handling and bounded block count support."""
    ro_widget = AccessibleTextEditReadOnly()
    ro_widget.setMaximumBlockCount(100)

    # Append 250 lines
    lines = [f"Log record #{i}" for i in range(250)]
    ro_widget.set_text("\n".join(lines))

    # Bounded to maximum 100 blocks
    assert ro_widget.document().blockCount() <= 100
    assert "Log record #249" in ro_widget.get_text()
