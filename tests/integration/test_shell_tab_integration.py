"""Headless Qt integration tests for ShellTab."""

import time
from pathlib import Path

from PySide6.QtWidgets import QApplication

from a11yadbui.application.managers.command_manager import CommandManager
from a11yadbui.application.managers.device_manager import DeviceManager
from a11yadbui.application.managers.operation_manager import OperationManager
from a11yadbui.application.managers.settings_manager import SettingsManager
from a11yadbui.core.enums.device_state import DeviceState
from a11yadbui.core.events.event import CurrentDeviceChangedEvent
from a11yadbui.core.events.event_bus import EventBus
from a11yadbui.core.interfaces.adb import AdbResult
from a11yadbui.core.models.device import Device
from a11yadbui.core.models.settings import AppSettings
from a11yadbui.core.state.application_state import ApplicationState
from a11yadbui.infrastructure.settings.json_settings_repository import JsonSettingsRepository
from a11yadbui.presentation.tabs.shell_tab import ShellTab
from tests.mocks.fake_adb import FakeAdbClient, FakeAdbResolver, FakeProcessRunner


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
    while (
        op_manager.has_active_operation() or tab._current_op_id is not None
    ) and time.time() - start_time < 3.0:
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
    while (
        op_manager.has_active_operation() or tab._current_op_id is not None
    ) and time.time() - start_time < 3.0:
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


def test_command_input_edit_tab_navigation_and_shortcuts() -> None:
    """Verify CommandInputEdit moves focus on Tab/Shift+Tab without inserting tabs.

    Also verifies command execution on Ctrl+Enter and history recall.
    """
    from PySide6.QtCore import QEvent, Qt
    from PySide6.QtGui import QKeyEvent

    qapp = _get_qapp()
    tab = ShellTab()
    tab.show()
    tab.activateWindow()
    qapp.processEvents()

    input_edit = tab.input_edit
    assert input_edit.tabChangesFocus() is True

    # 1. Type some text and press Tab
    input_edit.setPlainText("adb version")
    input_edit.setFocus()
    qapp.processEvents()

    tab_event = QKeyEvent(
        QEvent.Type.KeyPress,
        Qt.Key.Key_Tab,
        Qt.KeyboardModifier.NoModifier,
    )
    input_edit.keyPressEvent(tab_event)
    qapp.processEvents()

    assert tab_event.isAccepted()
    assert "\t" not in input_edit.toPlainText()
    assert input_edit.toPlainText() == "adb version"
    assert tab.btn_execute.hasFocus()

    # 2. Shift+Tab from execute button or backtab from input
    input_edit.setFocus()
    qapp.processEvents()

    shift_tab_event = QKeyEvent(
        QEvent.Type.KeyPress,
        Qt.Key.Key_Backtab,
        Qt.KeyboardModifier.ShiftModifier,
    )
    input_edit.keyPressEvent(shift_tab_event)
    qapp.processEvents()

    assert shift_tab_event.isAccepted()
    assert "\t" not in input_edit.toPlainText()

    # 3. Ctrl+Enter and Enter emit execute_requested
    executed_count = 0

    def on_exec() -> None:
        nonlocal executed_count
        executed_count += 1

    input_edit.execute_requested.connect(on_exec)
    ctrl_enter_event = QKeyEvent(
        QEvent.Type.KeyPress,
        Qt.Key.Key_Return,
        Qt.KeyboardModifier.ControlModifier,
    )
    input_edit.keyPressEvent(ctrl_enter_event)

    assert ctrl_enter_event.isAccepted()
    assert executed_count == 1

    # Enter alone (no modifier) also emits execute_requested
    enter_event = QKeyEvent(
        QEvent.Type.KeyPress,
        Qt.Key.Key_Return,
        Qt.KeyboardModifier.NoModifier,
    )
    input_edit.keyPressEvent(enter_event)

    assert enter_event.isAccepted()
    assert executed_count == 2
    assert "\n" not in input_edit.toPlainText()

    # 4. Up / Down history navigation
    input_edit.history.add("echo hello")
    input_edit.history.add("echo world")
    input_edit.setPlainText("")

    up_event = QKeyEvent(
        QEvent.Type.KeyPress,
        Qt.Key.Key_Up,
        Qt.KeyboardModifier.NoModifier,
    )
    input_edit.keyPressEvent(up_event)
    assert input_edit.toPlainText() == "echo world"

    down_event = QKeyEvent(
        QEvent.Type.KeyPress,
        Qt.Key.Key_Down,
        Qt.KeyboardModifier.NoModifier,
    )
    input_edit.keyPressEvent(down_event)
    assert input_edit.toPlainText() == ""
    tab.close()


def test_shell_tab_adb_console_executes_host_commands_without_adb_prefix(tmp_path: Path) -> None:
    """Verify that in ADB Console mode, typing commands like 'devices' or 'version'
    without 'adb ' prefix routes to host ADB.
    """
    _get_qapp()
    responses = {
        "devices": AdbResult(
            exit_code=0,
            stdout="List of devices attached\nemulator-5554   device",
            stderr="",
        ),
        "version": AdbResult(
            exit_code=0,
            stdout="Android Debug Bridge version 1.0.41",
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

    assert tab.radio_adb.isChecked()

    # Test "devices" without "adb"
    tab.input_edit.setPlainText("devices")
    tab.on_execute_clicked()

    start_time = time.time()
    while (
        op_manager.has_active_operation() or tab._current_op_id is not None
    ) and time.time() - start_time < 3.0:
        _get_qapp().processEvents()
        time.sleep(0.05)

    _get_qapp().processEvents()

    output_text = tab.output_edit.toPlainText()
    assert "[ADB Console] devices" in output_text
    assert "List of devices attached" in output_text

    # Test "version" without "adb"
    tab.input_edit.setPlainText("version")
    tab.on_execute_clicked()

    start_time = time.time()
    while (
        op_manager.has_active_operation() or tab._current_op_id is not None
    ) and time.time() - start_time < 3.0:
        _get_qapp().processEvents()
        time.sleep(0.05)

    _get_qapp().processEvents()

    output_text = tab.output_edit.toPlainText()
    assert "[ADB Console] version" in output_text
    assert "Android Debug Bridge version 1.0.41" in output_text
    tab.close()


def test_shell_tab_detailed_accessible_descriptions_enabled_on_startup() -> None:
    """When enable_detailed_descriptions is True on startup, controls have full descriptions."""
    _get_qapp()
    tab = ShellTab(enable_detailed_descriptions=True)

    # Accessible descriptions must be populated
    assert tab.accessibleDescription() == "Execute ADB commands and access Android device shell."
    assert (
        tab.radio_adb.accessibleDescription() == "Execute ADB commands against the host or device"
    )
    assert tab.radio_shell.accessibleDescription() == (
        "Execute shell commands directly on the connected Android device"
    )
    assert tab.chk_advanced.accessibleDescription() == (
        "Enable compound commands, pipes, and redirection. Use caution."
    )
    assert tab.output_edit.accessibleDescription() == (
        "Displays execution output, standard output, errors, and exit codes."
    )
    assert tab.input_edit.accessibleDescription() == (
        "Enter command. Press Enter or Ctrl+Enter to execute, "
        "Up/Down arrow keys to navigate history."
    )
    assert tab.btn_execute.accessibleDescription() == (
        "Execute the current command. Shortcut: Enter or Ctrl+Enter."
    )
    assert tab.btn_cancel.accessibleDescription() == "Cancel the currently executing command."
    assert tab.btn_clear_input.accessibleDescription() == (
        "Clear text in the command input box. Shortcut: Ctrl+K."
    )
    assert tab.btn_clear_output.accessibleDescription() == (
        "Clear all text in the output console. Shortcut: Ctrl+L."
    )

    # Accessible names must be set
    assert tab.accessibleName() == "Shell Tab"
    assert tab.radio_adb.accessibleName() == "ADB Command Console mode"
    assert tab.radio_shell.accessibleName() == "Android Shell mode"
    assert tab.chk_advanced.accessibleName() == "Advanced Mode"
    assert tab.output_edit.accessibleName() == "Command Output Console"
    assert tab.input_edit.accessibleName() == "Command input"
    assert tab.btn_execute.accessibleName() == "Execute command"
    assert tab.btn_cancel.accessibleName() == "Cancel running command"
    assert tab.btn_clear_input.accessibleName() == "Clear command input"
    assert tab.btn_clear_output.accessibleName() == "Clear console output"

    # Mnemonics preserved
    assert tab.radio_adb.text() == "ADB Co&mmand Console"
    assert tab.radio_shell.text() == "Android S&hell"
    assert tab.chk_advanced.text() == "Ad&vanced Mode (Allow compound shell commands)"
    assert tab.btn_execute.text() == "E&xecute"
    assert tab.btn_cancel.text() == "Ca&ncel"
    assert tab.btn_clear_input.text() == "Clear &Input"
    assert tab.btn_clear_output.text() == "Clear &Output"
    tab.close()


def test_shell_tab_detailed_accessible_descriptions_disabled_on_startup() -> None:
    """When enable_detailed_descriptions is False on startup, descriptions are absent/empty."""
    _get_qapp()
    tab = ShellTab(enable_detailed_descriptions=False)

    # All accessible descriptions must be empty strings
    assert tab.accessibleDescription() == ""
    assert tab.radio_adb.accessibleDescription() == ""
    assert tab.radio_shell.accessibleDescription() == ""
    assert tab.chk_advanced.accessibleDescription() == ""
    assert tab.output_edit.accessibleDescription() == ""
    assert tab.input_edit.accessibleDescription() == ""
    assert tab.btn_execute.accessibleDescription() == ""
    assert tab.btn_cancel.accessibleDescription() == ""
    assert tab.btn_clear_input.accessibleDescription() == ""
    assert tab.btn_clear_output.accessibleDescription() == ""

    # Accessible names MUST remain intact
    assert tab.accessibleName() == "Shell Tab"
    assert tab.radio_adb.accessibleName() == "ADB Command Console mode"
    assert tab.radio_shell.accessibleName() == "Android Shell mode"
    assert tab.chk_advanced.accessibleName() == "Advanced Mode"
    assert tab.output_edit.accessibleName() == "Command Output Console"
    assert tab.input_edit.accessibleName() == "Command input"
    assert tab.btn_execute.accessibleName() == "Execute command"
    assert tab.btn_cancel.accessibleName() == "Cancel running command"
    assert tab.btn_clear_input.accessibleName() == "Clear command input"
    assert tab.btn_clear_output.accessibleName() == "Clear console output"

    # Mnemonics preserved
    assert tab.radio_adb.text() == "ADB Co&mmand Console"
    assert tab.radio_shell.text() == "Android S&hell"
    assert tab.chk_advanced.text() == "Ad&vanced Mode (Allow compound shell commands)"
    assert tab.btn_execute.text() == "E&xecute"
    assert tab.btn_cancel.text() == "Ca&ncel"
    assert tab.btn_clear_input.text() == "Clear &Input"
    assert tab.btn_clear_output.text() == "Clear &Output"
    tab.close()


def test_shell_tab_startup_from_settings_manager(tmp_path: Path) -> None:
    """Verify ShellTab inherits enable_detailed_accessible_descriptions setting on startup."""
    _get_qapp()
    repo = JsonSettingsRepository(file_path=tmp_path / "settings.json")
    repo.save(AppSettings(enable_detailed_accessible_descriptions=False))

    manager = SettingsManager(
        repository=repo,
        adb_resolver=FakeAdbResolver(),
        process_runner=FakeProcessRunner(),
        event_bus=EventBus(),
        state=ApplicationState(),
    )

    tab = ShellTab(settings_manager=manager)
    assert tab.accessibleDescription() == ""
    assert tab.btn_execute.accessibleDescription() == ""
    assert tab.input_edit.accessibleDescription() == ""
    assert tab.btn_execute.accessibleName() == "Execute command"

    # Dynamic toggle
    tab.apply_detailed_descriptions(True)
    assert tab.accessibleDescription() == "Execute ADB commands and access Android device shell."
    assert (
        tab.btn_execute.accessibleDescription()
        == "Execute the current command. Shortcut: Enter or Ctrl+Enter."
    )

    tab.apply_detailed_descriptions(False)
    assert tab.accessibleDescription() == ""
    assert tab.btn_execute.accessibleDescription() == ""
    tab.close()


def test_shell_tab_leaves_busy_state_when_command_is_cancelled() -> None:
    """A cancelled command reports no result; the tab must still become idle."""
    _get_qapp()
    state = ApplicationState()
    event_bus = EventBus()
    op_manager = OperationManager(event_bus=event_bus, state=state)
    cmd_manager = CommandManager(
        adb_client=FakeAdbClient(devices=[]),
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
    op = op_manager.create_operation(type="adb_command", cancellable=True)
    tab._current_op_id = op.id
    op_manager.start_operation(op)
    op_manager.request_cancellation(op.id)
    op_manager.cancel_operation(op.id)
    _get_qapp().processEvents()

    assert tab._current_op_id is None
    assert not tab.btn_cancel.isEnabled()
    assert "cancelled" in tab.output_edit.toPlainText().lower()
