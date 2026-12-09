"""CommandManager application service coordinating ADB Console and Android Shell execution."""

import logging
import re
import shlex
import time

from a11yadbui.application.managers.operation_manager import OperationManager
from a11yadbui.core.commands.adb_command import AdbCommand
from a11yadbui.core.enums.command_mode import CommandMode
from a11yadbui.core.enums.device_state import DeviceState
from a11yadbui.core.events.event_bus import EventBus
from a11yadbui.core.interfaces.adb import AdbClient
from a11yadbui.core.models.command_models import CommandExecutionResult
from a11yadbui.core.models.device import Device
from a11yadbui.core.operations.cancellation import CancellationToken
from a11yadbui.core.state.application_state import ApplicationState
from a11yadbui.localization import _

logger = logging.getLogger(__name__)

GLOBAL_ADB_COMMANDS = {
    "devices",
    "version",
    "help",
    "start-server",
    "kill-server",
    "connect",
    "disconnect",
    "pair",
    "mdns",
}

SHELL_METACHAR_PATTERN = re.compile(r"[|;&><`$]")


class CommandManager:
    """Coordinates execution of raw ADB commands and Android device shell commands."""

    def __init__(
        self,
        adb_client: AdbClient,
        operation_manager: OperationManager,
        event_bus: EventBus,
        state: ApplicationState,
    ) -> None:
        self.adb_client = adb_client
        self.operation_manager = operation_manager
        self.event_bus = event_bus
        self.state = state

    def _get_device(self, serial: str | None) -> Device | None:
        """Look up device by serial or return current device."""
        if serial:
            if self.state.current_device and self.state.current_device.serial == serial:
                return self.state.current_device
            for d in self.state.devices:
                if d.serial == serial:
                    return d
            return None
        return self.state.current_device

    def parse_adb_command(
        self,
        command_line: str,
        default_serial: str | None = None,
    ) -> tuple[AdbCommand, bool]:
        """Parse command line into structured AdbCommand.

        Returns:
            Tuple of (AdbCommand, requires_device: bool).

        Raises:
            ValueError: If command line is empty or invalid.
        """
        raw = command_line.strip()
        if not raw:
            raise ValueError(_("Command cannot be empty."))

        try:
            tokens = shlex.split(raw)
        except ValueError as e:
            raise ValueError(_("Invalid command syntax: {error}").format(error=e)) from e

        if not tokens:
            raise ValueError(_("Command cannot be empty."))

        # Strip leading 'adb' or 'adb.exe' if present
        if tokens[0].lower() in {"adb", "adb.exe"}:
            tokens = tokens[1:]

        if not tokens:
            raise ValueError(_("Missing ADB subcommand after 'adb'."))

        target_device: str | None = None
        remaining: list[str] = []
        i = 0
        while i < len(tokens):
            token = tokens[i]
            if token == "-s" and i + 1 < len(tokens):
                target_device = tokens[i + 1]
                i += 2
            elif token.startswith("-s") and len(token) > 2:
                target_device = token[2:]
                i += 1
            else:
                remaining.append(token)
                i += 1

        if not remaining:
            raise ValueError(_("Missing ADB subcommand."))

        subcommand = remaining[0]
        arguments = remaining[1:]
        requires_device = subcommand.lower() not in GLOBAL_ADB_COMMANDS

        final_target = target_device or (default_serial if requires_device else None)

        return (
            AdbCommand(
                command=subcommand,
                arguments=arguments,
                target_device=final_target,
            ),
            requires_device,
        )

    def execute_adb_command(
        self,
        command_line: str,
        serial: str | None = None,
        cancellation_token: CancellationToken | None = None,
    ) -> CommandExecutionResult:
        """Execute a structured command in ADB Console mode."""
        start_time = time.time()
        raw = command_line.strip()
        if not raw:
            return CommandExecutionResult(
                command=command_line,
                mode=CommandMode.ADB_CONSOLE,
                exit_code=-1,
                stdout="",
                stderr=_("Error: Command is empty."),
            )

        try:
            adb_cmd, requires_device = self.parse_adb_command(raw, default_serial=serial)
        except ValueError as e:
            return CommandExecutionResult(
                command=command_line,
                mode=CommandMode.ADB_CONSOLE,
                exit_code=-1,
                stdout="",
                stderr=_("Error parsing command: {error}").format(error=e),
                execution_time_seconds=time.time() - start_time,
            )

        target_device = adb_cmd.target_device
        if requires_device:
            device = self._get_device(target_device)
            if device is None or device.state != DeviceState.CONNECTED:
                return CommandExecutionResult(
                    command=command_line,
                    mode=CommandMode.ADB_CONSOLE,
                    exit_code=-1,
                    stdout="",
                    stderr=_(
                        "Error: Command '{command}' requires a connected Android device, "
                        "but no active device is available or ready."
                    ).format(command=adb_cmd.command),
                    target_device=target_device,
                    execution_time_seconds=time.time() - start_time,
                )

        if cancellation_token and cancellation_token.is_cancelled:
            return CommandExecutionResult(
                command=command_line,
                mode=CommandMode.ADB_CONSOLE,
                exit_code=-1,
                stdout="",
                stderr=_("Command execution was cancelled."),
                target_device=target_device,
                is_cancelled=True,
                execution_time_seconds=time.time() - start_time,
            )

        res = self.adb_client.execute_command(
            adb_cmd,
            target_device=target_device,
            cancellation_token=cancellation_token,
        )

        elapsed = time.time() - start_time
        is_cancelled = bool(cancellation_token and cancellation_token.is_cancelled)

        return CommandExecutionResult(
            command=command_line,
            mode=CommandMode.ADB_CONSOLE,
            exit_code=-1 if is_cancelled else res.exit_code,
            stdout=res.stdout,
            stderr=res.stderr,
            target_device=target_device,
            is_cancelled=is_cancelled,
            execution_time_seconds=elapsed,
        )

    def execute_shell_command(
        self,
        command_line: str,
        serial: str | None = None,
        advanced_mode: bool = False,
        cancellation_token: CancellationToken | None = None,
    ) -> CommandExecutionResult:
        """Execute a command directly in Android Shell mode."""
        start_time = time.time()
        raw = command_line.strip()
        if not raw:
            return CommandExecutionResult(
                command=command_line,
                mode=CommandMode.ANDROID_SHELL,
                exit_code=-1,
                stdout="",
                stderr=_("Error: Shell command is empty."),
            )

        target_serial = serial or (
            self.state.current_device.serial if self.state.current_device else None
        )
        device = self._get_device(target_serial)
        if device is None or device.state != DeviceState.CONNECTED or not target_serial:
            return CommandExecutionResult(
                command=command_line,
                mode=CommandMode.ANDROID_SHELL,
                exit_code=-1,
                stdout="",
                stderr=_(
                    "Error: Android Shell requires an active connected Android device. "
                    "Please connect and select a device first."
                ),
                target_device=target_serial,
                execution_time_seconds=time.time() - start_time,
            )

        if not advanced_mode:
            # Check for shell metacharacters in safe mode
            if SHELL_METACHAR_PATTERN.search(raw):
                return CommandExecutionResult(
                    command=command_line,
                    mode=CommandMode.ANDROID_SHELL,
                    exit_code=-1,
                    stdout="",
                    stderr=_(
                        "Error: Shell chaining, redirection, or variables (|, ;, &, >, <, `, $) "
                        "require Advanced Mode. Please enable Advanced Mode to execute "
                        "compound commands."
                    ),
                    target_device=target_serial,
                    execution_time_seconds=time.time() - start_time,
                )

            try:
                tokens = shlex.split(raw)
            except ValueError as e:
                return CommandExecutionResult(
                    command=command_line,
                    mode=CommandMode.ANDROID_SHELL,
                    exit_code=-1,
                    stdout="",
                    stderr=_("Error parsing shell command: {error}").format(error=e),
                    target_device=target_serial,
                    execution_time_seconds=time.time() - start_time,
                )
            # `adb shell` joins its arguments with spaces and hands the result to the
            # device's /system/bin/sh, which would re-split and expand them. Quote
            # every token so the device receives exactly the arguments the user typed
            # (spaces preserved, no globbing or other shell interpretation).
            args = [shlex.quote(token) for token in tokens]
        else:
            # In Advanced Mode, pass raw command string as single argument to
            # Android's sh interpreter
            args = [raw]

        cmd = AdbCommand(command="shell", arguments=args, target_device=target_serial)

        if cancellation_token and cancellation_token.is_cancelled:
            return CommandExecutionResult(
                command=command_line,
                mode=CommandMode.ANDROID_SHELL,
                exit_code=-1,
                stdout="",
                stderr=_("Shell command execution was cancelled."),
                target_device=target_serial,
                is_cancelled=True,
                execution_time_seconds=time.time() - start_time,
            )

        res = self.adb_client.execute_command(
            cmd,
            target_device=target_serial,
            cancellation_token=cancellation_token,
        )

        elapsed = time.time() - start_time
        is_cancelled = bool(cancellation_token and cancellation_token.is_cancelled)

        return CommandExecutionResult(
            command=command_line,
            mode=CommandMode.ANDROID_SHELL,
            exit_code=-1 if is_cancelled else res.exit_code,
            stdout=res.stdout,
            stderr=res.stderr,
            target_device=target_serial,
            is_cancelled=is_cancelled,
            execution_time_seconds=elapsed,
        )
