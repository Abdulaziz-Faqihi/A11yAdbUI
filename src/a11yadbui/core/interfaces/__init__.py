"""Core interfaces and protocols."""

from a11yadbui.core.interfaces.adb import (
    AdbClient,
    AdbResult,
    AdbTransport,
    ProcessResult,
    ProcessRunner,
)
from a11yadbui.core.interfaces.adb_resolver import AdbResolver
from a11yadbui.core.interfaces.settings_repository import SettingsRepository

__all__ = [
    "ProcessRunner",
    "ProcessResult",
    "AdbTransport",
    "AdbResult",
    "AdbClient",
    "AdbResolver",
    "SettingsRepository",
]
