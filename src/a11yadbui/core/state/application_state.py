"""Application state container."""

from dataclasses import dataclass, field
from typing import Any

from a11yadbui.core.models.device import Device
from a11yadbui.core.operations.operation import Operation


@dataclass
class ApplicationState:
    """Centralized application state model."""

    devices: list[Device] = field(default_factory=list)
    current_device: Device | None = None
    adb_status: str = "unknown"
    active_operations: list[Operation] = field(default_factory=list)
    settings: dict[str, Any] = field(default_factory=dict)
    application_status: str = "ready"
