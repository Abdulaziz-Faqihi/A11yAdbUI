"""Integration tests for LogcatTab headless Qt presentation layer."""

from pathlib import Path
from unittest.mock import patch

import pytest
from PySide6.QtWidgets import QApplication

from a11yadbui.application.managers.device_manager import DeviceManager
from a11yadbui.application.managers.logcat_manager import LogcatManager
from a11yadbui.application.managers.operation_manager import OperationManager
from a11yadbui.core.enums.device_state import DeviceState
from a11yadbui.core.enums.log_level import LogLevel
from a11yadbui.core.events.event import CurrentDeviceChangedEvent, DeviceDisconnectedEvent
from a11yadbui.core.events.event_bus import EventBus
from a11yadbui.core.models.device import Device
from a11yadbui.core.models.log_entry import LogEntry
from a11yadbui.core.state.application_state import ApplicationState
from a11yadbui.presentation.tabs.logcat_tab import LogcatTab
from tests.mocks.fake_adb import FakeAdbClient


@pytest.fixture(scope="module")
def qapp() -> QApplication:
    app = QApplication.instance()
    if not isinstance(app, QApplication):
        app = QApplication([])
    return app


def _create_logcat_tab(
    device_connected: bool = True,
    stream_lines: list[str] | None = None,
) -> tuple[LogcatTab, LogcatManager, EventBus, ApplicationState]:
    serial = "emulator-5554"
    device = Device(
        serial=serial,
        state=DeviceState.CONNECTED if device_connected else DeviceState.DISCONNECTED,
        model="sdk_gphone",
    )
    dev_list = [device] if device_connected else []
    client = FakeAdbClient(devices=dev_list, stream_lines=stream_lines or [])
    event_bus = EventBus()
    state = ApplicationState(devices=dev_list, current_device=device if device_connected else None)
    op_manager = OperationManager(event_bus=event_bus, state=state)
    logcat_manager = LogcatManager(
        adb_client=client,
        operation_manager=op_manager,
        event_bus=event_bus,
        state=state,
        buffer_capacity=100,
    )
    device_manager = DeviceManager(adb_client=client, event_bus=event_bus, state=state)

    tab = LogcatTab(
        logcat_manager=logcat_manager,
        device_manager=device_manager,
        event_bus=event_bus,
    )
    return tab, logcat_manager, event_bus, state


def test_logcat_tab_initial_ui_state(qapp: QApplication) -> None:
    """Verify initial UI controls, mnemonics, and accessibility attributes."""
    tab, _, _, _ = _create_logcat_tab(device_connected=True)

    assert "emulator-5554" in tab.device_banner.text()
    assert tab.start_btn.isEnabled()
    assert not tab.stop_btn.isEnabled()
    assert tab.clear_btn.isEnabled()
    assert tab.export_btn.isEnabled()
    assert tab.autoscroll_cb.isChecked()

    assert tab.log_edit.isReadOnly()
    assert tab.log_edit.accessibleName() == "Logcat output console"
    assert tab.level_combo.count() == 6


def test_logcat_tab_no_device_disables_start(qapp: QApplication) -> None:
    """Verify Start button is disabled when no device is connected."""
    tab, _, _, _ = _create_logcat_tab(device_connected=False)
    assert not tab.start_btn.isEnabled()
    assert "No connected device" in tab.device_banner.text()


def test_logcat_tab_start_and_stop_flow(qapp: QApplication) -> None:
    """Verify clicking Start Logcat and Stop Logcat manages buttons and streaming."""
    import time

    def _long_stream(command, target_device=None, cancellation_token=None):  # type: ignore[no-untyped-def]
        while cancellation_token and not cancellation_token.is_cancelled:
            yield "09-25 00:00:00.000 1 2 I Tag: message\n"
            time.sleep(0.02)

    tab, manager, _, _ = _create_logcat_tab(device_connected=True)
    manager.adb_client.stream_command = _long_stream  # type: ignore[assignment]

    tab.start_btn.click()
    assert not tab.start_btn.isEnabled()
    assert tab.stop_btn.isEnabled()
    assert manager.is_streaming

    tab.stop_btn.click()
    assert not manager.is_streaming
    assert tab.start_btn.isEnabled()
    assert not tab.stop_btn.isEnabled()


def test_logcat_tab_display_and_filtering(qapp: QApplication) -> None:
    """Verify receiving log entries, batch flushing, and filtering updates output."""
    tab, manager, _, _ = _create_logcat_tab(device_connected=True)

    e1 = LogEntry(
        timestamp="09-25 00:00:01.000",
        level=LogLevel.INFO,
        tag="TagA",
        pid=100,
        tid=200,
        message="Info message 1",
    )
    e2 = LogEntry(
        timestamp="09-25 00:00:02.000",
        level=LogLevel.ERROR,
        tag="TagB",
        pid=101,
        tid=201,
        message="Error message 2",
    )

    manager.buffer.extend([e1, e2])
    tab._signal_bridge.entries_received.emit([e1, e2])
    tab._flush_incoming_queue()

    output_text = tab.log_edit.toPlainText()
    assert "Info message 1" in output_text
    assert "Error message 2" in output_text

    # Change level filter to ERROR
    tab.level_combo.setCurrentIndex(4)  # ERROR
    filtered_text = tab.log_edit.toPlainText()
    assert "Error message 2" in filtered_text
    assert "Info message 1" not in filtered_text

    # Reset level filter and test Tag filter
    tab.level_combo.setCurrentIndex(0)  # All
    tab.tag_edit.setText("TagA")
    tag_filtered = tab.log_edit.toPlainText()
    assert "Info message 1" in tag_filtered
    assert "Error message 2" not in tag_filtered


def test_logcat_tab_clear_logs(qapp: QApplication) -> None:
    """Verify Clear Logs button clears both widget text and manager buffer."""
    tab, manager, _, _ = _create_logcat_tab(device_connected=True)
    e = LogEntry(
        timestamp="09-25 00:00:01.000",
        level=LogLevel.INFO,
        tag="TagA",
        pid=100,
        tid=200,
        message="Test message",
    )
    manager.buffer.append(e)
    tab._signal_bridge.entries_received.emit([e])
    tab._flush_incoming_queue()

    assert "Test message" in tab.log_edit.toPlainText()
    tab.clear_btn.click()
    assert tab.log_edit.toPlainText() == ""
    assert manager.buffer.count() == 0


def test_logcat_tab_export_dialog(qapp: QApplication, tmp_path: Path) -> None:
    """Verify Export Logs prompts file dialog and saves filtered entries."""
    tab, manager, _, _ = _create_logcat_tab(device_connected=True)
    e = LogEntry(
        timestamp="09-25 00:00:01.000",
        level=LogLevel.WARNING,
        tag="TagExport",
        pid=555,
        tid=666,
        message="Export this line",
    )
    manager.buffer.append(e)

    export_file = tmp_path / "saved_logcat.txt"
    with patch(
        "PySide6.QtWidgets.QFileDialog.getSaveFileName",
        return_value=(str(export_file), "Text Files (*.txt)"),
    ):
        tab.export_btn.click()

    assert export_file.exists()
    assert "Export this line" in export_file.read_text(encoding="utf-8")


def test_logcat_tab_device_disconnected_event(qapp: QApplication) -> None:
    """Verify device disconnected event updates banner and status."""
    tab, _, event_bus, state = _create_logcat_tab(device_connected=True)

    # Disconnect current device
    state.current_device = None
    event_bus.publish(CurrentDeviceChangedEvent(device=None))
    event_bus.publish(DeviceDisconnectedEvent(serial="emulator-5554"))

    assert not tab.start_btn.isEnabled()
    assert "No connected device" in tab.device_banner.text()


def test_logcat_tab_performance_and_queue_capping(qapp: QApplication) -> None:
    """Verify flush timer interval is 250ms, block count is bounded to 1000,
    and queue caps at 2000.
    """
    tab, _, _, _ = _create_logcat_tab(device_connected=True)

    assert tab._flush_timer.interval() == 250
    assert tab.log_edit.maximumBlockCount() == 1000

    # Emit 2500 entries in bulk
    bulk_entries = [
        LogEntry(
            timestamp="09-25 00:00:01.000",
            level=LogLevel.DEBUG,
            tag="PerfTag",
            pid=1000,
            tid=1001,
            message=f"Log line {i}",
        )
        for i in range(2500)
    ]
    tab._signal_bridge.entries_received.emit(bulk_entries)

    # Queue must be bounded to 2000
    assert len(tab._incoming_queue) == 2000

    # Flush queue to view
    tab._flush_incoming_queue()
    assert len(tab._incoming_queue) == 0

    # The text view should display without throwing errors and vertical scrollbar should be at max
    scrollbar = tab.log_edit.verticalScrollBar()
    assert scrollbar is not None
    assert scrollbar.value() == scrollbar.maximum()
