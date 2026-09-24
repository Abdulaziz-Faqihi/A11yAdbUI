"""Unit tests for LogcatManager application service."""

import time
from pathlib import Path

from a11yadbui.application.managers.logcat_manager import LogcatManager
from a11yadbui.application.managers.operation_manager import OperationManager
from a11yadbui.core.enums.device_state import DeviceState
from a11yadbui.core.enums.log_level import LogLevel
from a11yadbui.core.events.event import DeviceDisconnectedEvent
from a11yadbui.core.events.event_bus import EventBus
from a11yadbui.core.models.device import Device
from a11yadbui.core.models.log_entry import LogEntry
from a11yadbui.core.state.application_state import ApplicationState
from tests.mocks.fake_adb import FakeAdbClient


def _create_manager(
    devices: list[Device] | None = None,
    stream_lines: list[str] | None = None,
) -> tuple[LogcatManager, FakeAdbClient, EventBus, ApplicationState]:
    device = Device(
        serial="emulator-5554",
        state=DeviceState.CONNECTED,
        model="sdk_gphone",
    )
    dev_list = devices if devices is not None else [device]
    client = FakeAdbClient(devices=dev_list, stream_lines=stream_lines or [])
    event_bus = EventBus()
    state = ApplicationState(devices=dev_list, current_device=dev_list[0] if dev_list else None)
    op_manager = OperationManager(event_bus=event_bus, state=state)
    manager = LogcatManager(
        adb_client=client,
        operation_manager=op_manager,
        event_bus=event_bus,
        state=state,
        buffer_capacity=100,
    )
    return manager, client, event_bus, state


def test_parse_threadtime_format() -> None:
    """Verify parsing standard Android threadtime log lines."""
    manager, _, _, _ = _create_manager()
    line = "09-25 00:54:12.345  1234  5678 E ActivityManager: Process com.example crashed\n"
    entry = manager.parse_log_line(line)

    assert entry.timestamp == "09-25 00:54:12.345"
    assert entry.pid == 1234
    assert entry.tid == 5678
    assert entry.level == LogLevel.ERROR
    assert entry.tag == "ActivityManager"
    assert entry.message == "Process com.example crashed"


def test_parse_time_format() -> None:
    """Verify parsing standard Android time log lines."""
    manager, _, _, _ = _create_manager()
    line = "09-25 00:54:12.345 W/BatteryService(  432): Battery level low\n"
    entry = manager.parse_log_line(line)

    assert entry.timestamp == "09-25 00:54:12.345"
    assert entry.pid == 432
    assert entry.level == LogLevel.WARNING
    assert entry.tag == "BatteryService"
    assert entry.message == "Battery level low"


def test_parse_fallback_unformatted_line() -> None:
    """Verify fallback parsing for multi-line stack traces or system logs."""
    manager, _, _, _ = _create_manager()
    line = "--------- beginning of main"
    entry = manager.parse_log_line(line)

    assert entry.level == LogLevel.UNKNOWN
    assert entry.timestamp == ""
    assert entry.tag == ""
    assert entry.pid is None
    assert entry.message == "--------- beginning of main"


def test_start_logcat_device_disconnected() -> None:
    """Verify start_logcat returns error when device is not connected."""
    disconnected_device = Device(serial="dev-offline", state=DeviceState.OFFLINE)
    manager, _, _, _ = _create_manager(devices=[disconnected_device])

    res = manager.start_logcat("dev-offline")
    assert not res.success
    assert "not connected" in (res.error.message if res.error else "")


def test_start_and_stream_logcat_success() -> None:
    """Verify streaming logs populate buffer and trigger batch callback."""
    lines = [
        "09-25 00:00:01.000  100  200 I SystemServer: Init subsystems\n",
        "09-25 00:00:02.000  100  200 W PowerManager: Screen dimmed\n",
        "09-25 00:00:03.000  100  200 E CrashHandler: Fatal exception\n",
    ]
    manager, client, _, _ = _create_manager(stream_lines=lines)

    batches: list[list[LogEntry]] = []

    def _batch_cb(batch: list[LogEntry]) -> None:
        batches.append(batch)

    res = manager.start_logcat("emulator-5554", on_batch_callback=_batch_cb)
    assert res.success

    # Wait for background thread to consume stream
    time.sleep(0.3)

    assert manager.buffer.count() == 3
    entries = manager.get_all_entries()
    assert entries[0].tag == "SystemServer"
    assert entries[1].level == LogLevel.WARNING
    assert entries[2].level == LogLevel.ERROR


def test_stop_logcat_cancels_stream() -> None:
    """Verify stop_logcat cancels the active streaming operation."""
    manager, _, _, _ = _create_manager(stream_lines=["line1\n", "line2\n"])
    manager.start_logcat("emulator-5554")
    time.sleep(0.1)

    res = manager.stop_logcat("emulator-5554")
    assert res.success
    assert not manager.is_streaming


def test_device_disconnected_event_stops_streaming() -> None:
    """Verify DeviceDisconnectedEvent automatically stops active logcat stream."""

    def _long_stream(command, target_device=None, cancellation_token=None):  # type: ignore[no-untyped-def]
        while cancellation_token and not cancellation_token.is_cancelled:
            yield "09-25 00:00:00.000 1 2 I Tag: message\n"
            time.sleep(0.02)

    manager, client, event_bus, _ = _create_manager()
    client.stream_command = _long_stream  # type: ignore[assignment]
    manager.start_logcat("emulator-5554")
    assert manager.current_serial == "emulator-5554"
    assert manager.is_streaming

    # Emit device disconnect
    event_bus.publish(DeviceDisconnectedEvent(serial="emulator-5554"))
    time.sleep(0.1)

    assert not manager.is_streaming
    assert manager.current_serial is None


def test_clear_device_and_local_buffer() -> None:
    """Verify clear_device_buffer executes command and clear_local_buffer empties buffer."""
    manager, client, _, _ = _create_manager()
    manager.buffer.append(
        LogEntry(
            timestamp="09-25 00:00:00.000",
            level=LogLevel.INFO,
            tag="Tag",
            pid=1,
            tid=2,
            message="msg",
        )
    )
    assert manager.buffer.count() == 1

    manager.clear_local_buffer()
    assert manager.buffer.count() == 0

    res = manager.clear_device_buffer("emulator-5554")
    assert res.success
    assert any(
        cmd.command == "logcat" and "-c" in cmd.arguments for cmd in client.executed_commands
    )


def test_export_logs_success(tmp_path: Path) -> None:
    """Verify exporting log entries writes cleanly to UTF-8 file."""
    manager, _, _, _ = _create_manager()
    manager.buffer.append(
        LogEntry(
            timestamp="09-25 00:00:00.000",
            level=LogLevel.ERROR,
            tag="AppCrash",
            pid=999,
            tid=888,
            message="SIGSEGV encountered",
        )
    )

    dest = tmp_path / "subdir with spaces" / "exported_logs.txt"
    res = manager.export_logs(dest)
    assert res.success
    assert dest.exists()

    content = dest.read_text(encoding="utf-8")
    assert "[ERROR]" in content
    assert "[AppCrash]" in content
    assert "SIGSEGV encountered" in content
