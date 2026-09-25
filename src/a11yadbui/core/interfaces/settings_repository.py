"""Settings repository interface definition."""

from typing import Protocol

from a11yadbui.core.models.settings import AppSettings


class SettingsRepository(Protocol):
    """Protocol for persisting and loading application preferences."""

    def load(self) -> AppSettings:
        """Load and return stored preferences, falling back to defaults if not found."""
        ...

    def save(self, settings: AppSettings) -> None:
        """Persist settings to permanent storage."""
        ...
