"""Domain models for screen capture and screen recording."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ScreenshotResult:
    """Represents a captured screenshot from an Android device."""

    data: bytes
    format: str = "png"
    width: int | None = None
    height: int | None = None

    @property
    def size_bytes(self) -> int:
        """Byte size of the raw screenshot data."""
        return len(self.data)


@dataclass(frozen=True)
class RecordingResult:
    """Represents the outcome of a device screen recording operation."""

    local_path: Path
    device_path: str = ""
    duration_seconds: float | None = None
    size_bytes: int | None = None
    success: bool = True
    cleanup_succeeded: bool = True
    message: str = ""
