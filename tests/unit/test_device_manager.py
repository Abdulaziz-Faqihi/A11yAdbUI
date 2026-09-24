"""Tests for DeviceManager lifecycle, state synchronization, and event publication."""

from a11yadbui.application.managers.device_manager import DeviceManager
from a11yadbui.core.enums.device_state import DeviceState
from a11yadbui.core.events.event import (
    CurrentDeviceChangedEvent,
    DeviceConnectedEvent,
    DeviceDisconnectedEvent,
    DeviceListChangedEvent,
    DeviceStateChangedEvent,
)
from a11yadbui.core.events.event_bus import EventBus
from a11yadbui.core.models.device import Device
from a11yadbui.core.state.application_state import ApplicationState
from tests.mocks.fake_adb import FakeAdbClient


def test_device_discovery_and_auto_selection() -> None:
    """Verify first discovery publishes connected events and auto-selects active device."""
    dev1 = Device(serial="dev-001", state=DeviceState.CONNECTED)
    client = FakeAdbClient(devices=[dev1])
    event_bus = EventBus()
    state = ApplicationState()
    manager = DeviceManager(adb_client=client, event_bus=event_bus, state=state)

    connected_events: list[DeviceConnectedEvent] = []
    current_events: list[CurrentDeviceChangedEvent] = []
    list_events: list[DeviceListChangedEvent] = []

    event_bus.subscribe(DeviceConnectedEvent, lambda e: connected_events.append(e))
    event_bus.subscribe(CurrentDeviceChangedEvent, lambda e: current_events.append(e))
    event_bus.subscribe(DeviceListChangedEvent, lambda e: list_events.append(e))

    devices = manager.refresh_devices()

    assert len(devices) == 1
    assert state.devices == [dev1]
    assert state.current_device == dev1
    assert len(connected_events) == 1
    assert connected_events[0].device.serial == "dev-001"
    assert len(current_events) == 1
    assert current_events[0].device == dev1
    assert len(list_events) == 1


def test_device_disconnection_lifecycle() -> None:
    """Verify disconnecting the active device clears current_device and emits events."""
    dev1 = Device(serial="dev-001", state=DeviceState.CONNECTED)
    client = FakeAdbClient(devices=[dev1])
    event_bus = EventBus()
    state = ApplicationState()
    manager = DeviceManager(adb_client=client, event_bus=event_bus, state=state)

    manager.refresh_devices()
    assert state.current_device == dev1

    # Simulate device removal
    client.devices = []
    disconnect_events: list[DeviceDisconnectedEvent] = []
    current_events: list[CurrentDeviceChangedEvent] = []

    event_bus.subscribe(DeviceDisconnectedEvent, lambda e: disconnect_events.append(e))
    event_bus.subscribe(CurrentDeviceChangedEvent, lambda e: current_events.append(e))

    manager.refresh_devices()

    assert state.devices == []
    assert state.current_device is None
    assert len(disconnect_events) == 1
    assert disconnect_events[0].serial == "dev-001"
    assert len(current_events) == 1
    assert current_events[0].device is None


def test_device_state_transition() -> None:
    """Verify transition from UNAUTHORIZED to CONNECTED publishes DeviceStateChangedEvent."""
    dev_unauth = Device(serial="dev-001", state=DeviceState.UNAUTHORIZED)
    client = FakeAdbClient(devices=[dev_unauth])
    event_bus = EventBus()
    state = ApplicationState()
    manager = DeviceManager(adb_client=client, event_bus=event_bus, state=state)

    manager.refresh_devices()
    assert state.current_device is not None
    assert state.current_device.state == DeviceState.UNAUTHORIZED

    # Device becomes authorized
    dev_auth = Device(serial="dev-001", state=DeviceState.CONNECTED)
    client.devices = [dev_auth]

    state_changed_events: list[DeviceStateChangedEvent] = []
    event_bus.subscribe(DeviceStateChangedEvent, lambda e: state_changed_events.append(e))

    manager.refresh_devices()

    assert len(state_changed_events) == 1
    event = state_changed_events[0]
    assert event.device.serial == "dev-001"
    assert event.previous_state == DeviceState.UNAUTHORIZED
    assert event.new_state == DeviceState.CONNECTED
    assert state.current_device.state == DeviceState.CONNECTED


def test_manual_device_selection() -> None:
    """Verify manually changing device selection updates state and notifies subscribers."""
    dev1 = Device(serial="dev-001", state=DeviceState.CONNECTED)
    dev2 = Device(serial="dev-002", state=DeviceState.CONNECTED)
    client = FakeAdbClient(devices=[dev1, dev2])
    event_bus = EventBus()
    state = ApplicationState()
    manager = DeviceManager(adb_client=client, event_bus=event_bus, state=state)

    manager.refresh_devices()
    assert manager.get_current_device() == dev1

    current_events: list[CurrentDeviceChangedEvent] = []
    event_bus.subscribe(CurrentDeviceChangedEvent, lambda e: current_events.append(e))

    manager.select_device("dev-002")
    assert manager.get_current_device() == dev2
    assert len(current_events) == 1
    assert current_events[0].device == dev2

    manager.select_device(None)
    assert manager.get_current_device() is None
    assert len(current_events) == 2
    assert current_events[1].device is None
