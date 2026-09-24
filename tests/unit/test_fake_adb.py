"""Tests verifying dependency injection with fake ADB implementations without physical devices."""

from a11yadbui.core.commands.adb_command import AdbCommand
from a11yadbui.core.enums.device_state import DeviceState
from a11yadbui.core.interfaces.adb import AdbClient, AdbResult, AdbTransport, ProcessRunner
from a11yadbui.core.models.device import Device
from tests.mocks.fake_adb import FakeAdbClient, FakeAdbTransport, FakeProcessRunner


def test_fake_process_runner_injection() -> None:
    """Verify that FakeProcessRunner fulfills ProcessRunner protocol and records executions."""
    runner: ProcessRunner = FakeProcessRunner(default_stdout="Android Debug Bridge version 1.0.41")
    result = runner.run("adb.exe", ["version"])

    assert result.success is True
    assert "1.0.41" in result.stdout


def test_fake_adb_transport_injection() -> None:
    """Verify that FakeAdbTransport fulfills AdbTransport protocol without adb.exe."""
    expected_result = AdbResult(exit_code=0, stdout="Success\n", stderr="")
    transport: AdbTransport = FakeAdbTransport(default_result=expected_result)

    cmd = AdbCommand(command="install", arguments=["test.apk"])
    result = transport.execute(cmd, target_device="emulator-5554")

    assert result.success is True
    assert result.stdout == "Success\n"


def test_fake_adb_client_device_listing() -> None:
    """Verify that FakeAdbClient fulfills AdbClient protocol without physical hardware."""
    custom_device = Device(
        serial="test-serial-001",
        state=DeviceState.CONNECTED,
        model="Fake Phone",
        manufacturer="MockCorp",
        android_version="13",
        sdk_version="33",
        connection_type="usb",
    )
    client: AdbClient = FakeAdbClient(devices=[custom_device])

    devices = client.get_devices()
    assert len(devices) == 1
    assert devices[0].serial == "test-serial-001"
    assert devices[0].model == "Fake Phone"
    assert devices[0].state == DeviceState.CONNECTED

    cmd = AdbCommand(command="reboot", target_device="test-serial-001")
    exec_result = client.execute_command(cmd)
    assert exec_result.success is True
