"""JSON-backed implementation of SettingsRepository."""

import json
import logging
import os
import sys
import tempfile
from pathlib import Path

from a11yadbui.core.interfaces.settings_repository import SettingsRepository
from a11yadbui.core.models.settings import AppSettings

logger = logging.getLogger(__name__)


def get_default_settings_path() -> Path:
    """Resolve cross-platform default configuration file path."""
    if sys.platform == "win32":
        app_data = os.environ.get("APPDATA")
        if app_data:
            return Path(app_data) / "tecwindow" / "a11yAdbUI" / "config" / "settings.json"
        return Path.home() / ".a11yadbui" / "config" / "settings.json"
    return Path.home() / ".config" / "a11yadbui" / "settings.json"


class JsonSettingsRepository(SettingsRepository):
    """Persists application preferences to JSON with atomic replacement and corruption safety."""

    def __init__(self, file_path: Path | str | None = None) -> None:
        self.file_path = Path(file_path) if file_path is not None else get_default_settings_path()

    def load(self) -> AppSettings:
        """Load stored preferences or return default AppSettings upon error or missing file."""
        if not self.file_path.is_file():
            return AppSettings()

        try:
            content = self.file_path.read_text(encoding="utf-8")
            if not content.strip():
                return AppSettings()
            data = json.loads(content)
            if not isinstance(data, dict):
                logger.warning("Settings file '%s' did not contain a JSON object.", self.file_path)
                return AppSettings()
            return AppSettings.from_dict(data)
        except (OSError, json.JSONDecodeError) as e:
            logger.warning(
                "Failed to load settings from '%s': %s. Falling back to defaults.",
                self.file_path,
                e,
            )
            return AppSettings()

    def save(self, settings: AppSettings) -> None:
        """Persist settings to disk atomically using temporary file replacement."""
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        serialized = json.dumps(settings.to_dict(), indent=2, ensure_ascii=False)

        # Atomic write pattern: write to temp file in same directory then replace
        temp_file = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=str(self.file_path.parent),
                delete=False,
                suffix=".tmp",
            ) as f:
                temp_file = Path(f.name)
                f.write(serialized)
                f.flush()
                os.fsync(f.fileno())

            temp_file.replace(self.file_path)
        except OSError as e:
            logger.error("Failed to save settings to '%s': %s", self.file_path, e)
            if temp_file is not None and temp_file.exists():
                try:
                    temp_file.unlink()
                except OSError:
                    pass
            raise
