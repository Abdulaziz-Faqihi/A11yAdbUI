"""ADB version domain model."""

from dataclasses import dataclass


@dataclass(frozen=True)
class AdbVersion:
    """Represents version information parsed from adb version."""

    raw: str
    version_string: str
    installed_path: str | None = None
