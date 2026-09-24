"""Core domain errors."""

from a11yadbui.core.errors.adb_error import (
    A11yAdbError,
    AdbExecutionError,
    InvalidOperationStateError,
    OperationAlreadyRunningError,
)

__all__ = [
    "A11yAdbError",
    "AdbExecutionError",
    "InvalidOperationStateError",
    "OperationAlreadyRunningError",
]
