"""Standard implementation of AdbClient using AdbTransport."""

import re
from collections.abc import Iterator

from a11yadbui.core.commands.adb_command import AdbCommand
from a11yadbui.core.enums.device_state import DeviceState
from a11yadbui.core.interfaces.adb import AdbClient, AdbResult, AdbTransport
from a11yadbui.core.models.adb_version import AdbVersion
from a11yadbui.core.models.device import Device
from a11yadbui.core.operations.cancellation import CancellationToken


class StandardAdbClient(AdbClient):
    """Executes higher-level ADB queries and parses device and version outputs."""

    def __init__(self, transport: AdbTransport) -> None:
        self.transport = transport

    def execute_command(
        self,
        command: AdbCommand,
        target_device: str | None = None,
        timeout: float | None = None,
        cancellation_token: CancellationToken | None = None,
        binary: bool = False,
    ) -> AdbResult:
        """Execute a raw ADB command through transport."""
        return self.transport.execute(
            command,
            target_device=target_device,
            timeout=timeout,
            cancellation_token=cancellation_token,
            binary=binary,
        )

    def stream_command(
        self,
        command: AdbCommand,
        target_device: str | None = None,
        cancellation_token: CancellationToken | None = None,
    ) -> Iterator[str]:
        """Stream output lines of an ADB command through transport."""
        return self.transport.stream(
            command,
            target_device=target_device,
            cancellation_token=cancellation_token,
        )

    def get_version(self) -> AdbVersion:
        """Query and parse 'adb version' output."""
        result = self.transport.execute(AdbCommand(command="version"))
        if not result.success:
            return AdbVersion(
                raw=result.stderr or result.stdout,
                version_string="unknown",
            )

        raw = result.stdout.strip()
        version_match = re.search(r"Android Debug Bridge version\s+([\d.]+)", raw, re.IGNORECASE)
        version_string = version_match.group(1) if version_match else "unknown"

        installed_match = re.search(r"Installed as\s+(.+)", raw, re.IGNORECASE)
        installed_path = installed_match.group(1).strip() if installed_match else None

        return AdbVersion(
            raw=raw,
            version_string=version_string,
            installed_path=installed_path,
        )

    def get_devices(self) -> list[Device]:
        """Query 'adb devices -l' and parse into structured Device domain models."""
        result = self.transport.execute(AdbCommand(command="devices", arguments=["-l"]))
        if not result.success:
            return []

        devices: list[Device] = []
        for line in result.stdout.splitlines():
            device = self._parse_device_line(line)
            if device is not None:
                devices.append(device)

        return devices

    def _parse_device_line(self, line: str) -> Device | None:
        """Parse a single line from 'adb devices -l'. Returns None for headers/noise."""
        cleaned = line.strip()
        if not cleaned:
            return None

        # Skip ADB daemon messages and header
        if cleaned.startswith("*") or cleaned.lower().startswith("list of devices attached"):
            return None

        parts = cleaned.split()
        if len(parts) < 2:
            return None

        serial = parts[0]
        raw_state = parts[1].lower()

        # Map state string to DeviceState enum
        state_mapping = {
            "device": DeviceState.CONNECTED,
            "unauthorized": DeviceState.UNAUTHORIZED,
            "offline": DeviceState.OFFLINE,
            "connecting": DeviceState.CONNECTING,
            "disconnected": DeviceState.DISCONNECTED,
        }
        if raw_state not in state_mapping:
            return None
        state = state_mapping[raw_state]

        # Parse metadata key:value pairs from remainder of parts
        metadata: dict[str, str] = {}
        for part in parts[2:]:
            if ":" in part:
                k, v = part.split(":", 1)
                metadata[k.lower()] = v

        model = metadata.get("model")
        # Determine connection type
        if ":" in serial and not serial.startswith("emulator-"):
            connection_type = "network"
        elif serial.startswith("emulator-"):
            connection_type = "emulator"
        else:
            connection_type = "usb"

        return Device(
            serial=serial,
            state=state,
            model=model,
            connection_type=connection_type,
        )

    def close(self) -> None:
        """Close ADB client and underlying transport/processes."""
        if hasattr(self.transport, "close"):
            self.transport.close()
