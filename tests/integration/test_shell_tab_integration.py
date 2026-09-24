"""Headless Qt integration tests for ShellTab."""

import time
from pathlib import Path

from PySide6.QtWidgets import QApplication

from a11yadbui.application.managers.command_manager import CommandManager
from a11yadbui.application.managers.device_manager import DeviceManager
from a11yadbui.application.managers.operation_manager import OperationManager
from a11yadbui.core.enums.device_state import DeviceState
from a11yadbui.core.events.event import CurrentDeviceChangedEvent
from a11yadbui.core.events.event_bus import EventBus
from a11yadbui.core.interfaces.adb import AdbResult
from a11yadbui.core.models.device import Device
from a11yadbui.core.state.application_state import ApplicationState
from a11yadbui.presentation.tabs.shell_tab import ShellTab
from tests.mocks.fake_adb import FakeAdbClient


def _get_qapp() -> QApplication:
    app = QApplication.instance()
    if app is None:
        return QApplication([])
    assert isinstance(app, QApplication)
    return app


def test_shell_tab_initial_no_device_state(tmp_path: Path) -> None:
    _get_qapp()
    state = ApplicationState()
    event_bus = EventBus()
    adb = FakeAdbClient(devices=[])
    op_manager = OperationManager(event_bus=event_bus, state=state)
    cmd_manager = CommandManager(
        adb_client=adb,
        operation_manager=op_manager,
        event_bus=event_bus,
        state=state,
    )
    tab = ShellTab(
        command_manager=cmd_manager,
        device_manager=None,
        operation_manager=op_manager,
        event_bus=event_bus,
    )

    assert tab.accessibleName() == "Shell Tab"
    assert tab.radio_adb.isChecked()
    assert tab.btn_execute.isEnabled()  # Host commands can still run
    assert not tab.btn_cancel.isEnabled()

    # Switch to shell mode without device
    tab.radio_shell.setChecked(True)
    _get_qapp().processEvents()
    assert not tab.btn_execute.isEnabled()
    assert "No device connected" in tab.device_info_label.text()


def test_shell_tab_device_connection_enables_shell_mode() -> None:
    _get_qapp()
    state = ApplicationState()
    event_bus = EventBus()
    device = Device(serial="test-device-1", state=DeviceState.CONNECTED, model="Pixel 7")

    adb = FakeAdbClient(devices=[device])
    op_manager = OperationManager(event_bus=event_bus, state=state)
    dev_manager = DeviceManager(adb_client=adb, event_bus=event_bus, state=state)
    cmd_manager = CommandManager(
        adb_client=adb,
        operation_manager=op_manager,
        event_bus=event_bus,
        state=state,
    )
    tab = ShellTab(
        command_manager=cmd_manager,
        device_manager=dev_manager,
        operation_manager=op_manager,
        event_bus=event_bus,
    )

    tab.radio_shell.setChecked(True)
    _get_qapp().processEvents()
    assert not tab.btn_execute.isEnabled()

    # Device connects
    state.devices = [device]
    event_bus.publish(CurrentDeviceChangedEvent(device=device))
    _get_qapp().processEvents()

    assert tab.btn_execute.isEnabled()
    assert "test-device-1" in tab.device_info_label.text()


def test_shell_tab_execute_adb_command(tmp_path: Path) -> None:
    _get_qapp()
    responses = {
        "devices": AdbResult(
            exit_code=0,
            stdout="List of devices attached\nemulator-5554   device",
            stderr="",
        ),
    }

    state = ApplicationState()
    event_bus = EventBus()
    adb = FakeAdbClient(responses=responses)
    op_manager = OperationManager(event_bus=event_bus, state=state)
    cmd_manager = CommandManager(
        adb_client=adb,
        operation_manager=op_manager,
        event_bus=event_bus,
        state=state,
    )
    tab = ShellTab(
        command_manager=cmd_manager,
        device_manager=None,
        operation_manager=op_manager,
        event_bus=event_bus,
    )

    tab.input_edit.setPlainText("adb devices")
    tab.on_execute_clicked()

    # Wait for operation worker thread
    start_time = time.time()
    while op_manager.has_active_operation() and time.time() - start_time < 3.0:
        _get_qapp().processEvents()
        time.sleep(0.05)

    _get_qapp().processEvents()

    output_text = tab.output_edit.toPlainText()
    assert "[ADB Console] adb devices" in output_text
    assert "List of devices attached" in output_text
    assert "Status: Success" in output_text
    assert "Exit Code: 0" in output_text
    assert "Command finished with exit code 0" in tab.status_label.text()


def test_shell_tab_execute_android_shell_command(tmp_path: Path) -> None:
    _get_qapp()
    responses = {
        "shell getprop ro.product.model": AdbResult(
            exit_code=0,
            stdout="Pixel 7 Pro",
            stderr="",
        ),
    }

    state = ApplicationState()
    event_bus = EventBus()
    device = Device(serial="test-device-1", state=DeviceState.CONNECTED, model="Pixel 7 Pro")
    state.devices = [device]
    state.current_device = device

    adb = FakeAdbClient(devices=[device], responses=responses)
    op_manager = OperationManager(event_bus=event_bus, state=state)
    cmd_manager = CommandManager(
        adb_client=adb,
        operation_manager=op_manager,
        event_bus=event_bus,
        state=state,
    )
    tab = ShellTab(
        command_manager=cmd_manager,
        device_manager=None,
        operation_manager=op_manager,
        event_bus=event_bus,
    )
    tab._set_current_device(device)
    tab.radio_shell.setChecked(True)
    _get_qapp().processEvents()

    tab.input_edit.setPlainText("getprop ro.product.model")
    tab.on_execute_clicked()

    # Wait for execution
    start_time = time.time()
    while op_manager.has_active_operation() and time.time() - start_time < 3.0:
        _get_qapp().processEvents()
        time.sleep(0.05)

    _get_qapp().processEvents()

    output_text = tab.output_edit.toPlainText()
    assert "[Android Shell] getprop ro.product.model" in output_text
    assert "Pixel 7 Pro" in output_text
    assert "Status: Success" in output_text


def test_shell_tab_clear_actions() -> None:
    _get_qapp()
    tab = ShellTab()
    tab.input_edit.setPlainText("some command")
    tab.output_edit.setPlainText("some output text")

    tab.on_clear_input_clicked()
    assert tab.input_edit.toPlainText() == ""

    tab.on_clear_output_clicked()
    assert tab.output_edit.toPlainText() == ""


def test_shell_tab_device_disconnect_during_execution() -> None:
    _get_qapp()
    state = ApplicationState()
    event_bus = EventBus()
    device = Device(serial="test-device-1", state=DeviceState.CONNECTED, model="Pixel 7 Pro")
    state.devices = [device]
    state.current_device = device

    op_manager = OperationManager(event_bus=event_bus, state=state)
    cmd_manager = CommandManager(
        adb_client=FakeAdbClient(devices=[device]),
        operation_manager=op_manager,
        event_bus=event_bus,
        state=state,
    )
    tab = ShellTab(
        command_manager=cmd_manager,
        device_manager=None,
        operation_manager=op_manager,
        event_bus=event_bus,
    )
    tab._set_current_device(device)

    # Set active operation ID simulating ongoing execution
    tab._current_op_id = "op_test_123"

    # Disconnect device
    event_bus.publish(CurrentDeviceChangedEvent(device=None))
    _get_qapp().processEvents()

    assert tab._current_op_id is None
    assert "Device disconnected during command execution" in tab.output_edit.toPlainText()
    assert "Device disconnected" in tab.status_label.text()
