"""Tests for ADB output parsing in StandardAdbClient."""

from a11yadbui.core.enums.device_state import DeviceState
from a11yadbui.core.interfaces.adb import AdbResult
from a11yadbui.infrastructure.adb.adb_client import StandardAdbClient
from tests.mocks.fake_adb import FakeAdbTransport


def _make_client(stdout: str) -> StandardAdbClient:
    result = AdbResult(exit_code=0, stdout=stdout, stderr="")
    transport = FakeAdbTransport(default_result=result)
    return StandardAdbClient(transport=transport)


def test_parse_adb_version_output() -> None:
    """Verify parsing standard adb version output."""
    raw_output = (
        "Android Debug Bridge version 1.0.41\n"
        "Version 34.0.5-10900870\n"
        "Installed as C:\\platform-tools\\adb.exe\n"
        "Running on Windows 10.0.22631\n"
    )
    client = _make_client(raw_output)

    version = client.get_version()
    assert version.version_string == "1.0.41"
    assert version.installed_path == "C:\\platform-tools\\adb.exe"
    assert "Android Debug Bridge version 1.0.41" in version.raw


def test_parse_devices_empty() -> None:
    """Verify empty device list when no devices are attached."""
    raw_output = "List of devices attached\n\n"
    client = _make_client(raw_output)

    devices = client.get_devices()
    assert devices == []


def test_parse_devices_single_authorized() -> None:
    """Verify parsing a single authorized connected device."""
    raw_output = (
        "List of devices attached\n"
        "emulator-5554          device product:sdk_gphone64_arm64 "
        "model:sdk_gphone64_arm64 device:emu64a transport_id:1\n"
    )
    client = _make_client(raw_output)

    devices = client.get_devices()
    assert len(devices) == 1
    d = devices[0]
    assert d.serial == "emulator-5554"
    assert d.state == DeviceState.CONNECTED
    assert d.model == "sdk_gphone64_arm64"
    assert d.connection_type == "emulator"


def test_parse_devices_unauthorized_and_offline() -> None:
    """Verify parsing unauthorized and offline device states."""
    raw_output = (
        "List of devices attached\n"
        "R58N204XYZ             unauthorized transport_id:2\n"
        "192.168.1.100:5555     offline transport_id:3\n"
    )
    client = _make_client(raw_output)

    devices = client.get_devices()
    assert len(devices) == 2

    unauth = devices[0]
    assert unauth.serial == "R58N204XYZ"
    assert unauth.state == DeviceState.UNAUTHORIZED
    assert unauth.connection_type == "usb"
    assert unauth.is_wireless is False

    offline = devices[1]
    assert offline.serial == "192.168.1.100:5555"
    assert offline.state == DeviceState.OFFLINE
    assert offline.connection_type == "wireless_tcpip"
    assert offline.is_wireless is True


def test_parse_devices_with_daemon_startup_noise() -> None:
    """Verify daemon startup warnings and notices are ignored cleanly."""
    raw_output = (
        "* daemon not running; starting now at tcp:5037\n"
        "* daemon started successfully\n"
        "List of devices attached\n"
        "RF8M300ABC            device model:Galaxy_S20\n"
    )
    client = _make_client(raw_output)

    devices = client.get_devices()
    assert len(devices) == 1
    assert devices[0].serial == "RF8M300ABC"
    assert devices[0].state == DeviceState.CONNECTED
    assert devices[0].model == "Galaxy_S20"
    assert devices[0].connection_type == "usb"
    assert devices[0].is_wireless is False


def test_parse_devices_malformed_and_blank_lines() -> None:
    """Verify malformed lines do not cause parsing crashes."""
    raw_output = (
        "\n"
        "   \n"
        "random unexpected output line\n"
        "another-garbage-token\n"
        "988776655              device\n"
    )
    client = _make_client(raw_output)

    devices = client.get_devices()
    assert len(devices) == 1
    assert devices[0].serial == "988776655"
    assert devices[0].state == DeviceState.CONNECTED


def test_connection_type_classification_regression() -> None:
    """Regression tests for connection type classification across all transports."""
    raw_output = (
        "List of devices attached\n"
        "R58M34ABCDE            device product:oriole model:Pixel_6 transport_id:1\n"
        "0123456789ABCDEF        device usb:1-1 model:HTC_One transport_id:2\n"
        "192.168.1.50:5555       device product:raven model:Pixel_6_Pro transport_id:3\n"
        "[fe80::1%eth0]:5555     device product:raven model:Pixel_6_Pro transport_id:4\n"
        "adb-89c758f6-7k9A9_adb-tls-connect._tcp device model:Pixel_7 transport_id:5\n"
        "adb-12345678-abcde._adb-tls-pairing._tcp device model:Pixel_8 transport_id:6\n"
        "adb-abcdef01-2345._adb._tcp device model:Galaxy_S22 transport_id:7\n"
        "emulator-5554           device model:sdk_gphone64_arm64 transport_id:8\n"
    )
    client = _make_client(raw_output)
    devices = client.get_devices()
    assert len(devices) == 8

    # 1. Standard USB device
    dev_usb = devices[0]
    assert dev_usb.serial == "R58M34ABCDE"
    assert dev_usb.connection_type == "usb"
    assert dev_usb.is_wireless is False
    assert dev_usb.is_emulator is False

    # 2. USB device with usb:1-1 metadata
    dev_usb_meta = devices[1]
    assert dev_usb_meta.connection_type == "usb"
    assert dev_usb_meta.is_wireless is False

    # 3. Classic Wireless TCP/IP
    dev_tcp = devices[2]
    assert dev_tcp.serial == "192.168.1.50:5555"
    assert dev_tcp.connection_type == "wireless_tcpip"
    assert dev_tcp.is_wireless is True
    assert dev_tcp.is_emulator is False

    # 4. IPv6 Wireless TCP/IP
    dev_ipv6 = devices[3]
    assert dev_ipv6.connection_type == "wireless_tcpip"
    assert dev_ipv6.is_wireless is True

    # 5. Android 11+ Wireless mDNS / TLS connect (REGRESSION: was incorrectly classified as USB)
    dev_tls_connect = devices[4]
    assert dev_tls_connect.serial == "adb-89c758f6-7k9A9_adb-tls-connect._tcp"
    assert dev_tls_connect.connection_type == "wireless_mdns_tls"
    assert dev_tls_connect.is_wireless is True
    assert dev_tls_connect.connection_type != "usb"

    # 6. Android 11+ Wireless Pairing mDNS instance
    dev_tls_pair = devices[5]
    assert dev_tls_pair.serial == "adb-12345678-abcde._adb-tls-pairing._tcp"
    assert dev_tls_pair.connection_type == "wireless_pairing"
    assert dev_tls_pair.is_wireless is True
    assert dev_tls_pair.connection_type != "usb"

    # 7. Legacy mDNS wireless instance
    dev_mdns_legacy = devices[6]
    assert dev_mdns_legacy.connection_type == "wireless_mdns_tls"
    assert dev_mdns_legacy.is_wireless is True
    assert dev_mdns_legacy.connection_type != "usb"

    # 8. Local Android Emulator
    dev_emu = devices[7]
    assert dev_emu.serial == "emulator-5554"
    assert dev_emu.connection_type == "emulator"
    assert dev_emu.is_emulator is True
    assert dev_emu.is_wireless is False
