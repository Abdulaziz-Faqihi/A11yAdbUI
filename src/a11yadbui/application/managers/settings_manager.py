"""SettingsManager coordinating application configuration, persistence, and ADB provider testing."""

import logging
import threading
from pathlib import Path

from a11yadbui.core.enums.settings_enums import AdbProviderType
from a11yadbui.core.events.event import SettingsChangedEvent
from a11yadbui.core.events.event_bus import EventBus
from a11yadbui.core.interfaces.adb import ProcessRunner
from a11yadbui.core.interfaces.adb_resolver import AdbResolver
from a11yadbui.core.interfaces.settings_repository import SettingsRepository
from a11yadbui.core.models.settings import AppSettings
from a11yadbui.core.state.application_state import ApplicationState
from a11yadbui.localization import _

logger = logging.getLogger(__name__)


class SettingsManager:
    """Coordinates application settings management, persistence, and ADB path verification."""

    def __init__(
        self,
        repository: SettingsRepository,
        adb_resolver: AdbResolver,
        process_runner: ProcessRunner,
        event_bus: EventBus,
        state: ApplicationState,
    ) -> None:
        self.repository = repository
        self.adb_resolver = adb_resolver
        self.process_runner = process_runner
        self.event_bus = event_bus
        self.state = state
        self._lock = threading.Lock()

        # Load initial settings
        with self._lock:
            self._settings = self.repository.load()
            self._sync_state_and_resolver()

    def _sync_state_and_resolver(self) -> None:
        """Synchronize application state and ADB resolver with current settings."""
        self.state.settings = self._settings.to_dict()
        if hasattr(self.adb_resolver, "set_custom_path"):
            if (
                self._settings.adb_provider == AdbProviderType.CUSTOM
                and self._settings.custom_adb_path
            ):
                self.adb_resolver.set_custom_path(self._settings.custom_adb_path)
            else:
                self.adb_resolver.set_custom_path(None)

    def get_settings(self) -> AppSettings:
        """Return the current active AppSettings."""
        with self._lock:
            return AppSettings.from_dict(self._settings.to_dict())

    def save_settings(self, settings: AppSettings) -> None:
        """Persist new settings, update state and resolver, and publish event.

        Args:
            settings: The new AppSettings instance to save.
        """
        with self._lock:
            self.repository.save(settings)
            self._settings = settings
            self._sync_state_and_resolver()

        self.event_bus.publish(SettingsChangedEvent(key="all", value=settings))

    def reset_to_defaults(self) -> AppSettings:
        """Reset settings to default values and persist them.

        Returns:
            The newly reset default AppSettings.
        """
        defaults = AppSettings()
        self.save_settings(defaults)
        return defaults

    def test_adb_path(self, path: str) -> tuple[bool, str]:
        """Test whether a given path is a valid working ADB executable.

        Executes '<path> version' using the process runner.

        Args:
            path: Executable path string to test.

        Returns:
            A tuple of (is_valid, message_or_version_output).
        """
        stripped_path = path.strip()
        if not stripped_path:
            return False, _("ADB path cannot be empty.")

        target_file = Path(stripped_path)
        if not target_file.is_file():
            return False, _("File does not exist: {path}").format(path=stripped_path)

        try:
            result = self.process_runner.run(stripped_path, ["version"], timeout=5.0)
            if result.exit_code == 0:
                output = result.stdout.strip()
                first_line = output.splitlines()[0] if output else _("ADB version ok")
                return True, first_line
            error_details = (result.stderr or result.stdout or "").strip()
            return (
                False,
                error_details
                or _("Process failed with exit code {code}").format(code=result.exit_code),
            )
        except Exception as ex:
            logger.warning("Failed testing ADB path %s: %s", stripped_path, ex)
            return False, str(ex)
