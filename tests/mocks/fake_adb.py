"""Fake implementations of ADB protocols for testing without hardware."""

from pathlib import Path
from typing import Any

from a11yadbui.core.commands.adb_command import AdbCommand
from a11yadbui.core.enums.device_state import DeviceState
from a11yadbui.core.interfaces.adb import (
    AdbClient,
    AdbResult,
    AdbTransport,
    ProcessResult,
    ProcessRunner,
)
from a11yadbui.core.models.device import Device


class FakeProcessRunner(ProcessRunner):
    """Fake process runner returning pre-configured or default results."""

    def __init__(self, default_stdout: str = "", default_exit_code: int = 0) -> None:
        self.default_stdout = default_stdout
        self.default_exit_code = default_exit_code
        self.recorded_calls: list[dict[str, Any]] = []

    def run(
        self,
        executable: str | Path,
        args: list[str],
        cwd: Path | None = None,
        timeout: float | None = None,
    ) -> ProcessResult:
        self.recorded_calls.append(
            {
                "executable": str(executable),
                "args": list(args),
                "cwd": cwd,
                "timeout": timeout,
            }
        )
        return ProcessResult(
            exit_code=self.default_exit_code,
            stdout=self.default_stdout,
            stderr="",
        )


class FakeAdbTransport(AdbTransport):
    """Fake ADB transport recording commands and returning stubbed results."""

    def __init__(self, default_result: AdbResult | None = None) -> None:
        self.default_result = default_result or AdbResult(
            exit_code=0, stdout="fake output", stderr=""
        )
        self.executed_commands: list[tuple[AdbCommand, str | None]] = []

    def execute(
        self,
        command: AdbCommand,
        target_device: str | None = None,
        timeout: float | None = None,
    ) -> AdbResult:
        self.executed_commands.append((command, target_device))
        return self.default_result


class FakeAdbClient(AdbClient):
    """Fake ADB client providing simulated device list and command execution."""

    def __init__(self, devices: list[Device] | None = None) -> None:
        self.devices: list[Device] = (
            devices
            if devices is not None
            else [
                Device(
                    serial="emulator-5554",
                    state=DeviceState.CONNECTED,
                    model="sdk_gphone64_arm64",
                    manufacturer="Google",
                    android_version="14",
                    sdk_version="34",
                    connection_type="emulator",
                )
            ]
        )
        self.executed_commands: list[AdbCommand] = []

    def get_devices(self) -> list[Device]:
        return list(self.devices)

    def execute_command(
        self,
        command: AdbCommand,
        timeout: float | None = None,
    ) -> AdbResult:
        self.executed_commands.append(command)
        return AdbResult(exit_code=0, stdout="success", stderr="")
