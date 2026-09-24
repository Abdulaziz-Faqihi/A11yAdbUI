"""Tests for core domain models and data structures."""

from a11yadbui.core.commands.adb_command import AdbCommand
from a11yadbui.core.enums.device_state import DeviceState
from a11yadbui.core.enums.operation_status import OperationStatus
from a11yadbui.core.errors.adb_error import A11yAdbError, AdbExecutionError
from a11yadbui.core.interfaces.adb import AdbResult, ProcessResult
from a11yadbui.core.models.device import Device
from a11yadbui.core.operations.operation import Operation
from a11yadbui.core.state.application_state import ApplicationState


def test_device_creation_defaults() -> None:
    """Verify Device model creation with defaults and custom attributes."""
    device = Device(serial="device-1234")
    assert device.serial == "device-1234"
    assert device.state == DeviceState.UNKNOWN
    assert device.model is None
    assert device.manufacturer is None
    assert device.android_version is None
    assert device.sdk_version is None
    assert device.connection_type is None

    full_device = Device(
        serial="emulator-5554",
        state=DeviceState.CONNECTED,
        model="Pixel 8",
        manufacturer="Google",
        android_version="14",
        sdk_version="34",
        connection_type="usb",
    )
    assert full_device.state == DeviceState.CONNECTED
    assert full_device.model == "Pixel 8"


def test_operation_creation_defaults() -> None:
    """Verify Operation model creation with defaults and state transitions."""
    op = Operation(id="op-1", type="install_apk")
    assert op.id == "op-1"
    assert op.type == "install_apk"
    assert op.status == OperationStatus.PENDING
    assert op.progress is None
    assert op.message == ""
    assert not op.cancellable
    assert not op.cancellation_requested
    assert op.result is None
    assert op.error is None

    op.status = OperationStatus.RUNNING
    op.progress = 50
    op.message = "Installing package..."
    assert op.status == OperationStatus.RUNNING
    assert op.progress == 50


def test_application_state_defaults() -> None:
    """Verify ApplicationState initializes with centralized architectural defaults."""
    state = ApplicationState()
    assert state.devices == []
    assert state.current_device is None
    assert state.adb_status == "unknown"
    assert state.active_operations == []
    assert state.settings == {}
    assert state.application_status == "ready"


def test_adb_command_and_results() -> None:
    """Verify AdbCommand, ProcessResult, and AdbResult models."""
    cmd = AdbCommand(command="install", arguments=["app.apk"], target_device="device-1")
    assert cmd.command == "install"
    assert cmd.arguments == ["app.apk"]
    assert cmd.target_device == "device-1"

    proc_res = ProcessResult(exit_code=0, stdout="Success", stderr="")
    assert proc_res.success is True

    proc_fail = ProcessResult(exit_code=1, stdout="", stderr="Error")
    assert proc_fail.success is False

    adb_res = AdbResult(exit_code=0, stdout="Success", stderr="")
    assert adb_res.success is True


def test_domain_errors() -> None:
    """Verify domain error types and attributes."""
    err = AdbExecutionError(
        message="Device unauthorized",
        command="adb devices",
        exit_code=1,
        stderr="device unauthorized",
    )
    assert isinstance(err, A11yAdbError)
    assert err.command == "adb devices"
    assert err.exit_code == 1
    assert err.stderr == "device unauthorized"
