"""Core enumerations."""

from a11yadbui.core.enums.command_mode import CommandMode
from a11yadbui.core.enums.connection_type import ConnectionType, classify_connection_type
from a11yadbui.core.enums.device_state import DeviceState
from a11yadbui.core.enums.log_level import LogLevel
from a11yadbui.core.enums.operation_status import OperationStatus
from a11yadbui.core.enums.recording_state import RecordingState
from a11yadbui.core.enums.settings_enums import AdbProviderType, RebootMode, ThemeMode

__all__ = [
    "AdbProviderType",
    "CommandMode",
    "ConnectionType",
    "DeviceState",
    "LogLevel",
    "OperationStatus",
    "RebootMode",
    "RecordingState",
    "ThemeMode",
    "classify_connection_type",
]
