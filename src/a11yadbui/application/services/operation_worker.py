"""Asynchronous background worker executing operations outside the UI thread."""

import logging
import threading
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from a11yadbui.application.managers.operation_manager import OperationManager
from a11yadbui.core.operations.cancellation import CancellationToken
from a11yadbui.core.operations.operation import Operation

logger = logging.getLogger(__name__)


@dataclass
class OperationTaskContext:
    """Context passed to the operation task function providing progress and cancellation."""

    operation_id: str
    cancellation_token: CancellationToken
    _manager: OperationManager

    def report_progress(self, progress: int | None, message: str = "", phase: str = "") -> None:
        """Report normalized progress (0-100 or None), status message and optional phase id."""
        self._manager.update_progress(
            self.operation_id, progress=progress, message=message, phase=phase
        )

    @property
    def is_cancelled(self) -> bool:
        """Check if cancellation was requested."""
        return self.cancellation_token.is_cancelled


OperationTask = Callable[[OperationTaskContext], Any]


class OperationWorker:
    """Runs an operation task function in a dedicated background thread."""

    def __init__(
        self,
        operation: Operation,
        task: OperationTask,
        operation_manager: OperationManager,
    ) -> None:
        self.operation = operation
        self.task = task
        self.operation_manager = operation_manager
        self.cancellation_token = (
            self.operation_manager.get_cancellation_token(operation.id) or CancellationToken()
        )
        self._thread: threading.Thread | None = None

    @property
    def is_alive(self) -> bool:
        """Check whether the worker thread is running."""
        return self._thread is not None and self._thread.is_alive()

    def run_async(self) -> threading.Thread:
        """Start task execution in a background daemon thread."""
        self.operation_manager.register_worker(self.operation.id, self)
        self.operation_manager.start_operation(self.operation)
        self._thread = threading.Thread(
            target=self._execute,
            daemon=True,
            name=f"OperationWorker-{self.operation.id}",
        )
        self._thread.start()
        return self._thread

    def join(self, timeout: float | None = None) -> None:
        """Wait for the worker thread to complete."""
        if self._thread is not None:
            self._thread.join(timeout=timeout)

    def _execute(self) -> None:
        try:
            context = OperationTaskContext(
                operation_id=self.operation.id,
                cancellation_token=self.cancellation_token,
                _manager=self.operation_manager,
            )

            try:
                result = self.task(context)
                if context.is_cancelled:
                    self.operation_manager.cancel_operation(self.operation.id)
                else:
                    self.operation_manager.complete_operation(self.operation.id, result=result)
            except Exception as e:
                logger.error(
                    "Operation %s (%s) raised an exception",
                    self.operation.id,
                    self.operation.type,
                    exc_info=True,
                )
                if context.is_cancelled:
                    self.operation_manager.cancel_operation(self.operation.id)
                else:
                    self.operation_manager.fail_operation(self.operation.id, error=str(e))
        finally:
            self.operation_manager.unregister_worker(self.operation.id)
