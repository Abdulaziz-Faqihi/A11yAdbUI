"""Core domain exceptions."""


class A11yAdbError(Exception):
    """Base exception for all A11yAdbUI errors."""


class AdbExecutionError(A11yAdbError):
    """Raised when an ADB command fails to execute or returns non-zero."""

    def __init__(
        self,
        message: str,
        command: str | None = None,
        exit_code: int | None = None,
        stderr: str = "",
    ) -> None:
        super().__init__(message)
        self.command = command
        self.exit_code = exit_code
        self.stderr = stderr


class InvalidOperationStateError(A11yAdbError):
    """Raised when an operation attempts an invalid lifecycle state transition."""


class OperationAlreadyRunningError(A11yAdbError):
    """Raised when an operation is started while another operation is already running."""
