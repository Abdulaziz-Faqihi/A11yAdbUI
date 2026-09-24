"""Operation status enumeration."""

from enum import Enum, auto


class OperationStatus(Enum):
    """Represents the lifecycle state of an asynchronous operation."""

    PENDING = auto()
    RUNNING = auto()
    CANCELLING = auto()
    COMPLETED = auto()
    FAILED = auto()
    CANCELLED = auto()
