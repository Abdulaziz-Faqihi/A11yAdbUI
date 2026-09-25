"""Unit and integration tests for ADB process lifecycle and graceful application shutdown."""

import sys
import threading
import time
from unittest.mock import MagicMock, patch

from PySide6.QtGui import QCloseEvent

from a11yadbui.application.managers.command_manager import CommandManager
from a11yadbui.application.managers.logcat_manager import LogcatManager
from a11yadbui.application.managers.operation_manager import OperationManager
from a11yadbui.application.services.operation_worker import OperationTaskContext, OperationWorker
from a11yadbui.bootstrap import create_app
from a11yadbui.core.enums.device_state import DeviceState
from a11yadbui.core.enums.operation_status import OperationStatus
from a11yadbui.core.events.event import DeviceDisconnectedEvent
from a11yadbui.core.events.event_bus import EventBus
from a11yadbui.core.models.device import Device
from a11yadbui.core.state.application_state import ApplicationState
from a11yadbui.infrastructure.processes.subprocess_runner import SubprocessProcessRunner
from a11yadbui.presentation.windows.main_window import MainWindow
from tests.mocks.fake_adb import FakeAdbClient, FakeAdbResolver, FakeProcessRunner


def test_idle_shutdown_releases_resources() -> None:
    """Verify shutting down an idle application context cleanly stops all components."""
    fake_runner = FakeProcessRunner()
    fake_client = FakeAdbClient()
    context = create_app(
        adb_client=fake_client,
        process_runner=fake_runner,
        adb_resolver=FakeAdbResolver(),
    )

    context.device_monitor.start()
    assert context.device_monitor.is_running is True

    context.shutdown()

    assert context._is_shutdown is True
    assert context.device_monitor.is_running is False
    # Runner close should have been called
    assert any("close" in call for call in fake_runner.recorded_calls)


def test_repeated_shutdown_is_idempotent() -> None:
    """Verify calling shutdown multiple times does not raise or duplicate teardown."""
    fake_runner = FakeProcessRunner()
    fake_client = FakeAdbClient()
    context = create_app(
        adb_client=fake_client,
        process_runner=fake_runner,
        adb_resolver=FakeAdbResolver(),
    )

    context.shutdown()
    first_call_count = len(fake_runner.recorded_calls)

    # Second shutdown call should be a no-op
    context.shutdown()
    assert len(fake_runner.recorded_calls) == first_call_count


def test_subprocess_runner_process_tracking_and_terminate_all() -> None:
    """Verify SubprocessProcessRunner tracks active subprocesses and terminates them all."""
    runner = SubprocessProcessRunner()
    assert runner.active_process_count == 0

    # Start a long-running streaming command in a background thread
    lines_yielded: list[str] = []

    def _stream_consumer() -> None:
        cmd = [
            "-c",
            "import time, sys; "
            "[print(f'line {i}', flush=True) or time.sleep(0.1) for i in range(100)]",
        ]
        for line in runner.stream(sys.executable, cmd):
            lines_yielded.append(line)

    thread = threading.Thread(target=_stream_consumer, daemon=True)
    thread.start()

    # Wait for process to spawn and be registered
    for _ in range(50):
        if runner.active_process_count > 0 and len(lines_yielded) > 0:
            break
        time.sleep(0.05)

    assert runner.active_process_count == 1
    assert len(lines_yielded) > 0

    # Terminate all running processes
    runner.terminate_all(timeout=1.0)
    thread.join(timeout=2.0)

    assert runner.active_process_count == 0
    assert not thread.is_alive()


def test_operation_manager_shutdown_cancels_and_joins_workers() -> None:
    """Verify OperationManager.shutdown cancels active operations and joins running workers."""
    event_bus = EventBus()
    state = ApplicationState()
    manager = OperationManager(event_bus=event_bus, state=state)

    op = manager.create_operation(type="long_task", cancellable=True)

    def _task(context: OperationTaskContext) -> None:
        while not context.is_cancelled:
            time.sleep(0.05)

    worker = OperationWorker(operation=op, task=_task, operation_manager=manager)
    worker.run_async()

    assert worker.is_alive is True
    assert manager.has_active_operation() is True

    # Shutdown operation manager
    manager.shutdown(timeout=2.0)

    assert worker.is_alive is False
    assert op.status == OperationStatus.CANCELLED
    assert manager.has_active_operation() is False


def test_logcat_manager_shutdown_terminates_stream() -> None:
    """Verify LogcatManager.shutdown terminates the active logcat stream and joins worker."""
    event_bus = EventBus()
    state = ApplicationState()
    device = Device(serial="test-device", state=DeviceState.CONNECTED)
    state.devices = [device]
    state.current_device = device

    op_mgr = OperationManager(event_bus=event_bus, state=state)

    # Fake stream that streams lines continuously until cancelled
    def _infinite_stream(*args: object, **kwargs: object) -> object:
        token = kwargs.get("cancellation_token")
        i = 0
        while token is None or not getattr(token, "is_cancelled", False):
            yield f"05-10 12:00:00.{i:03d} 1000 1000 I TestTag: Log message {i}\n"
            i += 1
            time.sleep(0.05)

    fake_client = FakeAdbClient(devices=[device])
    fake_client.stream_command = _infinite_stream  # type: ignore[assignment]

    logcat_mgr = LogcatManager(
        adb_client=fake_client,
        operation_manager=op_mgr,
        event_bus=event_bus,
        state=state,
    )

    res = logcat_mgr.start_logcat("test-device")
    assert res.success is True
    assert logcat_mgr.is_streaming is True

    # Allow some lines to be read
    time.sleep(0.2)
    assert len(logcat_mgr.buffer) > 0

    # Shutdown logcat manager
    logcat_mgr.shutdown(timeout=2.0)

    assert logcat_mgr.is_streaming is False
    assert logcat_mgr.current_serial is None


def test_device_disconnected_terminates_logcat_stream() -> None:
    """Verify device disconnection event stops active logcat streaming."""
    event_bus = EventBus()
    state = ApplicationState()
    device = Device(serial="disconnect-dev", state=DeviceState.CONNECTED)
    state.devices = [device]
    state.current_device = device

    op_mgr = OperationManager(event_bus=event_bus, state=state)

    def _stream(*args: object, **kwargs: object) -> object:
        token = kwargs.get("cancellation_token")
        while token is None or not getattr(token, "is_cancelled", False):
            yield "05-10 12:00:00.001 100 100 I Tag: Message\n"
            time.sleep(0.05)

    fake_client = FakeAdbClient(devices=[device])
    fake_client.stream_command = _stream  # type: ignore[assignment]

    logcat_mgr = LogcatManager(
        adb_client=fake_client,
        operation_manager=op_mgr,
        event_bus=event_bus,
        state=state,
    )

    logcat_mgr.start_logcat("disconnect-dev")
    assert logcat_mgr.is_streaming is True

    # Publish device disconnect event
    event_bus.publish(DeviceDisconnectedEvent(serial="disconnect-dev"))

    # Verify stream stopped
    assert logcat_mgr.is_streaming is False


def test_main_window_close_event_invokes_shutdown_callback() -> None:
    """Verify closing MainWindow triggers the registered shutdown callback."""
    shutdown_called = False

    def _on_shutdown() -> None:
        nonlocal shutdown_called
        shutdown_called = True

    window = MainWindow(shutdown_callback=_on_shutdown)
    event = QCloseEvent()

    window.closeEvent(event)

    assert shutdown_called is True
    assert event.isAccepted() is True


def test_windows_process_tree_termination_fallback() -> None:
    """Verify _terminate_process uses taskkill with exact PID when process does not exit."""
    mock_proc = MagicMock()
    mock_proc.pid = 99999
    # Simulate process that hasn't exited (poll returns None)
    mock_proc.poll.side_effect = [None, None, None]
    mock_proc.wait.side_effect = [Exception("timeout"), None]

    with patch("sys.platform", "win32"), patch("subprocess.run") as mock_subproc_run:
        SubprocessProcessRunner._terminate_process(mock_proc, timeout=1.0)

        # Verify taskkill was invoked with exact PID
        mock_subproc_run.assert_called_once()
        cmd_called = mock_subproc_run.call_args[0][0]
        assert cmd_called == ["taskkill", "/F", "/T", "/PID", "99999"]


def test_shell_command_operation_shutdown_cancels_and_terminates() -> None:
    """Verify application shutdown during active command execution cancels and terminates worker."""
    event_bus = EventBus()
    state = ApplicationState()
    device = Device(serial="shell-device", state=DeviceState.CONNECTED)
    state.devices = [device]
    state.current_device = device

    op_mgr = OperationManager(event_bus=event_bus, state=state)

    def _slow_exec(command: object, **kwargs: object) -> object:
        token = kwargs.get("cancellation_token")
        for _ in range(100):
            if token is not None and getattr(token, "is_cancelled", False):
                break
            time.sleep(0.05)
        return MagicMock(exit_code=0, stdout="done", stderr="")

    fake_client = FakeAdbClient(devices=[device])
    fake_client.execute_command = _slow_exec  # type: ignore[assignment]

    cmd_mgr = CommandManager(
        adb_client=fake_client,
        operation_manager=op_mgr,
        event_bus=event_bus,
        state=state,
    )

    op = op_mgr.create_operation(type="shell_cmd", cancellable=True)

    def _task(context: OperationTaskContext) -> object:
        return cmd_mgr.execute_shell_command(
            command_line="long_running_script.sh",
            serial="shell-device",
            cancellation_token=context.cancellation_token,
        )

    worker = OperationWorker(operation=op, task=_task, operation_manager=op_mgr)
    worker.run_async()

    assert worker.is_alive is True
    assert op_mgr.has_active_operation() is True

    # Trigger shutdown
    op_mgr.shutdown(timeout=2.0)

    assert worker.is_alive is False
    assert op.status == OperationStatus.CANCELLED
    assert op_mgr.has_active_operation() is False
