"""Verify EventBus events published from background threads only touch widgets on the UI thread."""

from __future__ import annotations

import threading

from PySide6.QtWidgets import QApplication

from a11yadbui.core.enums.device_state import DeviceState
from a11yadbui.core.events.event import CurrentDeviceChangedEvent, SettingsChangedEvent
from a11yadbui.core.events.event_bus import EventBus
from a11yadbui.core.models.device import Device
from a11yadbui.core.models.settings import AppSettings
from a11yadbui.presentation.tabs.about_tab import AboutTab
from a11yadbui.presentation.tabs.apps_tab import AppsTab


def _publish_from_thread(bus: EventBus, event: object) -> None:
    thread = threading.Thread(target=bus.publish, args=(event,))
    thread.start()
    thread.join(timeout=5)


def test_apps_tab_device_change_from_background_thread_is_queued(qapp: QApplication) -> None:
    bus = EventBus()
    tab = AppsTab(event_bus=bus)
    before = tab.status_label.text()

    device = Device(serial="BG123", state=DeviceState.CONNECTED)
    _publish_from_thread(bus, CurrentDeviceChangedEvent(device=device))

    # Nothing may be mutated until the UI thread processes the queued signal.
    assert tab.status_label.text() == before
    qapp.processEvents()
    assert "BG123" in tab.status_label.text()


def test_about_tab_settings_change_from_background_thread_is_queued(qapp: QApplication) -> None:
    bus = EventBus()
    tab = AboutTab(event_bus=bus)
    calls: list[str] = []
    tab._signal_bridge.settings_changed.connect(
        lambda: calls.append(threading.current_thread().name)
    )

    _publish_from_thread(bus, SettingsChangedEvent(key="theme", value=AppSettings()))
    assert calls == []
    qapp.processEvents()
    assert calls == [threading.main_thread().name]
