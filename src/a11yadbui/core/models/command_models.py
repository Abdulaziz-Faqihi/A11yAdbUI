"""Domain models for command execution and console results."""

from dataclasses import dataclass

from a11yadbui.core.enums.command_mode import CommandMode


@dataclass(frozen=True)
class CommandExecutionResult:
    """Result of an ADB or Android shell command execution."""

    command: str
    mode: CommandMode
    exit_code: int
    stdout: str
    stderr: str
    target_device: str | None = None
    is_cancelled: bool = False
    execution_time_seconds: float = 0.0

    @property
    def success(self) -> bool:
        """Check if command executed with exit code 0 and was not cancelled."""
        return self.exit_code == 0 and not self.is_cancelled

    @property
    def has_output(self) -> bool:
        """Check if command produced either stdout or stderr."""
        return bool(self.stdout.strip() or self.stderr.strip())
