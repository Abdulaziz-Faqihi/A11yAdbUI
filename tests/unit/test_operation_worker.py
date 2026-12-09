"""Tests for background OperationWorker."""

import time

from a11yadbui.application.managers.operation_manager import OperationManager
from a11yadbui.application.services.operation_worker import (
    OperationTaskContext,
    OperationWorker,
)
from a11yadbui.core.enums.operation_status import OperationStatus
from a11yadbui.core.events.event_bus import EventBus
from a11yadbui.core.state.application_state import ApplicationState


def test_worker_successful_task_execution() -> None:
    """Verify worker executes task in background thread and completes operation."""
    event_bus = EventBus()
    state = ApplicationState()
    manager = OperationManager(event_bus=event_bus, state=state)
    op = manager.create_operation(type="install_apk")

    def dummy_task(ctx: OperationTaskContext) -> str:
        ctx.report_progress(50, "Halfway done")
        return "Install OK"

    worker = OperationWorker(operation=op, task=dummy_task, operation_manager=manager)
    worker.run_async()
    worker.join(timeout=2.0)

    assert op.status == OperationStatus.COMPLETED
    assert op.result == "Install OK"
    assert op.progress == 50
    assert not manager.has_active_operation()


def test_worker_task_exception_handling() -> None:
    """Verify exceptions in worker task transition operation to FAILED."""
    event_bus = EventBus()
    state = ApplicationState()
    manager = OperationManager(event_bus=event_bus, state=state)
    op = manager.create_operation(type="reboot")

    def failing_task(ctx: OperationTaskContext) -> None:
        raise RuntimeError("ADB connection lost")

    worker = OperationWorker(operation=op, task=failing_task, operation_manager=manager)
    worker.run_async()
    worker.join(timeout=2.0)

    assert op.status == OperationStatus.FAILED
    assert op.error == "ADB connection lost"
    assert not manager.has_active_operation()


def test_worker_task_cancellation() -> None:
    """Verify cancellation requested terminates task and marks operation CANCELLED."""
    event_bus = EventBus()
    state = ApplicationState()
    manager = OperationManager(event_bus=event_bus, state=state)
    op = manager.create_operation(type="screen_record", cancellable=True)

    def long_task(ctx: OperationTaskContext) -> None:
        for _ in range(20):
            if ctx.is_cancelled:
                return
            time.sleep(0.05)

    worker = OperationWorker(operation=op, task=long_task, operation_manager=manager)
    worker.run_async()

    # Allow worker to start
    time.sleep(0.08)
    assert manager.has_active_operation()

    # Request cancellation
    manager.request_cancellation(op.id)
    worker.join(timeout=2.0)

    assert op.status == OperationStatus.CANCELLED
    assert not manager.has_active_operation()


def test_report_progress_publishes_language_independent_phase() -> None:
    from a11yadbui.application.managers.operation_manager import OperationManager
    from a11yadbui.application.services.operation_worker import OperationTaskContext
    from a11yadbui.core.events.event import OperationProgressEvent
    from a11yadbui.core.events.event_bus import EventBus
    from a11yadbui.core.operations.cancellation import CancellationToken
    from a11yadbui.core.state.application_state import ApplicationState

    bus = EventBus()
    events: list[OperationProgressEvent] = []
    bus.subscribe(OperationProgressEvent, events.append)
    manager = OperationManager(bus, ApplicationState())
    op = manager.create_operation(type="t")
    manager.start_operation(op)
    ctx = OperationTaskContext(op.id, CancellationToken(), manager)
    ctx.report_progress(None, "ترجمة", phase="transferring")
    assert events[-1].phase == "transferring"
