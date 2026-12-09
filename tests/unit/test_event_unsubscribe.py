"""Closing the main window removes every EventBus subscription made by the UI."""

from __future__ import annotations

from PySide6.QtWidgets import QApplication

from a11yadbui.core.events.event import CurrentDeviceChangedEvent
from a11yadbui.core.events.event_bus import EventBus
from a11yadbui.presentation.helpers.subscriptions import EventSubscriptions
from a11yadbui.presentation.windows.main_window import MainWindow


def _handler_count(bus: EventBus) -> int:
    return sum(len(handlers) for handlers in bus._subscribers.values())


def test_event_subscriptions_unsubscribe_all() -> None:
    bus = EventBus()
    calls: list[object] = []
    subs = EventSubscriptions(bus)
    subs.subscribe(CurrentDeviceChangedEvent, calls.append)
    bus.publish(CurrentDeviceChangedEvent(device=None))
    subs.unsubscribe_all()
    bus.publish(CurrentDeviceChangedEvent(device=None))
    assert len(calls) == 1


def test_subscriptions_without_bus_are_noop() -> None:
    subs = EventSubscriptions(None)
    subs.subscribe(CurrentDeviceChangedEvent, lambda _e: None)
    subs.unsubscribe_all()


def test_main_window_close_unsubscribes_all_ui_handlers(qapp: QApplication) -> None:
    bus = EventBus()
    window = MainWindow(event_bus=bus)
    assert _handler_count(bus) > 0

    window.close()
    assert _handler_count(bus) == 0
