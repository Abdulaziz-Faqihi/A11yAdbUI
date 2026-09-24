"""Tests for background DeviceMonitor service."""

import time

from a11yadbui.application.managers.device_manager import DeviceManager
from a11yadbui.application.services.device_monitor import DeviceMonitor
from a11yadbui.core.enums.device_state import DeviceState
from a11yadbui.core.events.event_bus import EventBus
from a11yadbui.core.models.device import Device
from a11yadbui.core.state.application_state import ApplicationState
from tests.mocks.fake_adb import FakeAdbClient


def test_device_monitor_lifecycle() -> None:
    """Verify DeviceMonitor starts, periodically discovers devices, and terminates."""
    dev = Device(serial="test-device", state=DeviceState.CONNECTED)
    client = FakeAdbClient(devices=[dev])
    event_bus = EventBus()
    state = ApplicationState()
    manager = DeviceManager(adb_client=client, event_bus=event_bus, state=state)

    monitor = DeviceMonitor(device_manager=manager, interval_seconds=0.05)
    assert not monitor.is_running

    monitor.start()
    assert monitor.is_running

    # Wait briefly for monitor tick to execute
    time.sleep(0.15)
    assert state.current_device is not None
    assert state.current_device.serial == "test-device"

    monitor.stop()
    assert not monitor.is_running
