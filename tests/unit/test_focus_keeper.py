"""Tests for keeping focus stable while busy controls are disabled."""

from __future__ import annotations

from PySide6.QtWidgets import QApplication, QLabel, QPushButton, QVBoxLayout, QWidget

from a11yadbui.presentation.accessibility import FocusKeeper
from a11yadbui.presentation.tabs.apps_tab import AppsTab


def _window() -> tuple[QWidget, QPushButton, QPushButton, QLabel]:
    window = QWidget()
    layout = QVBoxLayout(window)
    action = QPushButton("Action", window)
    other = QPushButton("Other", window)
    status = QLabel("Status", window)
    for widget in (action, other, status):
        layout.addWidget(widget)
    window.show()
    window.activateWindow()
    return window, action, other, status


def test_focus_is_parked_and_restored(qapp: QApplication) -> None:
    window, action, _other, status = _window()
    keeper = FocusKeeper(status)
    action.setFocus()
    qapp.processEvents()

    keeper.park([action])
    action.setEnabled(False)
    qapp.processEvents()
    assert qapp.focusWidget() is status

    action.setEnabled(True)
    keeper.restore()
    qapp.processEvents()
    assert qapp.focusWidget() is action
    window.close()


def test_restore_does_not_steal_focus_after_user_moved(qapp: QApplication) -> None:
    window, action, other, status = _window()
    keeper = FocusKeeper(status)
    action.setFocus()
    keeper.park([action])
    action.setEnabled(False)
    other.setFocus()
    qapp.processEvents()

    action.setEnabled(True)
    keeper.restore()
    qapp.processEvents()
    assert qapp.focusWidget() is other
    window.close()


def test_restore_uses_alternative_when_original_stays_disabled(qapp: QApplication) -> None:
    window, action, other, status = _window()
    keeper = FocusKeeper(status)
    action.setFocus()
    keeper.park([action])
    action.setEnabled(False)
    qapp.processEvents()

    keeper.restore(alternatives=[other])
    qapp.processEvents()
    assert qapp.focusWidget() is other
    window.close()


def test_park_ignores_unrelated_focus(qapp: QApplication) -> None:
    window, action, other, status = _window()
    keeper = FocusKeeper(status)
    other.setFocus()
    qapp.processEvents()
    keeper.park([action])
    assert qapp.focusWidget() is other
    window.close()


def test_apps_tab_busy_keeps_focus_on_table_and_restores(qapp: QApplication) -> None:
    tab = AppsTab()
    tab.show()
    tab.activateWindow()
    tab.refresh_btn.setEnabled(True)
    tab.refresh_btn.setFocus()
    qapp.processEvents()

    tab._set_controls_busy(True)
    qapp.processEvents()
    assert qapp.focusWidget() is tab.table

    # Simulate a connected device so the button is re-enabled.
    tab._get_active_serial = lambda: "SER"  # type: ignore[method-assign]
    tab._set_controls_busy(False)
    qapp.processEvents()
    assert qapp.focusWidget() is tab.refresh_btn
    tab.close()
