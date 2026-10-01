"""Device domain model."""

from dataclasses import dataclass

from a11yadbui.core.enums.connection_type import ConnectionType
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
    connection_type: ConnectionType | str | None = None

    @property
    def is_wireless(self) -> bool:
        """Return True if this device is connected over wireless network (TCP/IP or mDNS/TLS)."""
        if self.connection_type is None:
            return False
        if isinstance(self.connection_type, ConnectionType):
            return self.connection_type.is_wireless
        ct = str(self.connection_type).lower()
        return ct in (
            "wireless_tcpip",
            "wireless_mdns_tls",
            "wireless_pairing",
            "network",
            "wireless",
        ) or ct.startswith("wireless")

    @property
    def is_emulator(self) -> bool:
        """Return True if this device is an Android emulator instance."""
        if self.connection_type == ConnectionType.EMULATOR or self.connection_type == "emulator":
            return True
        return self.serial.lower().startswith("emulator-")
