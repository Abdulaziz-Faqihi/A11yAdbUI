"""Disconnect handling in Logcat and Screen tabs."""

from __future__ import annotations

from unittest.mock import MagicMock

from PySide6.QtWidgets import QApplication

from a11yadbui.core.enums.device_state import DeviceState
from a11yadbui.core.enums.recording_state import RecordingState
from a11yadbui.core.events.event import CurrentDeviceChangedEvent, DeviceDisconnectedEvent
from a11yadbui.core.events.event_bus import EventBus
from a11yadbui.core.models.device import Device
from a11yadbui.core.operations.operation_result import OperationResult
from a11yadbui.presentation.tabs.logcat_tab import LogcatTab
from a11yadbui.presentation.tabs.screen_tab import ScreenTab


def _logcat_tab() -> tuple[LogcatTab, EventBus]:
    bus = EventBus()
    manager = MagicMock()
    manager.is_streaming = False
    manager.state.current_device = Device(serial="DEV", state=DeviceState.CONNECTED)
    manager.start_logcat.return_value = OperationResult(success=True)
    return LogcatTab(logcat_manager=manager, event_bus=bus), bus


def test_disconnect_message_not_shown_when_not_streaming(qapp: QApplication) -> None:
    tab, bus = _logcat_tab()
    before = tab.status_label.text()
    bus.publish(DeviceDisconnectedEvent(serial="DEV"))
    qapp.processEvents()
    assert tab.status_label.text() == before


def test_disconnect_message_only_for_streamed_device(qapp: QApplication) -> None:
    tab, bus = _logcat_tab()
    tab.start_btn.click()
    assert tab._streaming_serial == "DEV"

    bus.publish(DeviceDisconnectedEvent(serial="OTHER"))
    qapp.processEvents()
    assert "disconnected" not in tab.status_label.text().lower()

    bus.publish(DeviceDisconnectedEvent(serial="DEV"))
    qapp.processEvents()
    assert "Device DEV disconnected. Logcat stopped." in tab.status_label.text()
    assert tab._streaming_serial is None
    assert not tab.stop_btn.isEnabled()


def test_screen_recording_cancelled_on_disconnect(qapp: QApplication) -> None:
    bus = EventBus()
    op_mgr = MagicMock()
    tab = ScreenTab(operation_manager=op_mgr, event_bus=bus)
    tab._set_current_device(Device(serial="S", state=DeviceState.CONNECTED))
    tab._recording_op_id = "rec1"
    tab._set_recording_state(RecordingState.RECORDING)

    bus.publish(CurrentDeviceChangedEvent(device=None))
    qapp.processEvents()

    op_mgr.request_cancellation.assert_called_once_with("rec1")
    assert tab._recording_state == RecordingState.FAILED
