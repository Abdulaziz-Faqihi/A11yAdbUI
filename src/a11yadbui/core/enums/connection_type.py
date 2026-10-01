"""Device connection type enumeration and classification."""

import logging
from enum import Enum

logger = logging.getLogger(__name__)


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
        conn = ConnectionType.USB
        logger.debug(
            "Classified '%s' as %s (metadata usb=%s)", cleaned_serial, conn.value, meta.get("usb")
        )
        return conn

    serial_lower = cleaned_serial.lower()

    # 1. Local Android Emulator
    if serial_lower.startswith("emulator-"):
        conn = ConnectionType.EMULATOR
        logger.debug("Classified '%s' as %s (emulator prefix)", cleaned_serial, conn.value)
        return conn

    # 2. Wireless ADB over mDNS / TLS (Android 11+ ZeroConf discovery)
    if "_adb-tls-pairing" in serial_lower or "tls-pairing" in serial_lower:
        conn = ConnectionType.WIRELESS_PAIRING
        logger.debug("Classified '%s' as %s (tls-pairing pattern)", cleaned_serial, conn.value)
        return conn

    if (
        "_adb-tls-connect" in serial_lower
        or "tls-connect" in serial_lower
        or "_adb._tcp" in serial_lower
        or "._tcp" in serial_lower
        or serial_lower.endswith("._tcp")
        or (serial_lower.startswith("adb-") and "_tcp" in serial_lower)
    ):
        conn = ConnectionType.WIRELESS_MDNS_TLS
        logger.debug(
            "Classified '%s' as %s (mDNS/TLS ZeroConf pattern)", cleaned_serial, conn.value
        )
        return conn

    # 3. Classic Wireless TCP/IP (host:port or ip:port)
    if ":" in cleaned_serial and not cleaned_serial.startswith("emulator-"):
        conn = ConnectionType.WIRELESS_TCPIP
        logger.debug("Classified '%s' as %s (host:port pattern)", cleaned_serial, conn.value)
        return conn

    # 4. Default to USB for physical hardware serials
    conn = ConnectionType.USB
    logger.debug("Classified '%s' as %s (default physical/USB)", cleaned_serial, conn.value)
    return conn
