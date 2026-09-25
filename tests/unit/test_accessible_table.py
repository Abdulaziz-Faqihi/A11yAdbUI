"""Unit tests for AccessibleTableWidget focus trap prevention."""

import pytest
from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QApplication, QLineEdit, QVBoxLayout, QWidget

from a11yadbui.presentation.widgets.accessible_table import AccessibleTableWidget


@pytest.fixture
def qapp() -> QApplication:
    """Fixture providing QApplication."""
    app = QApplication.instance()
    if not isinstance(app, QApplication):
        app = QApplication(["--platform", "offscreen"])
    return app


def test_accessible_table_disables_tab_key_navigation(qapp: QApplication) -> None:
    """Verify that tabKeyNavigation is False by default on AccessibleTableWidget."""
    table = AccessibleTableWidget()
    assert table.tabKeyNavigation() is False


def test_accessible_table_tab_moves_focus_forward(qapp: QApplication) -> None:
    """Verify that pressing Tab in AccessibleTableWidget moves focus to the next widget."""
    parent = QWidget()
    layout = QVBoxLayout(parent)

    before_edit = QLineEdit(parent)
    table = AccessibleTableWidget(parent)
    table.setRowCount(2)
    table.setColumnCount(2)
    after_edit = QLineEdit(parent)

    layout.addWidget(before_edit)
    layout.addWidget(table)
    layout.addWidget(after_edit)
    parent.show()
    parent.activateWindow()
    qapp.processEvents()

    table.setFocus()
    qapp.processEvents()

    tab_event = QKeyEvent(
        QEvent.Type.KeyPress,
        Qt.Key.Key_Tab,
        Qt.KeyboardModifier.NoModifier,
    )
    table.keyPressEvent(tab_event)

    assert tab_event.isAccepted()
    assert after_edit.hasFocus()
    parent.close()


def test_accessible_table_shift_tab_moves_focus_backward(qapp: QApplication) -> None:
    """Verify that Shift+Tab in AccessibleTableWidget moves focus to previous widget."""
    parent = QWidget()
    layout = QVBoxLayout(parent)

    before_edit = QLineEdit(parent)
    table = AccessibleTableWidget(parent)
    table.setRowCount(2)
    table.setColumnCount(2)
    after_edit = QLineEdit(parent)

    layout.addWidget(before_edit)
    layout.addWidget(table)
    layout.addWidget(after_edit)
    parent.show()
    parent.activateWindow()
    qapp.processEvents()

    table.setFocus()
    qapp.processEvents()

    # Qt generates Key_Backtab or Key_Tab with ShiftModifier
    shift_tab_event = QKeyEvent(
        QEvent.Type.KeyPress,
        Qt.Key.Key_Backtab,
        Qt.KeyboardModifier.ShiftModifier,
    )
    table.keyPressEvent(shift_tab_event)

    assert shift_tab_event.isAccepted()
    assert before_edit.hasFocus()
    parent.close()


def test_accessible_table_arrow_keys_navigate_cells(qapp: QApplication) -> None:
    """Verify that arrow keys navigate cells rather than moving widget focus."""
    parent = QWidget()
    layout = QVBoxLayout(parent)

    table = AccessibleTableWidget(parent)
    table.setRowCount(3)
    table.setColumnCount(3)
    layout.addWidget(table)
    parent.show()

    table.setCurrentCell(0, 0)
    assert table.currentRow() == 0

    down_event = QKeyEvent(
        QEvent.Type.KeyPress,
        Qt.Key.Key_Down,
        Qt.KeyboardModifier.NoModifier,
    )
    table.keyPressEvent(down_event)

    assert table.currentRow() == 1
    parent.close()
