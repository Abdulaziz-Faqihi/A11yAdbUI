"""Resolver for finding the active ADB executable."""

import os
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
        if which_adb and not _comes_from_implicit_current_directory(Path(which_adb)):
            return Path(which_adb)

        # shutil.which on Windows implicitly searches the current directory first,
        # which would let a stray adb.exe there hijack every ADB call. Search only
        # the absolute directories listed in PATH instead.
        return _search_absolute_path_entries(binary_name)


def _absolute_path_entries() -> list[Path]:
    entries: list[Path] = []
    for raw in os.environ.get("PATH", "").split(os.pathsep):
        raw = raw.strip().strip('"')
        if raw and os.path.isabs(raw):
            entries.append(Path(raw))
    return entries


def _comes_from_implicit_current_directory(candidate: Path) -> bool:
    """True if the found binary lives in the CWD and the CWD is not explicitly on PATH."""
    try:
        parent = candidate.resolve().parent
        cwd = Path.cwd().resolve()
    except OSError:
        return False
    if parent != cwd:
        return False
    return not any(_same_dir(entry, cwd) for entry in _absolute_path_entries())


def _same_dir(a: Path, b: Path) -> bool:
    try:
        return a.resolve() == b
    except OSError:
        return False


def _search_absolute_path_entries(binary_name: str) -> Path | None:
    for directory in _absolute_path_entries():
        candidate = directory / binary_name
        if candidate.is_file():
            return candidate
    return None
