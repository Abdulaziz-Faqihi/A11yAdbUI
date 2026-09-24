"""Resolver for finding the active ADB executable."""

import shutil
import sys
from pathlib import Path

from a11yadbui.core.interfaces.adb_resolver import AdbResolver


class DefaultAdbResolver(AdbResolver):
    """Resolves ADB executable from custom setting, bundled tools, or system PATH."""

    def __init__(
        self,
        custom_adb_path: Path | str | None = None,
        bundled_search_dirs: list[Path] | None = None,
    ) -> None:
        self.custom_adb_path = Path(custom_adb_path) if custom_adb_path else None
        self.bundled_search_dirs = bundled_search_dirs or []

    def set_custom_path(self, path: Path | str | None) -> None:
        """Update the custom user-specified ADB path."""
        self.custom_adb_path = Path(path) if path else None

    def resolve_adb_path(self) -> Path | None:
        """Resolve the ADB path according to resolution precedence."""
        # 1. Custom path specified by user
        if self.custom_adb_path and self.custom_adb_path.is_file():
            return self.custom_adb_path

        # 2. Bundled platform-tools
        binary_name = "adb.exe" if sys.platform == "win32" else "adb"
        for directory in self.bundled_search_dirs:
            candidate = directory / binary_name
            if candidate.is_file():
                return candidate
            sub_candidate = directory / "platform-tools" / binary_name
            if sub_candidate.is_file():
                return sub_candidate

        # 3. System PATH fallback
        which_adb = shutil.which("adb")
        if which_adb:
            return Path(which_adb)

        return None
