"""Unit tests for configurable detailed accessible descriptions across presentation widgets."""

import pytest
from PySide6.QtWidgets import QApplication, QPushButton, QWidget

from a11yadbui.core.models.package_info import PackageInfo
from a11yadbui.presentation.accessibility import (
    apply_accessible_descriptions,
    configure_accessible_description,
)
from a11yadbui.presentation.dialogs.app_details_dialog import AppDetailsDialog
from a11yadbui.presentation.dialogs.confirmation_dialog import ConfirmationDialog
from a11yadbui.presentation.tabs.apps_tab import AppsTab
from a11yadbui.presentation.tabs.devices_tab import DevicesTab
from a11yadbui.presentation.tabs.logcat_tab import LogcatTab
from a11yadbui.presentation.tabs.screen_tab import ScreenTab
from a11yadbui.presentation.tabs.settings_tab import SettingsTab
from a11yadbui.presentation.tabs.shell_tab import ShellTab
from a11yadbui.presentation.windows.main_window import MainWindow


@pytest.fixture(autouse=True, scope="module")
def qapp() -> QApplication:
    app = QApplication.instance()
    if not isinstance(app, QApplication):
        app = QApplication([])
    return app


def test_helper_configure_accessible_description() -> None:
    """Verify configure_accessible_description sets or clears descriptions."""
    w = QPushButton("Test")
    configure_accessible_description(w, "Detailed description", enabled=True)
    assert w.accessibleDescription() == "Detailed description"

    configure_accessible_description(w, "Detailed description", enabled=False)
    assert w.accessibleDescription() == ""


def test_helper_apply_accessible_descriptions() -> None:
    """Verify apply_accessible_descriptions applies or clears a dictionary of descriptions."""
    w1 = QPushButton("Btn 1")
    w2 = QPushButton("Btn 2")
    mapping: dict[QWidget, str] = {w1: "Desc 1", w2: "Desc 2"}

    apply_accessible_descriptions(mapping, enabled=True)
    assert w1.accessibleDescription() == "Desc 1"
    assert w2.accessibleDescription() == "Desc 2"

    apply_accessible_descriptions(mapping, enabled=False)
    assert w1.accessibleDescription() == ""
    assert w2.accessibleDescription() == ""


def test_devices_tab_descriptions() -> None:
    """Verify DevicesTab respects enable_detailed_descriptions."""
    tab_enabled = DevicesTab(enable_detailed_descriptions=True)
    assert len(tab_enabled.accessibleDescription()) > 0
    assert len(tab_enabled.refresh_btn.accessibleDescription()) > 0
    assert len(tab_enabled.table.accessibleDescription()) > 0

    tab_disabled = DevicesTab(enable_detailed_descriptions=False)
    assert tab_disabled.accessibleDescription() == ""
    assert tab_disabled.refresh_btn.accessibleDescription() == ""
    assert tab_disabled.table.accessibleDescription() == ""
    # Accessible names must remain intact
    assert tab_disabled.accessibleName() == "Devices Tab"
    assert tab_disabled.refresh_btn.accessibleName() == "Refresh Devices"
    assert tab_disabled.table.accessibleName() == "Connected Android Devices"

    # Dynamic toggle
    tab_disabled.apply_detailed_descriptions(True)
    assert len(tab_disabled.refresh_btn.accessibleDescription()) > 0
    tab_disabled.apply_detailed_descriptions(False)
    assert tab_disabled.refresh_btn.accessibleDescription() == ""


def test_apps_tab_descriptions() -> None:
    """Verify AppsTab respects enable_detailed_descriptions."""
    tab_enabled = AppsTab(enable_detailed_descriptions=True)
    assert len(tab_enabled.accessibleDescription()) > 0
    assert len(tab_enabled.search_input.accessibleDescription()) > 0
    assert len(tab_enabled.refresh_btn.accessibleDescription()) > 0
    assert len(tab_enabled.table.accessibleDescription()) > 0
    assert len(tab_enabled.install_btn.accessibleDescription()) > 0
    assert len(tab_enabled.launch_btn.accessibleDescription()) > 0
    assert len(tab_enabled.uninstall_btn.accessibleDescription()) > 0

    tab_disabled = AppsTab(enable_detailed_descriptions=False)
    assert tab_disabled.accessibleDescription() == ""
    assert tab_disabled.search_input.accessibleDescription() == ""
    assert tab_disabled.refresh_btn.accessibleDescription() == ""
    assert tab_disabled.table.accessibleDescription() == ""
    assert tab_disabled.install_btn.accessibleDescription() == ""
    assert tab_disabled.launch_btn.accessibleDescription() == ""
    assert tab_disabled.uninstall_btn.accessibleDescription() == ""
    # Names preserved
    assert tab_disabled.accessibleName() == "Applications Tab"
    assert tab_disabled.install_btn.accessibleName() == "Install APK"


def test_shell_tab_descriptions() -> None:
    """Verify ShellTab respects enable_detailed_descriptions."""
    tab_enabled = ShellTab(enable_detailed_descriptions=True)
    assert len(tab_enabled.accessibleDescription()) > 0
    assert len(tab_enabled.radio_adb.accessibleDescription()) > 0
    assert len(tab_enabled.radio_shell.accessibleDescription()) > 0
    assert len(tab_enabled.input_edit.accessibleDescription()) > 0
    assert len(tab_enabled.btn_execute.accessibleDescription()) > 0

    tab_disabled = ShellTab(enable_detailed_descriptions=False)
    assert tab_disabled.accessibleDescription() == ""
    assert tab_disabled.radio_adb.accessibleDescription() == ""
    assert tab_disabled.radio_shell.accessibleDescription() == ""
    assert tab_disabled.input_edit.accessibleDescription() == ""
    assert tab_disabled.btn_execute.accessibleDescription() == ""
    # Names preserved
    assert tab_disabled.accessibleName() == "Shell Tab"
    assert tab_disabled.btn_execute.accessibleName() == "Execute command"


def test_logcat_tab_descriptions() -> None:
    """Verify LogcatTab respects enable_detailed_descriptions."""
    tab_enabled = LogcatTab(enable_detailed_descriptions=True)
    assert len(tab_enabled.accessibleDescription()) > 0
    assert len(tab_enabled.start_btn.accessibleDescription()) > 0
    assert len(tab_enabled.stop_btn.accessibleDescription()) > 0
    assert len(tab_enabled.clear_btn.accessibleDescription()) > 0
    assert len(tab_enabled.export_btn.accessibleDescription()) > 0
    assert len(tab_enabled.log_edit.accessibleDescription()) > 0

    tab_disabled = LogcatTab(enable_detailed_descriptions=False)
    assert tab_disabled.accessibleDescription() == ""
    assert tab_disabled.start_btn.accessibleDescription() == ""
    assert tab_disabled.stop_btn.accessibleDescription() == ""
    assert tab_disabled.clear_btn.accessibleDescription() == ""
    assert tab_disabled.export_btn.accessibleDescription() == ""
    assert tab_disabled.log_edit.accessibleDescription() == ""
    # Names preserved
    assert tab_disabled.accessibleName() == "Logcat Tab"
    assert tab_disabled.start_btn.accessibleName() == "Start Logcat streaming"


def test_screen_tab_descriptions() -> None:
    """Verify ScreenTab respects enable_detailed_descriptions."""
    tab_enabled = ScreenTab(enable_detailed_descriptions=True)
    assert len(tab_enabled.accessibleDescription()) > 0
    assert len(tab_enabled.btn_take_screenshot.accessibleDescription()) > 0
    assert len(tab_enabled.btn_save_screenshot.accessibleDescription()) > 0
    assert len(tab_enabled.btn_start_recording.accessibleDescription()) > 0
    assert len(tab_enabled.btn_stop_recording.accessibleDescription()) > 0

    tab_disabled = ScreenTab(enable_detailed_descriptions=False)
    assert tab_disabled.accessibleDescription() == ""
    assert tab_disabled.btn_take_screenshot.accessibleDescription() == ""
    assert tab_disabled.btn_save_screenshot.accessibleDescription() == ""
    assert tab_disabled.btn_start_recording.accessibleDescription() == ""
    assert tab_disabled.btn_stop_recording.accessibleDescription() == ""
    # Names preserved
    assert tab_disabled.accessibleName() == "Screen Tab"
    assert tab_disabled.btn_take_screenshot.accessibleName() == "Take Screenshot"


def test_settings_tab_descriptions() -> None:
    """Verify SettingsTab respects enable_detailed_descriptions."""
    tab_enabled = SettingsTab(enable_detailed_descriptions=True)
    assert len(tab_enabled.accessibleDescription()) > 0
    assert len(tab_enabled.provider_group.accessibleDescription()) > 0
    assert len(tab_enabled.bundled_radio.accessibleDescription()) > 0
    assert len(tab_enabled.custom_radio.accessibleDescription()) > 0
    assert len(tab_enabled.browse_adb_btn.accessibleDescription()) > 0
    assert len(tab_enabled.save_btn.accessibleDescription()) > 0
    assert len(tab_enabled.reset_btn.accessibleDescription()) > 0

    tab_disabled = SettingsTab(enable_detailed_descriptions=False)
    assert tab_disabled.accessibleDescription() == ""
    assert tab_disabled.provider_group.accessibleDescription() == ""
    assert tab_disabled.bundled_radio.accessibleDescription() == ""
    assert tab_disabled.custom_radio.accessibleDescription() == ""
    assert tab_disabled.browse_adb_btn.accessibleDescription() == ""
    assert tab_disabled.save_btn.accessibleDescription() == ""
    assert tab_disabled.reset_btn.accessibleDescription() == ""
    # Names preserved
    assert tab_disabled.accessibleName() == "Settings Tab"
    assert tab_disabled.save_btn.accessibleName() == "Save Settings"


def test_dialogs_descriptions() -> None:
    """Verify AppDetailsDialog and ConfirmationDialog respect enable_detailed_descriptions."""
    pkg = PackageInfo(package_name="com.example.test", label="Example App")

    dlg_enabled = AppDetailsDialog(pkg, enable_detailed_descriptions=True)
    assert len(dlg_enabled.accessibleDescription()) > 0
    assert len(dlg_enabled.details_edit.accessibleDescription()) > 0
    assert len(dlg_enabled.copy_button.accessibleDescription()) > 0
    assert len(dlg_enabled.close_button.accessibleDescription()) > 0

    dlg_disabled = AppDetailsDialog(pkg, enable_detailed_descriptions=False)
    assert dlg_disabled.accessibleDescription() == ""
    assert dlg_disabled.details_edit.accessibleDescription() == ""
    assert dlg_disabled.copy_button.accessibleDescription() == ""
    assert dlg_disabled.close_button.accessibleDescription() == ""
    assert dlg_disabled.accessibleName() == "Application details for Example App"

    # Parent inheritance test
    parent_disabled = QWidget()
    setattr(parent_disabled, "_enable_detailed_descriptions", False)

    dlg_inherited = AppDetailsDialog(pkg, parent=parent_disabled)
    assert dlg_inherited._enable_detailed_descriptions is False
    assert dlg_inherited.accessibleDescription() == ""
    assert dlg_inherited.copy_button.accessibleDescription() == ""

    confirm_inherited = ConfirmationDialog(
        "Confirm Action", "Are you sure?", parent=parent_disabled
    )
    assert confirm_inherited._enable_detailed_descriptions is False
    assert confirm_inherited.accessibleDescription() == ""
    assert confirm_inherited.cancel_button.accessibleDescription() == ""
    assert confirm_inherited.confirm_button.accessibleDescription() == ""


def test_main_window_descriptions_and_propagation() -> None:
    """Verify MainWindow propagates description settings to all tabs and controls."""
    win_enabled = MainWindow(enable_detailed_descriptions=True)
    assert len(win_enabled.accessibleDescription()) > 0
    assert len(win_enabled.tabs.accessibleDescription()) > 0
    assert len(win_enabled.status_bar.accessibleDescription()) > 0
    assert len(win_enabled.devices_tab.refresh_btn.accessibleDescription()) > 0

    win_disabled = MainWindow(enable_detailed_descriptions=False)
    assert win_disabled.accessibleDescription() == ""
    assert win_disabled.tabs.accessibleDescription() == ""
    assert win_disabled.status_bar.accessibleDescription() == ""
    assert win_disabled.devices_tab.refresh_btn.accessibleDescription() == ""
    assert win_disabled.apps_tab.install_btn.accessibleDescription() == ""
    assert win_disabled.shell_tab.btn_execute.accessibleDescription() == ""
    assert win_disabled.logcat_tab.start_btn.accessibleDescription() == ""
    assert win_disabled.screen_tab.btn_take_screenshot.accessibleDescription() == ""
    assert win_disabled.settings_tab.save_btn.accessibleDescription() == ""

    # Dynamic toggle on MainWindow
    win_disabled.apply_detailed_descriptions(True)
    assert len(win_disabled.accessibleDescription()) > 0
    assert len(win_disabled.devices_tab.refresh_btn.accessibleDescription()) > 0

    win_disabled.apply_detailed_descriptions(False)
    assert win_disabled.accessibleDescription() == ""
    assert win_disabled.devices_tab.refresh_btn.accessibleDescription() == ""
