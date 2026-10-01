"""DeviceManager coordinating device discovery, tracking, and selection."""

from a11yadbui.core.commands.adb_command import AdbCommand
from a11yadbui.core.enums.device_state import DeviceState
from a11yadbui.core.enums.settings_enums import RebootMode
from a11yadbui.core.events.event import (
    CurrentDeviceChangedEvent,
    DeviceConnectedEvent,
    DeviceDisconnectedEvent,
    DeviceListChangedEvent,
    DeviceStateChangedEvent,
)
from a11yadbui.core.events.event_bus import EventBus
from a11yadbui.core.interfaces.adb import AdbClient
from a11yadbui.core.models.device import Device
from a11yadbui.core.operations.operation_result import OperationError, OperationResult
from a11yadbui.core.state.application_state import ApplicationState
from a11yadbui.localization import _


class DeviceManager:
    """Manages connected Android devices, tracks current device selection, and emits events."""

    def __init__(
        self,
        adb_client: AdbClient,
        event_bus: EventBus,
        state: ApplicationState,
    ) -> None:
        self.adb_client = adb_client
        self.event_bus = event_bus
        self.state = state

    def get_devices(self) -> list[Device]:
        """Return the current list of known devices."""
        return list(self.state.devices)

    def get_current_device(self) -> Device | None:
        """Return the currently selected active device."""
        return self.state.current_device

    def select_device(self, serial: str | None) -> None:
        """Set the active device by serial number, or deselect if None."""
        if serial is None:
            if self.state.current_device is not None:
                self.state.current_device = None
                self.event_bus.publish(CurrentDeviceChangedEvent(device=None))
            return

        matching = next((d for d in self.state.devices if d.serial == serial), None)
        if matching != self.state.current_device:
            self.state.current_device = matching
            self.event_bus.publish(CurrentDeviceChangedEvent(device=matching))

    def refresh_devices(self) -> list[Device]:
        """Query ADB for connected devices, reconcile changes, and publish lifecycle events."""
        discovered = self.adb_client.get_devices()

        prev_by_serial = {d.serial: d for d in self.state.devices}
        new_by_serial = {d.serial: d for d in discovered}

        # 1. Detect disconnected devices
        for serial in prev_by_serial:
            if serial not in new_by_serial:
                self.event_bus.publish(DeviceDisconnectedEvent(serial=serial))

        # 2. Detect newly connected devices
        for serial, device in new_by_serial.items():
            if serial not in prev_by_serial:
                self.event_bus.publish(DeviceConnectedEvent(device=device))

        # 3. Detect state changes for existing devices
        for serial, device in new_by_serial.items():
            if serial in prev_by_serial:
                prev_device = prev_by_serial[serial]
                if prev_device.state != device.state:
                    self.event_bus.publish(
                        DeviceStateChangedEvent(
                            device=device,
                            previous_state=prev_device.state,
                            new_state=device.state,
                        )
                    )

        # 4. Check if device list changed
        list_changed = prev_by_serial != new_by_serial
        self.state.devices = discovered
        if list_changed:
            self.event_bus.publish(DeviceListChangedEvent(devices=discovered))

        # 5. Reconcile current device
        if self.state.current_device is not None:
            current_serial = self.state.current_device.serial
            if current_serial in new_by_serial:
                # Device is still present, update reference if attributes changed
                updated_current = new_by_serial[current_serial]
                if self.state.current_device != updated_current:
                    self.state.current_device = updated_current
                    self.event_bus.publish(CurrentDeviceChangedEvent(device=updated_current))
            else:
                # Current device disappeared!
                self.state.current_device = None
                self.event_bus.publish(CurrentDeviceChangedEvent(device=None))
        else:
            # Auto-select the first connected device if none selected
            first_connected = next(
                (d for d in discovered if d.state == DeviceState.CONNECTED), None
            )
            if first_connected is not None:
                self.state.current_device = first_connected
                self.event_bus.publish(CurrentDeviceChangedEvent(device=first_connected))
            elif discovered:
                # Fallback to first device in list even if unauthorized/offline
                self.state.current_device = discovered[0]
                self.event_bus.publish(CurrentDeviceChangedEvent(device=discovered[0]))

        return discovered

    def reboot_device(self, serial: str, mode: RebootMode = RebootMode.SYSTEM) -> OperationResult:
        """Reboot an Android device into the specified mode.

        Args:
            serial: Serial number of the target device.
            mode: RebootMode enum (SYSTEM, RECOVERY, or BOOTLOADER).

        Returns:
            OperationResult indicating success or failure.
        """
        cmd = AdbCommand(
            command="reboot",
            arguments=list(mode.adb_args),
            target_device=serial,
        )
        result = self.adb_client.execute_command(cmd, target_device=serial)
        if result.success:
            return OperationResult(
                success=True,
                data=_("Device {serial} rebooted to {mode}").format(serial=serial, mode=mode.label),
            )
        return OperationResult(
            success=False,
            error=OperationError(
                message=_("Failed to reboot device {serial} to {mode}").format(
                    serial=serial, mode=mode.label
                ),
                technical_details=result.stderr,
                exit_code=result.exit_code,
                stderr=result.stderr,
            ),
        )

    def connect_wireless(self, host: str, port: int = 5555) -> OperationResult:
        """Connect to an Android device over TCP/IP wireless debugging.

        Args:
            host: Hostname or IP address of the device.
            port: Port number (default: 5555).

        Returns:
            OperationResult indicating connection success or failure.
        """
        host_clean = host.strip()
        if not host_clean:
            return OperationResult(
                success=False,
                error=OperationError(
                    message=_("Host/IP address cannot be empty."),
                ),
            )

        if not (1 <= port <= 65535):
            return OperationResult(
                success=False,
                error=OperationError(
                    message=_("Port must be between 1 and 65535."),
                ),
            )

        target = f"{host_clean}:{port}"
        cmd = AdbCommand(command="connect", arguments=[target])
        result = self.adb_client.execute_command(cmd)

        out = (result.stdout or "").strip()
        err = (result.stderr or "").strip()
        combined = f"{out}\n{err}".strip().lower()

        if (
            result.success
            and ("connected to" in combined or "already connected to" in combined)
            and "cannot connect" not in combined
            and "failed to connect" not in combined
        ):
            self.refresh_devices()
            return OperationResult(
                success=True,
                data=_("Successfully connected to {target}").format(target=target),
            )

        error_detail = err or out or _("Unknown connection failure.")
        return OperationResult(
            success=False,
            error=OperationError(
                message=_("Failed to connect to {target}").format(target=target),
                technical_details=error_detail,
                exit_code=result.exit_code,
                stderr=err,
            ),
        )

    def disconnect_wireless(self, host_or_serial: str | None = None) -> OperationResult:
        """Disconnect from a wireless Android device or all wireless devices.

        Args:
            host_or_serial: Specific host:port or serial to disconnect, or None for all.

        Returns:
            OperationResult indicating disconnection status.
        """
        args: list[str] = []
        if host_or_serial and host_or_serial.strip():
            args.append(host_or_serial.strip())

        cmd = AdbCommand(command="disconnect", arguments=args)
        result = self.adb_client.execute_command(cmd)

        out = (result.stdout or "").strip()
        err = (result.stderr or "").strip()
        combined = f"{out}\n{err}".strip().lower()

        has_error = (
            not result.success
            or "error:" in combined
            or "failed" in combined
            or "no such device" in combined
        )

        self.refresh_devices()

        if not has_error:
            if args:
                msg = _("Disconnected from {target}").format(target=args[0])
            else:
                msg = _("Disconnected all wireless devices.")
            return OperationResult(success=True, data=msg)

        error_detail = err or out or _("Disconnection failed.")
        return OperationResult(
            success=False,
            error=OperationError(
                message=_("Failed to disconnect wireless device."),
                technical_details=error_detail,
                exit_code=result.exit_code,
                stderr=result.stderr,
            ),
        )

    def pair_wireless(self, host: str, port: int, pairing_code: str) -> OperationResult:
        """Pair with an Android 11+ device using Wi-Fi pairing code and port.

        Args:
            host: Hostname or IP address displayed on the device pairing dialog.
            port: Pairing port displayed on the device.
            pairing_code: 6-digit Wi-Fi pairing code.

        Returns:
            OperationResult indicating pairing success or failure.
        """
        host_clean = host.strip()
        code_clean = pairing_code.strip()

        if not host_clean:
            return OperationResult(
                success=False,
                error=OperationError(
                    message=_("Host/IP address cannot be empty."),
                ),
            )

        if not (1 <= port <= 65535):
            return OperationResult(
                success=False,
                error=OperationError(
                    message=_("Port must be between 1 and 65535."),
                ),
            )

        if not (code_clean.isdigit() and len(code_clean) == 6):
            return OperationResult(
                success=False,
                error=OperationError(
                    message=_("Pairing code must be exactly 6 numeric digits."),
                ),
            )

        target = f"{host_clean}:{port}"
        cmd = AdbCommand(command="pair", arguments=[target, code_clean])
        result = self.adb_client.execute_command(cmd)

        out = (result.stdout or "").strip()
        err = (result.stderr or "").strip()
        combined = f"{out}\n{err}".strip().lower()

        if result.success and "successfully paired" in combined and "failed" not in combined:
            self.refresh_devices()
            return OperationResult(
                success=True,
                data=_("Successfully paired to {target}").format(target=target),
            )

        error_detail = err or out or _("Pairing failed.")
        return OperationResult(
            success=False,
            error=OperationError(
                message=_("Failed to pair with {target}").format(target=target),
                technical_details=error_detail,
                exit_code=result.exit_code,
                stderr=err,
            ),
        )
