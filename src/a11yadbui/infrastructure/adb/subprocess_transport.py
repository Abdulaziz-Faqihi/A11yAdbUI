"""ADB transport implementation using ProcessRunner."""

import logging
from collections.abc import Iterator

from a11yadbui.core.commands.adb_command import AdbCommand
from a11yadbui.core.interfaces.adb import AdbResult, AdbTransport, ProcessRunner
from a11yadbui.core.interfaces.adb_resolver import AdbResolver
from a11yadbui.core.operations.cancellation import CancellationToken
from a11yadbui.infrastructure.logging.logger_config import sanitize_adb_args

logger = logging.getLogger(__name__)


class SubprocessAdbTransport(AdbTransport):
    """Executes ADB commands by translating structured commands to process invocations."""

    def __init__(self, process_runner: ProcessRunner, adb_resolver: AdbResolver) -> None:
        self.process_runner = process_runner
        self.adb_resolver = adb_resolver

    def execute(
        self,
        command: AdbCommand,
        target_device: str | None = None,
        timeout: float | None = None,
        cancellation_token: CancellationToken | None = None,
        binary: bool = False,
    ) -> AdbResult:
        """Translate structured command into adb arguments and execute."""
        adb_path = self.adb_resolver.resolve_adb_path()
        if not adb_path:
            logger.error("AdbTransport execution failed: ADB executable could not be resolved.")
            return AdbResult(
                exit_code=-1,
                stdout="",
                stderr="ADB executable could not be found. Please check bundled tools or PATH.",
                stdout_bytes=b"",
            )

        args: list[str] = []
        target = target_device or command.target_device
        if target:
            args.extend(["-s", target])

        args.append(command.command)
        args.extend(command.arguments)

        # Sanitize the full argument vector (including the subcommand) so that
        # secrets such as Wi-Fi pairing codes are detected and redacted.
        logger.debug(
            "AdbTransport executing adb command='%s' target='%s' args=%s",
            command.command,
            target,
            sanitize_adb_args([command.command, *command.arguments])[1:],
        )

        proc_result = self.process_runner.run(
            executable=adb_path,
            args=args,
            timeout=timeout,
            cancellation_token=cancellation_token,
            binary=binary,
        )

        logger.debug(
            "AdbTransport completed adb command='%s' (exit_code=%s)",
            command.command,
            proc_result.exit_code,
        )

        return AdbResult(
            exit_code=proc_result.exit_code,
            stdout=proc_result.stdout,
            stderr=proc_result.stderr,
            stdout_bytes=proc_result.stdout_bytes,
        )

    def stream(
        self,
        command: AdbCommand,
        target_device: str | None = None,
        cancellation_token: CancellationToken | None = None,
    ) -> Iterator[str]:
        """Stream output lines of an ADB command through ProcessRunner."""
        adb_path = self.adb_resolver.resolve_adb_path()
        if not adb_path:
            return

        args: list[str] = []
        target = target_device or command.target_device
        if target:
            args.extend(["-s", target])

        args.append(command.command)
        args.extend(command.arguments)

        yield from self.process_runner.stream(
            executable=adb_path,
            args=args,
            cancellation_token=cancellation_token,
        )

    def close(self) -> None:
        """Close transport and terminate runner resources."""
        if hasattr(self.process_runner, "close"):
            self.process_runner.close()
