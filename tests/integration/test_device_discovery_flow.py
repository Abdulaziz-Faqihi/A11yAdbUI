"""Integration tests verifying end-to-end device discovery through the UI."""

import os

import pytest
from PySide6.QtWidgets import QApplication

from a11yadbui.application.managers.device_manager import DeviceManager
from a11yadbui.core.enums.device_state import DeviceState
from a11yadbui.core.events.event_bus import EventBus
from a11yadbui.core.models.device import Device
from a11yadbui.core.state.application_state import ApplicationState
from a11yadbui.presentation.tabs.devices_tab import DevicesTab
from a11yadbui.presentation.windows.main_window import MainWindow
from tests.mocks.fake_adb import FakeAdbClient


@pytest.fixture(scope="session")
def qapp() -> QApplication:
    """Session fixture providing offscreen QApplication."""
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    app = QApplication.instance()
    if app is None:
        return QApplication(["--platform", "offscreen"])
    assert isinstance(app, QApplication)
    return app


def test_device_discovery_ui_integration(qapp: QApplication) -> None:
    """Verify that Fake ADB -> AdbClient -> DeviceManager updates DevicesTab UI."""
    dev1 = Device(
        serial="emulator-5554",
        state=DeviceState.CONNECTED,
        model="Pixel_7",
        connection_type="emulator",
    )
    dev2 = Device(
        serial="USB12345",
        state=DeviceState.UNAUTHORIZED,
        model="Unknown",
        connection_type="usb",
    )
    client = FakeAdbClient(devices=[dev1, dev2])
    event_bus = EventBus()
    state = ApplicationState()
    manager = DeviceManager(adb_client=client, event_bus=event_bus, state=state)

    tab = DevicesTab(device_manager=manager, event_bus=event_bus)

    # Initial state before refresh: table empty
    assert tab.table.rowCount() == 0

    # Trigger refresh via button click
    tab.refresh_btn.click()

    # Table should now have 2 rows
    assert tab.table.rowCount() == 2
    item_0_0 = tab.table.item(0, 0)
    item_0_1 = tab.table.item(0, 1)
    item_0_2 = tab.table.item(0, 2)
    item_0_3 = tab.table.item(0, 3)
    assert item_0_0 and "emulator-5554" in item_0_0.text()
    assert item_0_1 and "Connected" in item_0_1.text()
    assert item_0_2 and "Pixel_7" in item_0_2.text()
    assert item_0_3 and "Emulator" in item_0_3.text()

    item_1_0 = tab.table.item(1, 0)
    item_1_1 = tab.table.item(1, 1)
    assert item_1_0 and "USB12345" in item_1_0.text()
    assert item_1_1 and "Unauthorized" in item_1_1.text()

    # Status label should be updated
    assert "2 devices detected" in tab.status_label.text()
    assert "emulator-5554" in tab.status_label.text()

    # Select second row
    tab.table.selectRow(1)
    current_selected = manager.get_current_device()
    assert current_selected is not None
    assert current_selected.serial == "USB12345"
    assert state.current_device == dev2


def test_main_window_integration_with_device_manager(qapp: QApplication) -> None:
    """Verify MainWindow status bar reflects active device from DeviceManager."""
    dev = Device(
        serial="phone-xyz",
        state=DeviceState.CONNECTED,
        model="Galaxy",
        connection_type="usb",
    )
    client = FakeAdbClient(devices=[dev])
    event_bus = EventBus()
    state = ApplicationState()
    manager = DeviceManager(adb_client=client, event_bus=event_bus, state=state)

    window = MainWindow(device_manager=manager, event_bus=event_bus)
    assert "Ready" in window.status_bar.currentMessage()

    # Refresh via tab
    window.devices_tab.refresh_btn.click()

    # Status bar should reflect the active device
    assert "phone-xyz" in window.status_bar.currentMessage()
    assert "Connected / Authorized" in window.status_bar.currentMessage()

    # Disconnect device
    client.devices = []
    window.devices_tab.refresh_btn.click()
    assert "No active device" in window.status_bar.currentMessage()
