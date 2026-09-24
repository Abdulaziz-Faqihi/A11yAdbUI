"""Tests for OperationManager coordination, state tracking, and concurrency enforcement."""

import pytest

from a11yadbui.application.managers.operation_manager import OperationManager
from a11yadbui.core.enums.operation_status import OperationStatus
from a11yadbui.core.errors.adb_error import OperationAlreadyRunningError
from a11yadbui.core.events.event import (
    OperationCancelledEvent,
    OperationCompletedEvent,
    OperationFailedEvent,
    OperationProgressEvent,
    OperationStartedEvent,
)
from a11yadbui.core.events.event_bus import EventBus
from a11yadbui.core.state.application_state import ApplicationState


def test_operation_creation_and_starting() -> None:
    """Verify creating and starting an operation emits OperationStartedEvent and updates state."""
    event_bus = EventBus()
    state = ApplicationState()
    manager = OperationManager(event_bus=event_bus, state=state)

    started_events: list[OperationStartedEvent] = []
    event_bus.subscribe(OperationStartedEvent, lambda e: started_events.append(e))

    op = manager.create_operation(type="install_apk", cancellable=True, message="Installing app")
    assert op.status == OperationStatus.PENDING
    assert manager.get_operation(op.id) == op
    assert not manager.has_active_operation()

    manager.start_operation(op)

    assert manager.has_active_operation()
    assert manager.get_active_operation() == op
    assert state.active_operations == [op]
    assert len(started_events) == 1
    assert started_events[0].operation.id == op.id


def test_single_active_operation_enforcement() -> None:
    """Verify attempting to start a second operation raises OperationAlreadyRunningError."""
    event_bus = EventBus()
    state = ApplicationState()
    manager = OperationManager(event_bus=event_bus, state=state)

    op1 = manager.create_operation(type="op1")
    op2 = manager.create_operation(type="op2")

    manager.start_operation(op1)
    assert manager.has_active_operation()

    with pytest.raises(OperationAlreadyRunningError):
        manager.start_operation(op2)


def test_operation_progress_updates() -> None:
    """Verify progress updates emit OperationProgressEvent with updated values."""
    event_bus = EventBus()
    state = ApplicationState()
    manager = OperationManager(event_bus=event_bus, state=state)

    progress_events: list[OperationProgressEvent] = []
    event_bus.subscribe(OperationProgressEvent, lambda e: progress_events.append(e))

    op = manager.create_operation(type="upload_file")
    manager.start_operation(op)

    manager.update_progress(op.id, progress=25, message="Uploading chunk 1")
    assert op.progress == 25
    assert len(progress_events) == 1
    assert progress_events[0].progress == 25
    assert progress_events[0].message == "Uploading chunk 1"


def test_operation_completion() -> None:
    """Verify operation completion updates status, clears active operations, and emits event."""
    event_bus = EventBus()
    state = ApplicationState()
    manager = OperationManager(event_bus=event_bus, state=state)

    completed_events: list[OperationCompletedEvent] = []
    event_bus.subscribe(OperationCompletedEvent, lambda e: completed_events.append(e))

    op = manager.create_operation(type="screenshot")
    manager.start_operation(op)

    manager.complete_operation(op.id, result="screenshot.png")

    assert op.status == OperationStatus.COMPLETED
    assert op.result == "screenshot.png"
    assert not manager.has_active_operation()
    assert state.active_operations == []
    assert len(completed_events) == 1
    assert completed_events[0].result == "screenshot.png"


def test_operation_failure() -> None:
    """Verify operation failure updates status, clears active operations, and emits event."""
    event_bus = EventBus()
    state = ApplicationState()
    manager = OperationManager(event_bus=event_bus, state=state)

    failed_events: list[OperationFailedEvent] = []
    event_bus.subscribe(OperationFailedEvent, lambda e: failed_events.append(e))

    op = manager.create_operation(type="screenshot")
    manager.start_operation(op)

    manager.fail_operation(op.id, error="Device not responding")

    assert op.status == OperationStatus.FAILED
    assert op.error == "Device not responding"
    assert not manager.has_active_operation()
    assert state.active_operations == []
    assert len(failed_events) == 1
    assert failed_events[0].error == "Device not responding"


def test_operation_cancellation_flow() -> None:
    """Verify requesting cancellation triggers token and cancelling lifecycle."""
    event_bus = EventBus()
    state = ApplicationState()
    manager = OperationManager(event_bus=event_bus, state=state)

    cancelled_events: list[OperationCancelledEvent] = []
    event_bus.subscribe(OperationCancelledEvent, lambda e: cancelled_events.append(e))

    op = manager.create_operation(type="screen_record", cancellable=True)
    manager.start_operation(op)

    token = manager.get_cancellation_token(op.id)
    assert token is not None
    assert not token.is_cancelled

    token_callback_called = []
    token.add_callback(lambda: token_callback_called.append(True))

    # Request cancellation
    accepted = manager.request_cancellation(op.id)
    assert accepted is True
    assert token.is_cancelled is True
    assert len(token_callback_called) == 1
    assert op.status == OperationStatus.CANCELLING

    # Finalize cancellation
    manager.cancel_operation(op.id)
    assert op.status == OperationStatus.CANCELLED
    assert not manager.has_active_operation()
    assert len(cancelled_events) == 1
