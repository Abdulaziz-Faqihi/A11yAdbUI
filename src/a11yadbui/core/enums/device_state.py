"""Device state enumeration."""

from enum import Enum, auto


class DeviceState(Enum):
    """Represents the connection and authorization state of an Android device."""

    UNKNOWN = auto()
    CONNECTING = auto()
    CONNECTED = auto()
    UNAUTHORIZED = auto()
    OFFLINE = auto()
    DISCONNECTED = auto()
