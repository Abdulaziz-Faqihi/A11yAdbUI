"""Unit tests for ScreenManager application service."""

from pathlib import Path

import pytest

from a11yadbui.application.managers.operation_manager import OperationManager
from a11yadbui.application.managers.screen_manager import PNG_HEADER, ScreenManager
from a11yadbui.application.services.operation_worker import OperationTaskContext
from a11yadbui.core.enums.device_state import DeviceState
from a11yadbui.core.events.event_bus import EventBus
from a11yadbui.core.interfaces.adb import AdbResult
from a11yadbui.core.models.device import Device
from a11yadbui.core.models.screen_models import RecordingResult, ScreenshotResult
from a11yadbui.core.operations.cancellation import CancellationToken
from a11yadbui.core.state.application_state import ApplicationState
from tests.mocks.fake_adb import FakeAdbClient


def _setup_screen_manager(
    responses: dict[str, AdbResult] | None = None,
    device_state: DeviceState = DeviceState.CONNECTED,
) -> tuple[ScreenManager, FakeAdbClient, ApplicationState, OperationManager]:
    state = ApplicationState()
    device = Device(serial="device-123", state=device_state, model="Pixel 7")
    state.devices = [device]
    state.current_device = device

    event_bus = EventBus()
    op_manager = OperationManager(event_bus=event_bus, state=state)
    adb_client = FakeAdbClient(devices=[device], responses=responses)
    manager = ScreenManager(
        adb_client=adb_client,
        operation_manager=op_manager,
        event_bus=event_bus,
        state=state,
    )
    return manager, adb_client, state, op_manager


def test_take_screenshot_direct_stream_success() -> None:
    fake_png = PNG_HEADER + b"\x00\x00\x00\rIHDRtest"
    responses = {
        "exec-out screencap -p": AdbResult(
            exit_code=0, stdout="", stderr="", stdout_bytes=fake_png
        ),
    }
    manager, adb_client, _, _ = _setup_screen_manager(responses=responses)

    result = manager.take_screenshot("device-123")
    assert result.success is True
    assert isinstance(result.data, ScreenshotResult)
    assert result.data.data == fake_png
    assert any(cmd.command == "exec-out" for cmd in adb_client.executed_commands)


def test_take_screenshot_fallback_to_pull_and_cleanup(tmp_path: Path, monkeypatch: object) -> None:
    # exec-out fails or returns non-png
    fake_png = PNG_HEADER + b"fallback_png_data"

    def fake_execute(
        command: object,
        target_device: str | None = None,
        timeout: float | None = None,
        cancellation_token: CancellationToken | None = None,
        binary: bool = False,
    ) -> AdbResult:
        cmd_str = f"{getattr(command, 'command', '')} {' '.join(getattr(command, 'arguments', []))}"
        if "exec-out" in cmd_str:
            return AdbResult(exit_code=1, stdout="", stderr="unsupported", stdout_bytes=b"")
        if "screencap -p" in cmd_str:
            return AdbResult(exit_code=0, stdout="", stderr="")
        if "pull" in cmd_str:
            args = getattr(command, "arguments", [])
            dest_file = Path(args[1])
            dest_file.write_bytes(fake_png)
            return AdbResult(exit_code=0, stdout="1 file pulled", stderr="")
        if "rm -f" in cmd_str:
            return AdbResult(exit_code=0, stdout="", stderr="")
        return AdbResult(exit_code=0, stdout="", stderr="")

    manager, adb_client, _, _ = _setup_screen_manager()
    adb_client.execute_command = fake_execute  # type: ignore

    result = manager.take_screenshot("device-123")
    assert result.success is True
    assert isinstance(result.data, ScreenshotResult)
    assert result.data.data == fake_png


def test_take_screenshot_device_not_connected() -> None:
    manager, _, state, _ = _setup_screen_manager()
    state.current_device = None

    result = manager.take_screenshot("nonexistent")
    assert result.success is False
    assert "not connected" in result.error_message.lower()


def test_take_screenshot_cancellation() -> None:
    token = CancellationToken()
    token.cancel()
    manager, _, _, _ = _setup_screen_manager()

    result = manager.take_screenshot("device-123", cancellation_token=token)
    assert result.success is False
    assert result.error is not None and result.error.is_cancelled is True


def test_save_screenshot(tmp_path: Path) -> None:
    manager, _, _, _ = _setup_screen_manager()
    target_file = tmp_path / "subdir" / "screenshot.png"
    fake_png = PNG_HEADER + b"data"

    result = manager.save_screenshot(fake_png, target_file)
    assert result.success is True
    assert target_file.exists()
    assert target_file.read_bytes() == fake_png


def test_start_screen_recording_success(tmp_path: Path) -> None:
    local_target = tmp_path / "test_recording.mp4"

    def fake_execute(
        command: object,
        target_device: str | None = None,
        timeout: float | None = None,
        cancellation_token: CancellationToken | None = None,
        binary: bool = False,
    ) -> AdbResult:
        cmd_str = f"{getattr(command, 'command', '')} {' '.join(getattr(command, 'arguments', []))}"
        if "screenrecord" in cmd_str:
            return AdbResult(exit_code=0, stdout="", stderr="")
        if "pull" in cmd_str:
            args = getattr(command, "arguments", [])
            dest = Path(args[1])
            dest.write_bytes(b"dummy_mp4_video_data_bytes")
            return AdbResult(exit_code=0, stdout="pulled", stderr="")
        if "rm -f" in cmd_str:
            return AdbResult(exit_code=0, stdout="", stderr="")
        return AdbResult(exit_code=0, stdout="", stderr="")

    manager, adb_client, _, _ = _setup_screen_manager()
    adb_client.execute_command = fake_execute  # type: ignore

    res = manager.start_screen_recording("device-123", local_target, time_limit=10)
    assert res.success is True
    assert isinstance(res.data, RecordingResult)
    assert res.data.local_path == local_target
    assert res.data.cleanup_succeeded is True
    assert local_target.exists()


def test_start_screen_recording_cleanup_failed_reports_status(tmp_path: Path) -> None:
    local_target = tmp_path / "test_recording.mp4"

    def fake_execute(
        command: object,
        target_device: str | None = None,
        timeout: float | None = None,
        cancellation_token: CancellationToken | None = None,
        binary: bool = False,
    ) -> AdbResult:
        cmd_str = f"{getattr(command, 'command', '')} {' '.join(getattr(command, 'arguments', []))}"
        if "screenrecord" in cmd_str:
            return AdbResult(exit_code=0, stdout="", stderr="")
        if "pull" in cmd_str:
            dest = Path(getattr(command, "arguments", [])[1])
            dest.write_bytes(b"dummy_mp4_video_bytes")
            return AdbResult(exit_code=0, stdout="pulled", stderr="")
        if "rm -f" in cmd_str:
            return AdbResult(exit_code=1, stdout="", stderr="permission denied")
        return AdbResult(exit_code=0, stdout="", stderr="")

    manager, adb_client, _, _ = _setup_screen_manager()
    adb_client.execute_command = fake_execute  # type: ignore

    res = manager.start_screen_recording("device-123", local_target)
    assert res.success is True
    assert isinstance(res.data, RecordingResult)
    assert res.data.cleanup_succeeded is False
    assert "could not be removed" in res.data.message


def test_start_screen_recording_device_disconnect(tmp_path: Path) -> None:
    local_target = tmp_path / "test_recording.mp4"

    manager, adb_client, state, _ = _setup_screen_manager()

    def fake_execute(
        command: object,
        target_device: str | None = None,
        timeout: float | None = None,
        cancellation_token: CancellationToken | None = None,
        binary: bool = False,
    ) -> AdbResult:
        cmd_str = f"{getattr(command, 'command', '')} {' '.join(getattr(command, 'arguments', []))}"
        if "screenrecord" in cmd_str:
            # Simulate device disconnection while screenrecord was running
            state.devices.clear()
            state.current_device = None
            return AdbResult(exit_code=-1, stdout="", stderr="error: device disconnected")

        return AdbResult(exit_code=0, stdout="", stderr="")

    adb_client.execute_command = fake_execute  # type: ignore

    res = manager.start_screen_recording("device-123", local_target)
    assert res.success is False
    assert "disconnected" in res.error_message.lower()


def test_start_screen_recording_cancellation(tmp_path: Path) -> None:
    local_target = tmp_path / "test_recording.mp4"
    token = CancellationToken()

    manager, adb_client, _, op_manager = _setup_screen_manager()

    def fake_execute(
        command: object,
        target_device: str | None = None,
        timeout: float | None = None,
        cancellation_token: CancellationToken | None = None,
        binary: bool = False,
    ) -> AdbResult:
        cmd_str = f"{getattr(command, 'command', '')} {' '.join(getattr(command, 'arguments', []))}"
        if "screenrecord" in cmd_str:
            token.cancel()
            return AdbResult(exit_code=-1, stdout="", stderr="cancelled")
        if "rm -f" in cmd_str:
            return AdbResult(exit_code=0, stdout="", stderr="")
        return AdbResult(exit_code=0, stdout="", stderr="")

    adb_client.execute_command = fake_execute  # type: ignore

    ctx = OperationTaskContext(operation_id="op1", cancellation_token=token, _manager=op_manager)
    res = manager.start_screen_recording("device-123", local_target, task_context=ctx)
    assert res.success is False
    assert res.error is not None and res.error.is_cancelled is True


def test_stop_screen_recording() -> None:
    manager, adb_client, _, _ = _setup_screen_manager()
    manager.stop_screen_recording("device-123")
    assert any(
        cmd.command == "shell" and "pkill" in cmd.arguments for cmd in adb_client.executed_commands
    )


def test_stop_screen_recording_targets_only_our_recording() -> None:
    manager, adb_client, _, _ = _setup_screen_manager()
    manager._active_recordings["device-123"] = "/data/local/tmp/a11y_record_abcd1234.mp4"
    manager.stop_screen_recording("device-123")
    pkill = next(c for c in adb_client.executed_commands if "pkill" in c.arguments)
    assert "a11y_record_abcd1234.mp4" in pkill.arguments[-1]


def test_recording_uses_private_device_temp_dir(tmp_path: Path) -> None:
    manager, adb_client, _, op_manager = _setup_screen_manager()
    token = CancellationToken()
    ctx = OperationTaskContext(operation_id="op1", cancellation_token=token, _manager=op_manager)
    manager.start_screen_recording("device-123", tmp_path / "out.mp4", task_context=ctx)
    record_cmd = next(c for c in adb_client.executed_commands if "screenrecord" in c.arguments)
    assert record_cmd.arguments[-1].startswith("/data/local/tmp/")
    assert not any("/sdcard" in " ".join(c.arguments) for c in adb_client.executed_commands)


def test_screenshot_fallback_cleans_device_file_even_if_pull_fails() -> None:
    manager, adb_client, _, _ = _setup_screen_manager()

    def fake_execute(
        command: object,
        target_device: str | None = None,
        timeout: float | None = None,
        cancellation_token: CancellationToken | None = None,
        binary: bool = False,
    ) -> AdbResult:
        adb_client.executed_commands.append(command)  # type: ignore[arg-type]
        name = getattr(command, "command", "")
        if name == "exec-out":
            return AdbResult(exit_code=1, stdout="", stderr="unsupported", stdout_bytes=b"")
        if name == "pull":
            raise RuntimeError("transfer crashed")
        return AdbResult(exit_code=0, stdout="", stderr="")

    adb_client.execute_command = fake_execute  # type: ignore
    with pytest.raises(RuntimeError):
        manager.take_screenshot("device-123")
    assert any(
        c.command == "shell" and c.arguments[:2] == ["rm", "-f"]
        for c in adb_client.executed_commands
    )
