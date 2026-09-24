"""Device domain model."""

from dataclasses import dataclass

from a11yadbui.core.enums.device_state import DeviceState


@dataclass(frozen=True)
class Device:
    """Represents an Android device attached to ADB."""

    serial: str
    state: DeviceState = DeviceState.UNKNOWN
    model: str | None = None
    manufacturer: str | None = None
    android_version: str | None = None
    sdk_version: str | None = None
    connection_type: str | None = None
