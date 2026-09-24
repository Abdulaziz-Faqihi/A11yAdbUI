"""Core domain errors."""

from a11yadbui.core.errors.adb_error import (
    A11yAdbError,
    AdbExecutionError,
    InvalidOperationStateError,
    OperationAlreadyRunningError,
    PackageError,
    PackageInstallError,
    PackageNotFoundError,
    explain_adb_install_error,
)

__all__ = [
    "A11yAdbError",
    "AdbExecutionError",
    "InvalidOperationStateError",
    "OperationAlreadyRunningError",
    "PackageError",
    "PackageInstallError",
    "PackageNotFoundError",
    "explain_adb_install_error",
]
