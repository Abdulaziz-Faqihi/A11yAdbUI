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


def test_device_manager_connect_wireless() -> None:
    """Verify wireless connection validation, command execution, and device refresh."""
    client = FakeAdbClient()
    event_bus = EventBus()
    state = ApplicationState()
    manager = DeviceManager(adb_client=client, event_bus=event_bus, state=state)

    # 1. Empty host validation
    res = manager.connect_wireless("   ")
    assert res.success is False
    assert "cannot be empty" in (res.error.message if res.error else "")

    # 2. Invalid port validation
    res = manager.connect_wireless("192.168.1.50", port=70000)
    assert res.success is False
    assert "between 1 and 65535" in (res.error.message if res.error else "")

    # 3. Successful connection
    from a11yadbui.core.interfaces.adb import AdbResult

    client.responses["connect 192.168.1.50:5555"] = AdbResult(
        exit_code=0,
        stdout="connected to 192.168.1.50:5555",
        stderr="",
    )
    res_success = manager.connect_wireless("192.168.1.50", 5555)
    assert res_success.success is True
    assert "192.168.1.50:5555" in (res_success.data or "")

    # 4. Failed connection
    client.responses["connect 192.168.1.99:5555"] = AdbResult(
        exit_code=1,
        stdout="",
        stderr="failed to connect to 192.168.1.99:5555: Connection refused",
    )
    res_fail = manager.connect_wireless("192.168.1.99", 5555)
    assert res_fail.success is False
    assert "Failed to connect" in (res_fail.error.message if res_fail.error else "")


def test_device_manager_disconnect_wireless() -> None:
    """Verify wireless disconnection for specific device and all devices."""
    client = FakeAdbClient()
    event_bus = EventBus()
    state = ApplicationState()
    manager = DeviceManager(adb_client=client, event_bus=event_bus, state=state)

    # 1. Disconnect specific TCP/IP device
    res1 = manager.disconnect_wireless("192.168.1.50:5555")
    assert res1.success is True
    assert "192.168.1.50:5555" in (res1.data or "")
    assert client.executed_commands[-1].command == "disconnect"
    assert client.executed_commands[-1].arguments == ["192.168.1.50:5555"]

    # 2. Disconnect specific mDNS/TLS device serial
    mdns_serial = "adb-89c758f6-7Kz9A9._adb-tls-connect._tcp"
    res_mdns = manager.disconnect_wireless(mdns_serial)
    assert res_mdns.success is True
    assert mdns_serial in (res_mdns.data or "")
    assert client.executed_commands[-1].command == "disconnect"
    assert client.executed_commands[-1].arguments == [mdns_serial]

    # 3. Disconnect all
    res2 = manager.disconnect_wireless(None)
    assert res2.success is True
    assert "all wireless devices" in (res2.data or "").lower()
    assert client.executed_commands[-1].command == "disconnect"
    assert client.executed_commands[-1].arguments == []

    # 4. Disconnection failure handling
    from a11yadbui.core.interfaces.adb import AdbResult

    client.responses["disconnect invalid_target"] = AdbResult(
        exit_code=1,
        stdout="",
        stderr="error: no such device 'invalid_target'",
    )
    res_err = manager.disconnect_wireless("invalid_target")
    assert res_err.success is False
    assert "Failed to disconnect" in (res_err.error.message if res_err.error else "")


def test_device_manager_pair_wireless() -> None:
    """Verify wireless pairing validation, command execution, and device refresh."""
    client = FakeAdbClient()
    event_bus = EventBus()
    state = ApplicationState()
    manager = DeviceManager(adb_client=client, event_bus=event_bus, state=state)

    # 1. Validation
    assert manager.pair_wireless("", 5555, "123456").success is False
    assert manager.pair_wireless("192.168.1.50", 0, "123456").success is False
    assert manager.pair_wireless("192.168.1.50", 5555, "123").success is False
    assert manager.pair_wireless("192.168.1.50", 5555, "abcdef").success is False

    # 2. Successful pairing
    from a11yadbui.core.interfaces.adb import AdbResult

    client.responses["pair 192.168.1.50:37123 654321"] = AdbResult(
        exit_code=0,
        stdout="Successfully paired to 192.168.1.50:37123 [guid=adb-12345]",
        stderr="",
    )
    res_pair = manager.pair_wireless("192.168.1.50", 37123, "654321")
    assert res_pair.success is True
    assert "Successfully paired" in (res_pair.data or "")

    # 3. Failed pairing
    client.responses["pair 192.168.1.50:37123 000000"] = AdbResult(
        exit_code=1,
        stdout="",
        stderr="Failed: Wrong password or connection was dropped.",
    )
    res_fail = manager.pair_wireless("192.168.1.50", 37123, "000000")
    assert res_fail.success is False
    assert "Failed to pair" in (res_fail.error.message if res_fail.error else "")
