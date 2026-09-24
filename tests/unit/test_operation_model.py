"""Tests for Operation model, lifecycle transitions, progress, and cancellation."""

import pytest

from a11yadbui.core.enums.operation_status import OperationStatus
from a11yadbui.core.errors.adb_error import InvalidOperationStateError
from a11yadbui.core.operations.operation import Operation


def test_operation_initial_state() -> None:
    """Verify operation defaults and initial properties."""
    op = Operation(id="op-1", type="install_apk", cancellable=True, message="Installing")
    assert op.id == "op-1"
    assert op.type == "install_apk"
    assert op.status == OperationStatus.PENDING
    assert op.progress is None
    assert op.message == "Installing"
    assert op.cancellable is True
    assert op.cancellation_requested is False
    assert op.started_at is None
    assert op.finished_at is None


def test_operation_valid_lifecycle_transitions() -> None:
    """Verify standard happy-path and failure lifecycle transitions."""
    # PENDING -> RUNNING -> COMPLETED
    op = Operation(id="op-1", type="screenshot")
    op.transition_to(OperationStatus.RUNNING)
    assert op.status == OperationStatus.RUNNING
    assert op.started_at is not None

    op.transition_to(OperationStatus.COMPLETED)
    assert op.status == OperationStatus.COMPLETED
    assert op.finished_at is not None

    # PENDING -> RUNNING -> FAILED
    op2 = Operation(id="op-2", type="screenshot")
    op2.transition_to(OperationStatus.RUNNING)
    op2.transition_to(OperationStatus.FAILED)
    assert op2.status == OperationStatus.FAILED
    assert op2.finished_at is not None

    # PENDING -> RUNNING -> CANCELLING -> CANCELLED
    op3 = Operation(id="op-3", type="screen_record", cancellable=True)
    op3.transition_to(OperationStatus.RUNNING)
    op3.transition_to(OperationStatus.CANCELLING)
    op3.transition_to(OperationStatus.CANCELLED)
    assert op3.status == OperationStatus.CANCELLED
    assert op3.finished_at is not None

    # PENDING -> CANCELLED (cancelled before starting)
    op4 = Operation(id="op-4", type="install", cancellable=True)
    op4.transition_to(OperationStatus.CANCELLED)
    assert op4.status == OperationStatus.CANCELLED


def test_operation_invalid_transitions_raise_error() -> None:
    """Verify invalid state transitions raise InvalidOperationStateError."""
    # Cannot jump directly from PENDING to COMPLETED
    op = Operation(id="op-1", type="install")
    with pytest.raises(InvalidOperationStateError):
        op.transition_to(OperationStatus.COMPLETED)

    # Terminal state COMPLETED cannot transition to anything
    op.transition_to(OperationStatus.RUNNING)
    op.transition_to(OperationStatus.COMPLETED)
    with pytest.raises(InvalidOperationStateError):
        op.transition_to(OperationStatus.RUNNING)

    with pytest.raises(InvalidOperationStateError):
        op.transition_to(OperationStatus.FAILED)


def test_operation_progress_validation() -> None:
    """Verify progress setter enforces 0..100 boundaries or None."""
    op = Operation(id="op-1", type="install")

    op.set_progress(0, "Starting")
    assert op.progress == 0
    assert op.message == "Starting"

    op.set_progress(50)
    assert op.progress == 50
    assert op.message == "Starting"  # preserved when message not provided

    op.set_progress(100, "Done")
    assert op.progress == 100
    assert op.message == "Done"

    op.set_progress(None, "Indeterminate")
    assert op.progress is None
    assert op.message == "Indeterminate"

    with pytest.raises(ValueError):
        op.set_progress(-1)

    with pytest.raises(ValueError):
        op.set_progress(101)


def test_operation_cancellation_request() -> None:
    """Verify request_cancellation behavior on cancellable and non-cancellable operations."""
    # Non-cancellable cannot be cancelled
    op_non = Operation(id="op-non", type="reboot", cancellable=False)
    op_non.transition_to(OperationStatus.RUNNING)
    assert op_non.request_cancellation() is False
    assert op_non.status == OperationStatus.RUNNING

    # Cancellable running operation transitions to CANCELLING
    op_can = Operation(id="op-can", type="screen_record", cancellable=True)
    op_can.transition_to(OperationStatus.RUNNING)
    assert op_can.request_cancellation() is True
    assert op_can.cancellation_requested is True
    assert op_can.status == OperationStatus.CANCELLING

    # Cancellable pending operation transitions directly to CANCELLED
    op_pend = Operation(id="op-pend", type="install", cancellable=True)
    assert op_pend.request_cancellation() is True
    assert op_pend.status == OperationStatus.CANCELLED
