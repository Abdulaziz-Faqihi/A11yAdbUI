"""OperationManager coordinating lifecycle, execution state, and single-operation policy."""

import logging
import threading
import uuid
from typing import Any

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
from a11yadbui.core.operations.cancellation import CancellationToken
from a11yadbui.core.operations.operation import Operation
from a11yadbui.core.operations.operation_result import OperationError
from a11yadbui.core.state.application_state import ApplicationState

logger = logging.getLogger(__name__)

# Finished operations are kept briefly so that UI slots queued on the Qt thread can
# still look them up after completion; older ones are pruned to bound memory use
# (results can be large, e.g. screenshot bytes).
MAX_FINISHED_OPERATIONS = 50

_FINISHED_STATUSES = frozenset(
    {OperationStatus.COMPLETED, OperationStatus.FAILED, OperationStatus.CANCELLED}
)


class OperationManager:
    """Coordinates lifecycle of asynchronous operations and enforces single active operation."""

    def __init__(self, event_bus: EventBus, state: ApplicationState) -> None:
        self.event_bus = event_bus
        self.state = state
        self._lock = threading.RLock()
        self._operations: dict[str, Operation] = {}
        self._tokens: dict[str, CancellationToken] = {}
        self._active_workers: dict[str, Any] = {}
        self._finished_order: list[str] = []

    def _mark_finished(self, operation_id: str) -> None:
        """Record a finished operation and prune the oldest finished ones.

        Must be called with ``self._lock`` held.
        """
        self._tokens.pop(operation_id, None)
        if operation_id in self._finished_order:
            self._finished_order.remove(operation_id)
        self._finished_order.append(operation_id)
        while len(self._finished_order) > MAX_FINISHED_OPERATIONS:
            old_id = self._finished_order.pop(0)
            old = self._operations.get(old_id)
            if old is not None and old.status in _FINISHED_STATUSES:
                del self._operations[old_id]

    @property
    def tracked_operation_count(self) -> int:
        """Return how many operations are currently retained (for diagnostics/tests)."""
        with self._lock:
            return len(self._operations)

    def create_operation(
        self,
        type: str,
        cancellable: bool = False,
        message: str = "",
        exclusive: bool = True,
    ) -> Operation:
        """Create and track a new pending operation."""
        op_id = uuid.uuid4().hex[:8]
        logger.debug(
            "Created operation: id=%s type=%s cancellable=%s exclusive=%s msg=%s",
            op_id,
            type,
            cancellable,
            exclusive,
            message,
        )
        operation = Operation(
            id=op_id,
            type=type,
            status=OperationStatus.PENDING,
            cancellable=cancellable,
            message=message,
            exclusive=exclusive,
        )
        with self._lock:
            self._operations[op_id] = operation
            if cancellable:
                self._tokens[op_id] = CancellationToken()
        return operation

    def get_operation(self, operation_id: str) -> Operation | None:
        """Look up an operation by ID."""
        with self._lock:
            return self._operations.get(operation_id)

    def get_cancellation_token(self, operation_id: str) -> CancellationToken | None:
        """Get the cancellation token associated with an operation."""
        with self._lock:
            return self._tokens.get(operation_id)

    def has_active_operation(self, exclusive_only: bool = True) -> bool:
        """Check whether any operation is currently RUNNING or CANCELLING."""
        with self._lock:
            return any(
                op.status in {OperationStatus.RUNNING, OperationStatus.CANCELLING}
                and (not exclusive_only or op.exclusive)
                for op in self.state.active_operations
            )

    def get_active_operation(self, exclusive_only: bool = True) -> Operation | None:
        """Get the currently active running operation, if any."""
        with self._lock:
            for op in self.state.active_operations:
                if op.status in {OperationStatus.RUNNING, OperationStatus.CANCELLING} and (
                    not exclusive_only or op.exclusive
                ):
                    return op
            return None

    def start_operation(self, operation: Operation) -> None:
        """Start an operation, enforcing concurrency rules."""
        logger.info("Starting operation: id=%s type=%s", operation.id, operation.type)
        with self._lock:
            if operation.exclusive and self.has_active_operation(exclusive_only=True):
                active = self.get_active_operation(exclusive_only=True)
                active_id = active.id if active else "unknown"
                logger.warning(
                    "Cannot start exclusive operation %s: operation %s already running",
                    operation.id,
                    active_id,
                )
                raise OperationAlreadyRunningError(
                    f"Cannot start operation '{operation.id}': "
                    f"operation '{active_id}' is already running."
                )
            if not operation.exclusive and any(
                op.type == operation.type
                and op.status in {OperationStatus.RUNNING, OperationStatus.CANCELLING}
                for op in self.state.active_operations
            ):
                logger.warning(
                    "Cannot start non-exclusive operation %s: another %s operation already running",
                    operation.id,
                    operation.type,
                )
                raise OperationAlreadyRunningError(
                    f"Cannot start operation '{operation.id}': "
                    f"an operation of type '{operation.type}' is already running."
                )

            operation.transition_to(OperationStatus.RUNNING)
            self._operations[operation.id] = operation
            if operation not in self.state.active_operations:
                self.state.active_operations.append(operation)

        self.event_bus.publish(OperationStartedEvent(operation=operation))

    def update_progress(
        self,
        operation_id: str,
        progress: int | None,
        message: str = "",
        phase: str = "",
    ) -> None:
        """Update progress on a running operation and publish progress event."""
        with self._lock:
            operation = self._operations.get(operation_id)
            if not operation:
                return
            operation.set_progress(progress, message)
            msg = message or operation.message

        logger.debug("Operation progress: id=%s progress=%s%% msg=%s", operation_id, progress, msg)
        self.event_bus.publish(
            OperationProgressEvent(
                operation_id=operation_id,
                progress=progress,
                message=msg,
                phase=phase,
            )
        )

    def complete_operation(self, operation_id: str, result: Any = None) -> None:
        """Mark an operation as completed and remove from active list."""
        logger.info("Operation completed: id=%s", operation_id)
        with self._lock:
            operation = self._operations.get(operation_id)
            if not operation:
                return
            operation.result = result
            operation.transition_to(OperationStatus.COMPLETED)
            if operation in self.state.active_operations:
                self.state.active_operations.remove(operation)
            self._mark_finished(operation_id)

        self.event_bus.publish(OperationCompletedEvent(operation_id=operation_id, result=result))

    def fail_operation(
        self,
        operation_id: str,
        error: str,
        error_details: OperationError | None = None,
    ) -> None:
        """Mark an operation as failed and remove from active list."""
        logger.error("Operation failed: id=%s error=%s", operation_id, error)
        with self._lock:
            operation = self._operations.get(operation_id)
            if not operation:
                return
            operation.error = error
            operation.transition_to(OperationStatus.FAILED)
            if operation in self.state.active_operations:
                self.state.active_operations.remove(operation)
            self._mark_finished(operation_id)

        self.event_bus.publish(OperationFailedEvent(operation_id=operation_id, error=error))

    def request_cancellation(self, operation_id: str) -> bool:
        """Request cancellation on an operation and invoke its cancellation token."""
        logger.info("Cancellation requested for operation: id=%s", operation_id)
        token_to_cancel: CancellationToken | None = None
        with self._lock:
            operation = self._operations.get(operation_id)
            if not operation:
                return False

            accepted = operation.request_cancellation()
            if accepted:
                token_to_cancel = self._tokens.get(operation_id)

        if token_to_cancel is not None:
            token_to_cancel.cancel()

        return accepted

    def cancel_operation(self, operation_id: str) -> None:
        """Confirm operation cancellation and publish event."""
        logger.info("Operation confirmed cancelled: id=%s", operation_id)
        with self._lock:
            operation = self._operations.get(operation_id)
            if not operation:
                return
            if operation.status != OperationStatus.CANCELLED:
                operation.transition_to(OperationStatus.CANCELLED)
            if operation in self.state.active_operations:
                self.state.active_operations.remove(operation)
            self._mark_finished(operation_id)

        self.event_bus.publish(OperationCancelledEvent(operation_id=operation_id))

    def register_worker(self, operation_id: str, worker: Any) -> None:
        """Register an active worker thread executing an operation."""
        with self._lock:
            self._active_workers[operation_id] = worker

    def unregister_worker(self, operation_id: str) -> None:
        """Unregister a finished worker thread."""
        with self._lock:
            self._active_workers.pop(operation_id, None)

    def cancel_all_operations(self) -> None:
        """Request cancellation for all currently pending or running operations."""
        logger.info("Cancelling all pending and running operations")
        tokens_to_cancel: list[CancellationToken] = []
        with self._lock:
            for op_id, op in list(self._operations.items()):
                if op.status in (OperationStatus.PENDING, OperationStatus.RUNNING):
                    if op.request_cancellation():
                        tok = self._tokens.get(op_id)
                        if tok:
                            tokens_to_cancel.append(tok)

        for tok in tokens_to_cancel:
            tok.cancel()

    def shutdown(self, timeout: float = 2.0) -> None:
        """Gracefully shut down all operations and join running worker threads."""
        logger.debug("OperationManager shutting down")
        self.cancel_all_operations()

        with self._lock:
            workers = list(self._active_workers.values())

        if workers:
            per_worker_timeout = max(0.1, timeout / len(workers))
            for worker in workers:
                try:
                    if hasattr(worker, "join"):
                        worker.join(timeout=per_worker_timeout)
                except Exception as e:
                    logger.warning("Error joining operation worker: %s", e)

        with self._lock:
            self._active_workers.clear()
