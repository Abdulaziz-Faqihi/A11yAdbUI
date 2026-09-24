"""Tests for DefaultAdbResolver."""

from pathlib import Path
from unittest.mock import patch

from a11yadbui.infrastructure.adb.adb_resolver import DefaultAdbResolver


def test_resolver_custom_path_preference(tmp_path: Path) -> None:
    """Verify user-configured custom path takes priority when valid."""
    custom_adb = tmp_path / "custom_adb.exe"
    custom_adb.write_text("dummy binary")

    resolver = DefaultAdbResolver(custom_adb_path=custom_adb)
    resolved = resolver.resolve_adb_path()

    assert resolved == custom_adb


def test_resolver_bundled_path_resolution(tmp_path: Path) -> None:
    """Verify bundled directory search resolves when custom path is not set."""
    bundled_dir = tmp_path / "bundled"
    bundled_dir.mkdir()
    platform_tools = bundled_dir / "platform-tools"
    platform_tools.mkdir()

    import sys

    binary_name = "adb.exe" if sys.platform == "win32" else "adb"
    bundled_binary = platform_tools / binary_name
    bundled_binary.write_text("dummy binary")

    resolver = DefaultAdbResolver(bundled_search_dirs=[bundled_dir])
    resolved = resolver.resolve_adb_path()

    assert resolved == bundled_binary


def test_resolver_system_path_fallback() -> None:
    """Verify system PATH fallback via shutil.which when no bundled/custom binary exists."""
    resolver = DefaultAdbResolver(bundled_search_dirs=[])

    with patch("shutil.which", return_value="C:\\system\\platform-tools\\adb.exe"):
        resolved = resolver.resolve_adb_path()
        assert resolved == Path("C:\\system\\platform-tools\\adb.exe")


def test_resolver_not_found() -> None:
    """Verify returns None when no valid binary can be located."""
    resolver = DefaultAdbResolver(
        custom_adb_path=Path("/invalid/custom/path"),
        bundled_search_dirs=[Path("/invalid/bundled")],
    )

    with patch("shutil.which", return_value=None):
        resolved = resolver.resolve_adb_path()
        assert resolved is None
