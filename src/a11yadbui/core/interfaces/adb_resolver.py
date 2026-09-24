"""Interface for resolving the active ADB executable path."""

from pathlib import Path
from typing import Protocol


class AdbResolver(Protocol):
    """Protocol for resolving the location of the ADB executable."""

    def resolve_adb_path(self) -> Path | None:
        """Resolve the path to the active adb binary, or None if not found."""
        ...
