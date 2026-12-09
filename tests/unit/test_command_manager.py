"""Unit tests for CommandManager application service."""

import pytest

from a11yadbui.application.managers.command_manager import CommandManager
from a11yadbui.application.managers.operation_manager import OperationManager
from a11yadbui.core.enums.command_mode import CommandMode
from a11yadbui.core.enums.device_state import DeviceState
from a11yadbui.core.events.event_bus import EventBus
from a11yadbui.core.interfaces.adb import AdbResult
from a11yadbui.core.models.device import Device
from a11yadbui.core.operations.cancellation import CancellationToken
from a11yadbui.core.state.application_state import ApplicationState
from tests.mocks.fake_adb import FakeAdbClient


def _setup_command_manager(
    responses: dict[str, AdbResult] | None = None,
    with_device: bool = True,
) -> tuple[CommandManager, FakeAdbClient, ApplicationState]:
    state = ApplicationState()
    device = (
        Device(serial="test-device-1", state=DeviceState.CONNECTED, model="Pixel 7")
        if with_device
        else None
    )
    if device:
        state.devices = [device]
        state.current_device = device

    event_bus = EventBus()
    op_manager = OperationManager(event_bus=event_bus, state=state)
    adb = FakeAdbClient(devices=[device] if device else [], responses=responses)
    manager = CommandManager(
        adb_client=adb,
        operation_manager=op_manager,
        event_bus=event_bus,
        state=state,
    )
    return manager, adb, state


def test_parse_adb_command_variations() -> None:
    manager, _, _ = _setup_command_manager()

    # 1. adb devices
    cmd, req_dev = manager.parse_adb_command("adb devices")
    assert cmd.command == "devices"
    assert cmd.arguments == []
    assert req_dev is False

    # 2. devices (without adb prefix)
    cmd, req_dev = manager.parse_adb_command("devices")
    assert cmd.command == "devices"
    assert req_dev is False

    # 3. Explicit -s target device
    cmd, req_dev = manager.parse_adb_command("adb -s device-999 install app.apk")
    assert cmd.command == "install"
    assert cmd.target_device == "device-999"
    assert cmd.arguments == ["app.apk"]
    assert req_dev is True

    # 4. Default serial fallback for device commands
    cmd, req_dev = manager.parse_adb_command("reboot", default_serial="default-phone")
    assert cmd.command == "reboot"
    assert cmd.target_device == "default-phone"
    assert req_dev is True

    # 5. Quotes and spaces
    cmd, req_dev = manager.parse_adb_command('push "my folder/file.txt" "/sdcard/my docs/"')
    assert cmd.command == "push"
    assert cmd.arguments == ["my folder/file.txt", "/sdcard/my docs/"]


def test_parse_adb_command_errors() -> None:
    manager, _, _ = _setup_command_manager()

    with pytest.raises(ValueError, match="cannot be empty"):
        manager.parse_adb_command("")

    with pytest.raises(ValueError, match="Missing ADB subcommand"):
        manager.parse_adb_command("adb")

    with pytest.raises(ValueError, match="Invalid command syntax"):
        manager.parse_adb_command('adb install "unclosed quote')


def test_execute_adb_command_global_without_device() -> None:
    responses = {
        "version": AdbResult(exit_code=0, stdout="Android Debug Bridge version 1.0.41", stderr=""),
    }
    manager, adb, _ = _setup_command_manager(responses=responses, with_device=False)

    res = manager.execute_adb_command("adb version")
    assert res.success is True
    assert res.mode == CommandMode.ADB_CONSOLE
    assert "1.0.41" in res.stdout


def test_execute_adb_command_device_required_missing_device() -> None:
    manager, _, _ = _setup_command_manager(with_device=False)

    res = manager.execute_adb_command("adb reboot")
    assert res.success is False
    assert "requires a connected Android device" in res.stderr


def test_execute_adb_command_cancellation() -> None:
    token = CancellationToken()
    token.cancel()
    manager, _, _ = _setup_command_manager()

    res = manager.execute_adb_command("adb shell getprop", cancellation_token=token)
    assert res.success is False
    assert res.is_cancelled is True


def test_execute_shell_command_safe_mode_success() -> None:
    responses = {
        "shell pm list packages": AdbResult(
            exit_code=0, stdout="package:com.example.app", stderr=""
        ),
    }
    manager, adb, _ = _setup_command_manager(responses=responses)

    res = manager.execute_shell_command("pm list packages", serial="test-device-1")
    assert res.success is True
    assert res.mode == CommandMode.ANDROID_SHELL
    assert "package:com.example.app" in res.stdout
    assert any(cmd.command == "shell" for cmd in adb.executed_commands)


def test_execute_shell_command_safe_mode_rejects_metacharacters() -> None:
    manager, _, _ = _setup_command_manager()

    # Piping requires advanced mode
    res = manager.execute_shell_command("cat /proc/cpuinfo | grep Processor", advanced_mode=False)
    assert res.success is False
    assert "Advanced Mode" in res.stderr

    # Redirection requires advanced mode
    res2 = manager.execute_shell_command("ls /sdcard > /sdcard/out.txt", advanced_mode=False)
    assert res2.success is False
    assert "Advanced Mode" in res2.stderr


def test_execute_shell_command_advanced_mode_allowed() -> None:
    responses = {
        "shell cat /proc/cpuinfo | grep Processor": AdbResult(
            exit_code=0, stdout="Processor: AArch64", stderr=""
        ),
    }
    manager, adb, _ = _setup_command_manager(responses=responses)

    res = manager.execute_shell_command(
        "cat /proc/cpuinfo | grep Processor",
        serial="test-device-1",
        advanced_mode=True,
    )
    assert res.success is True
    assert "AArch64" in res.stdout


def test_execute_shell_command_no_device() -> None:
    manager, _, _ = _setup_command_manager(with_device=False)

    res = manager.execute_shell_command("getprop")
    assert res.success is False
    assert "requires an active connected Android device" in res.stderr



def test_safe_shell_mode_quotes_each_argument_for_device_shell() -> None:
    """Safe mode must preserve argument boundaries through adb's string joining."""
    manager, adb, _ = _setup_command_manager()

    result = manager.execute_shell_command('ls "My Folder" *.txt', serial="test-device-1")

    assert result.success
    sent = adb.executed_commands[-1]
    assert sent.command == "shell"
    assert sent.arguments == ["ls", "'My Folder'", "'*.txt'"]
