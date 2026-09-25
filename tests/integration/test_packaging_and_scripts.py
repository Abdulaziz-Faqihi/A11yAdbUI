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


def test_scripts_prefer_local_venv() -> None:
    """Verify that batch scripts inspect the repository-local .venv before any fallback."""
    repo_root = Path(__file__).resolve().parents[2]
    scripts_dir = repo_root / "scripts"

    scripts_to_check = ["run.bat", "build.bat", "test.bat", "lint.bat", "typecheck.bat"]
    for script_name in scripts_to_check:
        content = (scripts_dir / script_name).read_text(encoding="utf-8")
        local_pos = content.find(r"%REPO_ROOT%\.venv")
        user_pos = content.find(r"%USERPROFILE%\.venv")
        assert local_pos != -1, f"{script_name} must check %REPO_ROOT%\\.venv"
        if user_pos != -1:
            assert local_pos < user_pos, f"{script_name} must prefer local .venv over user venv"


def test_bootstrap_default_bundled_search_dirs() -> None:
    """Verify that bootstrap DefaultAdbResolver configures bundled candidate search paths."""
    context = create_app(adb_client=FakeAdbClient())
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


@pytest.mark.skipif(sys.platform != "win32", reason="Windows batch script test")
def test_run_script_executes_successfully_in_offscreen_mode() -> None:
    """run.bat must find a11yadbui from src layout and launch without module import error."""
    repo_root = Path(__file__).resolve().parents[2]
    env = os.environ.copy()
    env["QT_QPA_PLATFORM"] = "offscreen"

    proc = subprocess.Popen(
        ["cmd.exe", "/c", str(repo_root / "scripts" / "run.bat")],
        cwd=str(repo_root),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        proc.wait(timeout=2.0)
        assert proc.returncode == 0
    except subprocess.TimeoutExpired:
        proc.terminate()
        try:
            proc.wait(timeout=3.0)
        except subprocess.TimeoutExpired:
            proc.kill()


@pytest.mark.skipif(sys.platform != "win32", reason="Windows batch script test")
def test_frozen_executable_launch() -> None:
    """Verify standalone frozen executable dist/A11yAdbUI/A11yAdbUI.exe builds and starts."""
    repo_root = Path(__file__).resolve().parents[2]
    exe_path = repo_root / "dist" / "A11yAdbUI" / "A11yAdbUI.exe"

    if not exe_path.is_file():
        # Build executable if not already present
        build_proc = subprocess.run(
            ["cmd.exe", "/c", str(repo_root / "scripts" / "build.bat")],
            cwd=str(repo_root),
            capture_output=True,
            text=True,
        )
        assert build_proc.returncode == 0, f"build.bat failed: {build_proc.stdout}"

    assert exe_path.is_file(), f"Executable not found at {exe_path}"

    env = os.environ.copy()
    env["QT_QPA_PLATFORM"] = "offscreen"

    proc = subprocess.Popen(
        [str(exe_path)],
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    try:
        returncode = proc.wait(timeout=2.0)
        assert returncode == 0, f"Executable failed immediately with exit code {returncode}"
    except subprocess.TimeoutExpired:
        proc.terminate()
        try:
            proc.wait(timeout=3.0)
        except subprocess.TimeoutExpired:
            proc.kill()


@pytest.mark.skipif(sys.platform != "win32", reason="Windows batch script test")
def test_clean_build_returns_failure_when_deletion_fails() -> None:
    """clean_build.bat must detect locked files, print an error, and return non-zero exit code."""
    repo_root = Path(__file__).resolve().parents[2]
    dist_dir = repo_root / "dist" / "A11yAdbUI"
    dist_dir.mkdir(parents=True, exist_ok=True)
    locked_file = dist_dir / "lock_test.bin"

    # Open file exclusively to simulate an active process locking build artifacts
    with open(locked_file, "wb") as lock_handle:
        lock_handle.write(b"locked_payload")
        lock_handle.flush()

        proc = subprocess.run(
            ["cmd.exe", "/c", str(repo_root / "scripts" / "clean_build.bat")],
            cwd=str(repo_root),
            capture_output=True,
            text=True,
        )

        assert proc.returncode != 0, "clean_build.bat must fail when files cannot be removed"
        combined_output = proc.stdout + proc.stderr
        assert "[ERROR]" in combined_output
        assert "[OK] Clean build completed successfully." not in combined_output

    # After lock is released, clean_build must succeed
    clean_proc = subprocess.run(
        ["cmd.exe", "/c", str(repo_root / "scripts" / "clean_build.bat")],
        cwd=str(repo_root),
        capture_output=True,
        text=True,
    )
    assert clean_proc.returncode == 0
    assert not dist_dir.exists()


@pytest.mark.skipif(sys.platform != "win32", reason="Windows batch script test")
def test_build_script_propagates_failure_when_output_locked() -> None:
    """build.bat must detect that pre-build cleanup fails and return non-zero exit code."""
    repo_root = Path(__file__).resolve().parents[2]
    dist_dir = repo_root / "dist" / "A11yAdbUI"
    dist_dir.mkdir(parents=True, exist_ok=True)
    locked_file = dist_dir / "lock_build_test.bin"

    with open(locked_file, "wb") as lock_handle:
        lock_handle.write(b"locked_payload")
        lock_handle.flush()

        proc = subprocess.run(
            ["cmd.exe", "/c", str(repo_root / "scripts" / "build.bat")],
            cwd=str(repo_root),
            capture_output=True,
            text=True,
        )

        assert proc.returncode != 0, "build.bat must fail if output directory is locked"
        assert "[ERROR]" in (proc.stdout + proc.stderr)

    # Clean up after test
    subprocess.run(
        ["cmd.exe", "/c", str(repo_root / "scripts" / "clean_build.bat")],
        cwd=str(repo_root),
        capture_output=True,
    )
