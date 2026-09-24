"""Core operations."""

from a11yadbui.core.operations.cancellation import CancellationToken
from a11yadbui.core.operations.operation import Operation
from a11yadbui.core.operations.operation_result import OperationError, OperationResult

__all__ = ["Operation", "CancellationToken", "OperationResult", "OperationError"]
