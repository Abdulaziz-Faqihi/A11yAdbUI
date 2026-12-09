"""Labels showing device-, ADB- or package-derived text must never interpret it as rich text."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from a11yadbui.presentation.dialogs.confirmation_dialog import ConfirmationDialog
from a11yadbui.presentation.windows.main_window import MainWindow


def test_dynamic_labels_use_plain_text(qapp: QApplication) -> None:
    window = MainWindow()
    labels = [
        window.apps_tab.status_label,
        window.devices_tab.status_label,
        window.devices_tab.wireless_status_label,
        window.devices_tab.pair_status_label,
        window.logcat_tab.device_banner,
        window.logcat_tab.status_label,
        window.screen_tab.device_info_label,
        window.screen_tab.screenshot_info_label,
        window.screen_tab.status_label,
        window.shell_tab.device_info_label,
        window.shell_tab.status_label,
        window.settings_tab.status_label,
        window.settings_tab.updates_status_label,
        window.about_tab.copy_status_label,
    ]
    for label in labels:
        assert label.textFormat() == Qt.TextFormat.PlainText, label.accessibleName()


def test_confirmation_message_is_plain_text(qapp: QApplication) -> None:
    dialog = ConfirmationDialog(title="t", message="<b>com.evil</b>")
    assert dialog.message_label.textFormat() == Qt.TextFormat.PlainText
    assert dialog.message_label.text() == "<b>com.evil</b>"
