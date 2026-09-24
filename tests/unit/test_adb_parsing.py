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

    offline = devices[1]
    assert offline.serial == "192.168.1.100:5555"
    assert offline.state == DeviceState.OFFLINE
    assert offline.connection_type == "network"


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
