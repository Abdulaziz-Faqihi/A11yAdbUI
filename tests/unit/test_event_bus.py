"""Tests for Event and EventBus."""

from a11yadbui.core.enums.device_state import DeviceState
from a11yadbui.core.events.event import (
    CurrentDeviceChangedEvent,
    DeviceConnectedEvent,
    Event,
    OperationStartedEvent,
)
from a11yadbui.core.events.event_bus import EventBus
from a11yadbui.core.models.device import Device
from a11yadbui.core.operations.operation import Operation


def test_event_bus_publish_and_subscribe() -> None:
    """Verify subscribing to a concrete event type receives published events."""
    bus = EventBus()
    received_events: list[DeviceConnectedEvent] = []

    def handler(event: DeviceConnectedEvent) -> None:
        received_events.append(event)

    bus.subscribe(DeviceConnectedEvent, handler)

    device = Device(serial="test-device", state=DeviceState.CONNECTED)
    event = DeviceConnectedEvent(device=device)
    bus.publish(event)

    assert len(received_events) == 1
    assert received_events[0].device.serial == "test-device"


def test_event_bus_unsubscribe() -> None:
    """Verify unsubscribed handlers are no longer invoked."""
    bus = EventBus()
    calls: list[CurrentDeviceChangedEvent] = []

    def handler(event: CurrentDeviceChangedEvent) -> None:
        calls.append(event)

    bus.subscribe(CurrentDeviceChangedEvent, handler)
    bus.publish(CurrentDeviceChangedEvent(device=None))
    assert len(calls) == 1

    bus.unsubscribe(CurrentDeviceChangedEvent, handler)
    bus.publish(CurrentDeviceChangedEvent(device=None))
    assert len(calls) == 1


def test_event_bus_base_event_subscription() -> None:
    """Verify subscribers to the base Event class receive all derived events."""
    bus = EventBus()
    all_events: list[Event] = []

    def catch_all(event: Event) -> None:
        all_events.append(event)

    bus.subscribe(Event, catch_all)

    dev_event = DeviceConnectedEvent(device=Device(serial="d1"))
    op_event = OperationStartedEvent(operation=Operation(id="op1", type="install"))

    bus.publish(dev_event)
    bus.publish(op_event)

    assert len(all_events) == 2
    assert all_events[0] == dev_event
    assert all_events[1] == op_event
