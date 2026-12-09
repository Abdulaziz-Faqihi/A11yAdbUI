"""Domain events for cross-component communication."""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from a11yadbui.core.enums.device_state import DeviceState
from a11yadbui.core.models.device import Device
from a11yadbui.core.operations.operation import Operation


@dataclass(frozen=True)
class Event:
    """Base class for all application domain events."""

    timestamp: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc),
        kw_only=True,
    )


@dataclass(frozen=True)
class DeviceConnectedEvent(Event):
    """Fired when a new Android device is detected."""

    device: Device


@dataclass(frozen=True)
class DeviceDisconnectedEvent(Event):
    """Fired when an Android device is disconnected."""

    serial: str


@dataclass(frozen=True)
class DeviceStateChangedEvent(Event):
    """Fired when a device's authorization or connectivity state transitions."""

    device: Device
    previous_state: DeviceState
    new_state: DeviceState


@dataclass(frozen=True)
class DeviceListChangedEvent(Event):
    """Fired when the list of connected devices changes."""

    devices: list[Device]


@dataclass(frozen=True)
class CurrentDeviceChangedEvent(Event):
    """Fired when the user or system switches the active device."""

    device: Device | None


@dataclass(frozen=True)
class OperationStartedEvent(Event):
    """Fired when an operation begins execution."""

    operation: Operation


@dataclass(frozen=True)
class OperationProgressEvent(Event):
    """Fired when an operation reports progress."""

    operation_id: str
    progress: int | None
    message: str
    # Language-independent identifier of the current step (e.g. "transferring"),
    # so listeners never have to interpret the translated message text.
    phase: str = ""


@dataclass(frozen=True)
class OperationCompletedEvent(Event):
    """Fired when an operation finishes successfully."""

    operation_id: str
    result: Any = None


@dataclass(frozen=True)
class OperationFailedEvent(Event):
    """Fired when an operation encounters an error."""

    operation_id: str
    error: str


@dataclass(frozen=True)
class OperationCancelledEvent(Event):
    """Fired when an operation is cancelled."""

    operation_id: str


@dataclass(frozen=True)
class SettingsChangedEvent(Event):
    """Fired when application settings are updated."""

    key: str
    value: Any


@dataclass(frozen=True)
class AdbErrorEvent(Event):
    """Fired when an unexpected ADB system error occurs."""

    message: str
    technical_details: str | None = None
