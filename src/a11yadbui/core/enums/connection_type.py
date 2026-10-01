"""Device connection type enumeration and classification."""

from enum import Enum


class ConnectionType(str, Enum):
    """Represents the transport / connection type of an Android device."""

    USB = "usb"
    WIRELESS_TCPIP = "wireless_tcpip"
    WIRELESS_MDNS_TLS = "wireless_mdns_tls"
    WIRELESS_PAIRING = "wireless_pairing"
    EMULATOR = "emulator"
    UNKNOWN = "unknown"

    @property
    def is_wireless(self) -> bool:
        """Return True if this connection type represents any wireless transport."""
        return self in (
            ConnectionType.WIRELESS_TCPIP,
            ConnectionType.WIRELESS_MDNS_TLS,
            ConnectionType.WIRELESS_PAIRING,
        )


def classify_connection_type(serial: str, metadata: dict[str, str] | None = None) -> ConnectionType:
    """Classify device connection type from ADB serial and metadata.

    Classification rules:
    1. Emulator: Serial starts with 'emulator-' (e.g. emulator-5554).
    2. Wireless mDNS / TLS: Serial matches Android 11+ ZeroConf mDNS instance names
       (e.g. adb-89c758f6-7k9A9_adb-tls-connect._tcp, adb-..._adb._tcp, or contains '._tcp').
    3. Wireless TCP/IP: Serial matches '<host>:<port>' (e.g. 192.168.1.100:5555, [::1]:5555).
    4. USB: Real hardware serial numbers, or entries containing 'usb:' metadata.
    """
    cleaned_serial = serial.strip()
    meta = metadata or {}

    # Check for explicit USB in metadata if available
    if "usb" in meta:
        return ConnectionType.USB

    serial_lower = cleaned_serial.lower()

    # 1. Local Android Emulator
    if serial_lower.startswith("emulator-"):
        return ConnectionType.EMULATOR

    # 2. Wireless ADB over mDNS / TLS (Android 11+ ZeroConf discovery)
    if "_adb-tls-pairing" in serial_lower or "tls-pairing" in serial_lower:
        return ConnectionType.WIRELESS_PAIRING

    if (
        "_adb-tls-connect" in serial_lower
        or "tls-connect" in serial_lower
        or "_adb._tcp" in serial_lower
        or "._tcp" in serial_lower
        or serial_lower.endswith("._tcp")
        or (serial_lower.startswith("adb-") and "_tcp" in serial_lower)
    ):
        return ConnectionType.WIRELESS_MDNS_TLS

    # 3. Classic Wireless TCP/IP (host:port or ip:port)
    if ":" in cleaned_serial and not cleaned_serial.startswith("emulator-"):
        return ConnectionType.WIRELESS_TCPIP

    # 4. Default to USB for physical hardware serials
    return ConnectionType.USB
