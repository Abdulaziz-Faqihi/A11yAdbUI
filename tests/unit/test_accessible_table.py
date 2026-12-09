"""Unit tests for AccessibleTableWidget navigation and accessibility defaults."""

import pytest
from PySide6.QtCore import QEvent, QPoint, Qt
from PySide6.QtGui import QContextMenuEvent, QKeyEvent
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QLineEdit,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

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


def test_accessible_table_defaults(qapp: QApplication) -> None:
    """Verify accessible defaults: SelectRows, SingleSelection, NoEditTriggers."""
    table = AccessibleTableWidget()
    assert table.selectionBehavior() == QAbstractItemView.SelectionBehavior.SelectRows
    assert table.selectionMode() == QAbstractItemView.SelectionMode.SingleSelection
    assert table.editTriggers() == QAbstractItemView.EditTrigger.NoEditTriggers


def test_accessible_table_helpers(qapp: QApplication) -> None:
    """Verify helper methods for setting accessible name and description."""
    table = AccessibleTableWidget()
    table.set_accessible_name("Devices List")
    table.set_accessible_description("Connected USB and Wi-Fi devices")
    assert table.accessibleName() == "Devices List"
    assert table.accessibleDescription() == "Connected USB and Wi-Fi devices"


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


def test_accessible_table_navigation_keys(qapp: QApplication) -> None:
    """Verify arrow keys and horizontal navigation work across cells."""
    parent = QWidget()
    layout = QVBoxLayout(parent)

    table = AccessibleTableWidget(parent)
    table.setRowCount(5)
    table.setColumnCount(3)
    layout.addWidget(table)
    parent.show()

    table.setCurrentCell(0, 0)
    assert table.currentRow() == 0
    assert table.currentColumn() == 0

    # Right arrow moves to next column
    right_event = QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Right, Qt.KeyboardModifier.NoModifier)
    table.keyPressEvent(right_event)
    assert table.currentColumn() == 1

    # End key moves to last column
    end_event = QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_End, Qt.KeyboardModifier.NoModifier)
    table.keyPressEvent(end_event)
    assert table.currentColumn() == 2

    # Home key moves to first column
    home_event = QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Home, Qt.KeyboardModifier.NoModifier)
    table.keyPressEvent(home_event)
    assert table.currentColumn() == 0

    parent.close()


def test_accessible_table_menu_key_triggers_custom_context_menu(qapp: QApplication) -> None:
    """Verify that pressing Key_Menu on a selected row triggers customContextMenuRequested."""
    table = AccessibleTableWidget()
    table.setRowCount(3)
    table.setColumnCount(2)
    for r in range(3):
        for c in range(2):
            table.setItem(r, c, QTableWidgetItem(f"R{r}C{c}"))
    table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)

    received_points: list[QPoint] = []
    table.customContextMenuRequested.connect(received_points.append)

    table.selectRow(1)
    menu_key_event = QKeyEvent(
        QEvent.Type.KeyPress,
        Qt.Key.Key_Menu,
        Qt.KeyboardModifier.NoModifier,
    )
    table.keyPressEvent(menu_key_event)

    assert menu_key_event.isAccepted()
    assert len(received_points) == 1


def test_accessible_table_shift_f10_triggers_custom_context_menu(qapp: QApplication) -> None:
    """Verify that pressing Shift+F10 triggers customContextMenuRequested."""
    table = AccessibleTableWidget()
    table.setRowCount(3)
    table.setColumnCount(2)
    for r in range(3):
        for c in range(2):
            table.setItem(r, c, QTableWidgetItem(f"R{r}C{c}"))
    table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)

    received_points: list[QPoint] = []
    table.customContextMenuRequested.connect(received_points.append)

    table.selectRow(2)
    shift_f10_event = QKeyEvent(
        QEvent.Type.KeyPress,
        Qt.Key.Key_F10,
        Qt.KeyboardModifier.ShiftModifier,
    )
    table.keyPressEvent(shift_f10_event)

    assert shift_f10_event.isAccepted()
    assert len(received_points) == 1


def test_accessible_table_context_menu_event_forwarding(qapp: QApplication) -> None:
    """Verify that contextMenuEvent with negative pos calculates item position and emits."""
    table = AccessibleTableWidget()
    table.setRowCount(3)
    table.setColumnCount(2)
    for r in range(3):
        for c in range(2):
            table.setItem(r, c, QTableWidgetItem(f"R{r}C{c}"))
    table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)

    received_points: list[QPoint] = []
    table.customContextMenuRequested.connect(received_points.append)

    table.selectRow(1)
    evt = QContextMenuEvent(
        QContextMenuEvent.Reason.Keyboard,
        QPoint(-1, -1),
        QPoint(-1, -1),
    )
    table.contextMenuEvent(evt)

    assert evt.isAccepted()
    assert len(received_points) == 1
    # Position should be adjusted from (-1, -1) to non-negative item coordinates
    assert received_points[0].x() >= 0
    assert received_points[0].y() >= 0


def test_accessible_table_select_row_works_in_rtl(qapp: QApplication) -> None:
    """Verify selectRow selects the target row even under RightToLeft layout direction."""
    previous = qapp.layoutDirection()
    qapp.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    try:
        table = AccessibleTableWidget()
        table.setRowCount(3)
        table.setColumnCount(2)
        for r in range(3):
            for c in range(2):
                table.setItem(r, c, QTableWidgetItem(f"R{r}C{c}"))

        table.selectRow(2)
        selected = [idx.row() for idx in table.selectionModel().selectedRows()]
        assert selected == [2]
        assert table.currentRow() == 2
    finally:
        qapp.setLayoutDirection(previous)
