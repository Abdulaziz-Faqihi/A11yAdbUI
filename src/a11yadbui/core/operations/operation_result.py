"""Data models for operation results and errors."""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class OperationError:
    """Detailed error information for failed or cancelled operations."""

    message: str
    technical_details: str | None = None
    exit_code: int | None = None
    stderr: str = ""
    is_cancelled: bool = False
    is_timeout: bool = False


@dataclass(frozen=True)
class OperationResult:
    """Outcome of an executed operation."""

    operation_id: str = ""
    success: bool = True
    data: Any = None
    error: OperationError | None = None

    @property
    def error_message(self) -> str:
        """Helper to obtain human-readable error string."""
        return self.error.message if self.error else ""
