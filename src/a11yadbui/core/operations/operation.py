"""Asynchronous operation model and lifecycle management."""

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from a11yadbui.core.enums.operation_status import OperationStatus
from a11yadbui.core.errors.adb_error import InvalidOperationStateError

VALID_TRANSITIONS: dict[OperationStatus, set[OperationStatus]] = {
    OperationStatus.PENDING: {OperationStatus.RUNNING, OperationStatus.CANCELLED},
    OperationStatus.RUNNING: {
        OperationStatus.COMPLETED,
        OperationStatus.FAILED,
        OperationStatus.CANCELLING,
    },
    OperationStatus.CANCELLING: {OperationStatus.CANCELLED, OperationStatus.FAILED},
    OperationStatus.COMPLETED: set(),
    OperationStatus.FAILED: set(),
    OperationStatus.CANCELLED: set(),
}


@dataclass
class Operation:
    """Represents a long-running background task with state and progress tracking."""

    id: str
    type: str
    status: OperationStatus = OperationStatus.PENDING
    progress: int | None = None
    message: str = ""
    cancellable: bool = False
    cancellation_requested: bool = False
    result: Any = None
    error: str | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None
    exclusive: bool = True

    def transition_to(self, new_status: OperationStatus) -> None:
        """Transition operation to a new lifecycle state.

        Raises:
            InvalidOperationStateError: If the transition is not allowed.
        """
        allowed = VALID_TRANSITIONS.get(self.status, set())
        if new_status not in allowed:
            raise InvalidOperationStateError(
                f"Cannot transition operation '{self.id}' "
                f"from {self.status.name} to {new_status.name}."
            )

        if new_status == OperationStatus.RUNNING and self.started_at is None:
            self.started_at = datetime.now(timezone.utc)
        elif new_status in {
            OperationStatus.COMPLETED,
            OperationStatus.FAILED,
            OperationStatus.CANCELLED,
        }:
            if self.finished_at is None:
                self.finished_at = datetime.now(timezone.utc)

        self.status = new_status

    def set_progress(self, progress: int | None, message: str = "") -> None:
        """Update progress value and optional status message.

        Raises:
            ValueError: If progress is not None and not between 0 and 100.
        """
        if progress is not None and not (0 <= progress <= 100):
            raise ValueError(f"Progress must be between 0 and 100 or None, got {progress}.")

        self.progress = progress
        if message:
            self.message = message

    def request_cancellation(self) -> bool:
        """Request operation cancellation if allowed.

        Returns:
            bool: True if cancellation was accepted, False otherwise.
        """
        if not self.cancellable:
            return False

        if self.status == OperationStatus.RUNNING:
            self.cancellation_requested = True
            self.transition_to(OperationStatus.CANCELLING)
            return True
        elif self.status == OperationStatus.PENDING:
            self.cancellation_requested = True
            self.transition_to(OperationStatus.CANCELLED)
            return True

        return False
