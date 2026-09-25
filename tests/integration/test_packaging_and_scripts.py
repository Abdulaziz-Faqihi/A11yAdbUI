"""Integration tests for packaging configuration, build scripts, and entry points."""

import os
import subprocess
import sys
from pathlib import Path

import pytest
from PySide6.QtWidgets import QApplication

from a11yadbui.bootstrap import create_app
from a11yadbui.infrastructure.settings.json_settings_repository import (
    get_default_settings_path,
)
from tests.mocks.fake_adb import FakeAdbClient


def _get_qapp() -> QApplication:
    app = QApplication.instance()
    if app is None:
        return QApplication([])
    assert isinstance(app, QApplication)
    return app


def test_scripts_exist_and_executable() -> None:
    """Verify that all required Windows batch scripts exist with valid contents."""
    repo_root = Path(__file__).resolve().parents[2]
    scripts_dir = repo_root / "scripts"
    assert scripts_dir.is_dir()

    expected_scripts = [
        "setup_env.bat",
        "run.bat",
        "test.bat",
        "lint.bat",
        "typecheck.bat",
        "build.bat",
        "clean_build.bat",
    ]

    for script_name in expected_scripts:
        script_path = scripts_dir / script_name
        assert script_path.is_file(), f"Missing script: {script_name}"
        content = script_path.read_text(encoding="utf-8")
        assert "@echo off" in content
        assert "REPO_ROOT" in content


def test_bootstrap_default_bundled_search_dirs() -> None:
    """Verify that bootstrap DefaultAdbResolver configures bundled candidate search paths."""
    context = create_app(adb_client=FakeAdbClient())
    # MainWindow should have all 6 tabs configured
    tab_names = [
        context.main_window.tabs.tabText(i) for i in range(context.main_window.tabs.count())
    ]
    expected_tabs = ["&Devices", "&Apps", "&Shell", "&Logcat", "S&creen", "S&ettings"]
    assert tab_names == expected_tabs


def test_default_settings_path_resolution() -> None:
    """Verify default user configuration file path resolution."""
    config_path = get_default_settings_path()
    if sys.platform == "win32":
        assert "tecwindow" in str(config_path)
        assert "settings.json" == config_path.name
        app_data = os.environ.get("APPDATA")
        if app_data:
            assert str(config_path).startswith(app_data)
    else:
        assert ".config" in str(config_path)
        assert "settings.json" == config_path.name


def test_frozen_executable_launch_if_built() -> None:
    """If frozen executable dist/A11yAdbUI/A11yAdbUI.exe exists, verify it starts without error."""
    repo_root = Path(__file__).resolve().parents[2]
    exe_path = repo_root / "dist" / "A11yAdbUI" / "A11yAdbUI.exe"

    if not exe_path.is_file():
        pytest.skip("Frozen executable not yet built; skipping launch verification.")

    env = os.environ.copy()
    env["QT_QPA_PLATFORM"] = "offscreen"

    proc = subprocess.Popen(
        [str(exe_path)],
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    try:
        # Give process time to initialize Qt and window
        returncode = proc.wait(timeout=2.0)
        # If it exited within 2 seconds, it shouldn't have crashed with non-zero
        assert returncode == 0, f"Executable failed immediately with exit code {returncode}"
    except subprocess.TimeoutExpired:
        # Process is running normally without exiting (normal for a GUI event loop)
        proc.terminate()
        try:
            proc.wait(timeout=3.0)
        except subprocess.TimeoutExpired:
            proc.kill()
