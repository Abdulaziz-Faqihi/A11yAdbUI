"""Asynchronous operation model."""

from dataclasses import dataclass
from typing import Any

from a11yadbui.core.enums.operation_status import OperationStatus


@dataclass
class Operation:
    """Represents a long-running background operation."""

    id: str
    type: str
    status: OperationStatus = OperationStatus.PENDING
    progress: int | None = None
    message: str = ""
    cancellable: bool = False
    cancellation_requested: bool = False
    result: Any = None
    error: str | None = None
