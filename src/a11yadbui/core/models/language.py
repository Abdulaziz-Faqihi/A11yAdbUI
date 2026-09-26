"""Language metadata domain models."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class LanguageInfo:
    """Represents an installed or built-in application language."""

    code: str
    name: str
    native_name: str
    path: Path | None = None

    @property
    def display_name(self) -> str:
        """Formatted label suitable for UI selectors (e.g. 'العربية (Arabic)')."""
        if self.native_name and self.native_name != self.name:
            return f"{self.native_name} ({self.name})"
        return self.name or self.code
