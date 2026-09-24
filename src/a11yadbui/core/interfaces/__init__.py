"""Core interfaces and protocols."""

from a11yadbui.core.interfaces.adb import (
    AdbClient,
    AdbResult,
    AdbTransport,
    ProcessResult,
    ProcessRunner,
)

__all__ = [
    "ProcessRunner",
    "ProcessResult",
    "AdbTransport",
    "AdbResult",
    "AdbClient",
]
