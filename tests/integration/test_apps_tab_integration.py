"""Integration tests for AppsTab GUI interaction and accessibility."""

import os
import time

import pytest
from PySide6.QtCore import QCoreApplication
from PySide6.QtWidgets import QApplication

from a11yadbui.application.managers.device_manager import DeviceManager
from a11yadbui.application.managers.operation_manager import OperationManager
from a11yadbui.application.managers.package_manager import PackageManager
from a11yadbui.core.enums.device_state import DeviceState
from a11yadbui.core.events.event_bus import EventBus
from a11yadbui.core.interfaces.adb import AdbResult
from a11yadbui.core.models.device import Device
from a11yadbui.core.state.application_state import ApplicationState
from a11yadbui.presentation.tabs.apps_tab import AppsTab
from tests.mocks.fake_adb import FakeAdbClient


@pytest.fixture(scope="session")
def qapp() -> QApplication:
    """Fixture providing headless QApplication."""
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    app = QApplication.instance()
    if app is None:
        return QApplication(["--platform", "offscreen"])
    assert isinstance(app, QApplication)
    return app


def _spin_events(timeout_seconds: float = 0.5) -> None:
    """Process Qt event loop events until timeout."""
    start = time.time()
    while time.time() - start < timeout_seconds:
        QCoreApplication.processEvents()
        time.sleep(0.01)


def test_apps_tab_no_device_state(qapp: QApplication) -> None:
    """Verify AppsTab displays disabled actions and warning when no active device exists."""
    event_bus = EventBus()
    state = ApplicationState()
    client = FakeAdbClient(devices=[])
    dev_mgr = DeviceManager(adb_client=client, event_bus=event_bus, state=state)
    op_mgr = OperationManager(event_bus=event_bus, state=state)
    pkg_mgr = PackageManager(
        adb_client=client,
        operation_manager=op_mgr,
        event_bus=event_bus,
        state=state,
    )

    tab = AppsTab(
        package_manager=pkg_mgr,
        device_manager=dev_mgr,
        operation_manager=op_mgr,
        event_bus=event_bus,
    )

    assert "No connected Android device selected" in tab.status_label.text()
    assert tab.table.rowCount() == 0
    assert tab.install_btn.isEnabled() is False
    assert tab.refresh_btn.isEnabled() is False
    assert tab.launch_btn.isEnabled() is False
    assert tab.uninstall_btn.isEnabled() is False


def test_apps_tab_device_connected_and_table_population(qapp: QApplication) -> None:
    """Verify AppsTab populates table from ADB output and handles search/selection."""
    stdout_f = (
        "package:/system/priv-app/Settings/Settings.apk=com.android.settings\n"
        "package:/data/app/com.example.calculator/base.apk=com.example.calculator\n"
        "package:/data/app/com.example.disabledapp/base.apk=com.example.disabledapp\n"
    )
    stdout_d = "package:com.example.disabledapp\n"
    responses = {
        "pm list packages -f -u": AdbResult(exit_code=0, stdout=stdout_f, stderr=""),
        "pm list packages -d": AdbResult(exit_code=0, stdout=stdout_d, stderr=""),
    }
    client = FakeAdbClient(responses=responses)
    event_bus = EventBus()
    state = ApplicationState()
    dev_mgr = DeviceManager(adb_client=client, event_bus=event_bus, state=state)
    op_mgr = OperationManager(event_bus=event_bus, state=state)
    pkg_mgr = PackageManager(
        adb_client=client,
        operation_manager=op_mgr,
        event_bus=event_bus,
        state=state,
    )

    # Pre-select active device
    device = Device(serial="emulator-5554", state=DeviceState.CONNECTED)
    state.devices = [device]
    state.current_device = device

    tab = AppsTab(
        package_manager=pkg_mgr,
        device_manager=dev_mgr,
        operation_manager=op_mgr,
        event_bus=event_bus,
    )

    # Allow background worker to populate UI
    _spin_events(timeout_seconds=0.3)

    assert tab.table.rowCount() == 3
    assert "Showing 3 of 3 application(s)" in tab.status_label.text()

    # Test search filter
    tab.search_input.setText("calculator")
    _spin_events(0.05)
    item = tab.table.item(0, 0)
    assert item is not None
    assert item.text() == "com.example.calculator"

    # Clear search filter
    tab.search_input.setText("")
    _spin_events(0.05)
    assert tab.table.rowCount() == 3

    # Test type filter (index 1 is User Applications)
    tab.type_combo.setCurrentIndex(1)
    _spin_events(0.05)
    assert tab.table.rowCount() == 2

    # Reset type filter (index 0 is All)
    tab.type_combo.setCurrentIndex(0)
    _spin_events(0.05)
    assert tab.table.rowCount() == 3

    # Test selection enabling actions
    tab.table.selectRow(0)  # Settings (System, Enabled)
    _spin_events(0.05)
    assert tab.launch_btn.isEnabled() is True
    assert tab.toggle_enable_btn.isEnabled() is True
    assert tab.toggle_enable_btn.text() == "&Disable"

    # Select row 1 (calculator, enabled)
    tab.table.selectRow(1)
    _spin_events(0.05)
    assert tab.toggle_enable_btn.isEnabled() is True
    assert tab.toggle_enable_btn.text() == "&Disable"

    # Select disabled app (row 2 is disabledapp)
    tab.table.selectRow(2)
    _spin_events(0.05)
    assert tab.toggle_enable_btn.isEnabled() is True
    assert tab.toggle_enable_btn.text() == "&Enable"
