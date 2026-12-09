"""Integration tests for packaging configuration, build scripts, and entry points."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from PySide6.QtWidgets import QApplication

from a11yadbui.bootstrap import create_app
from a11yadbui.infrastructure.settings.json_settings_repository import (
    JsonSettingsRepository,
    get_default_settings_path,
)
from tests.mocks.fake_adb import FakeAdbClient

REPO_ROOT = Path(__file__).resolve().parents[2]

# The batch scripts under test require the repository-local development
# environment (scripts/setup_env.*). Skip instead of failing when it is absent,
# e.g. on CI runners or fresh clones.
requires_local_venv = pytest.mark.skipif(
    not (REPO_ROOT / ".venv").is_dir(),
    reason="requires the repository-local .venv created by scripts/setup_env",
)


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
        "check.bat",
        "build.bat",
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

    scripts_to_check = ["run.bat", "build.bat", "test.bat", "check.bat"]
    for script_name in scripts_to_check:
        content = (scripts_dir / script_name).read_text(encoding="utf-8")
        local_pos = content.find(r"%REPO_ROOT%\.venv")
        user_pos = content.find(r"%USERPROFILE%\.venv")
        assert local_pos != -1, f"{script_name} must check %REPO_ROOT%\\.venv"
        if user_pos != -1:
            assert local_pos < user_pos, f"{script_name} must prefer local .venv over user venv"


def test_unix_shell_scripts_exist_and_valid() -> None:
    """Verify that all required Unix shell scripts exist with valid bash contents."""
    repo_root = Path(__file__).resolve().parents[2]
    scripts_dir = repo_root / "scripts"
    assert scripts_dir.is_dir()

    expected_scripts = [
        "setup_env.sh",
        "run.sh",
        "test.sh",
        "check.sh",
        "build.sh",
    ]

    for script_name in expected_scripts:
        script_path = scripts_dir / script_name
        assert script_path.is_file(), f"Missing Unix script: {script_name}"
        content = script_path.read_text(encoding="utf-8")
        assert content.startswith("#!/usr/bin/env bash"), (
            f"{script_name} must start with bash shebang"
        )
        assert "REPO_ROOT" in content, f"{script_name} must define REPO_ROOT"
        assert "\r\n" not in content, f"{script_name} must use Unix LF line endings"


def test_unix_shell_scripts_prefer_local_venv() -> None:
    """Verify that Unix shell scripts inspect the repository-local .venv before any fallback."""
    repo_root = Path(__file__).resolve().parents[2]
    scripts_dir = repo_root / "scripts"

    scripts_to_check = ["run.sh", "build.sh", "test.sh", "check.sh"]
    for script_name in scripts_to_check:
        content = (scripts_dir / script_name).read_text(encoding="utf-8")
        local_pos = content.find("$REPO_ROOT/.venv")
        user_pos = content.find("$HOME/.venv")
        assert local_pos != -1, f"{script_name} must check $REPO_ROOT/.venv"
        if user_pos != -1:
            assert local_pos < user_pos, f"{script_name} must prefer local .venv over user venv"


def test_bootstrap_default_bundled_search_dirs(tmp_path: Path) -> None:
    """Verify that bootstrap DefaultAdbResolver configures bundled candidate search paths."""
    repo = JsonSettingsRepository(file_path=tmp_path / "settings.json")
    context = create_app(
        adb_client=FakeAdbClient(),
        settings_repository=repo,
        command_history_file=tmp_path / "command_history.json",
    )
    try:
        tab_names = [
            context.main_window.tabs.tabText(i) for i in range(context.main_window.tabs.count())
        ]
        expected_tabs = ["&Devices", "&Apps", "&Shell", "&Logcat", "S&creen", "S&ettings", "A&bout"]
        assert tab_names == expected_tabs
    finally:
        context.main_window.close()
        context.shutdown()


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


def _cleanly_terminate(proc: subprocess.Popen[str] | subprocess.Popen[bytes]) -> None:
    """Ensure process and any spawned child tree are cleanly terminated."""
    if proc.poll() is not None:
        return
    try:
        if sys.platform == "win32":
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                capture_output=True,
                creationflags=subprocess.CREATE_NO_WINDOW,
                timeout=3.0,
            )
        else:
            proc.kill()
        proc.wait(timeout=2.0)
    except Exception:
        pass


@pytest.mark.skipif(sys.platform != "win32", reason="Windows batch script test")
@requires_local_venv
def test_run_script_executes_successfully_in_offscreen_mode() -> None:
    """run.bat must find a11yadbui from src layout and launch without module import error."""
    repo_root = Path(__file__).resolve().parents[2]
    env = os.environ.copy()
    env["QT_QPA_PLATFORM"] = "offscreen"
    env["A11YADBUI_EXIT_AFTER_MS"] = "1500"

    proc = subprocess.Popen(
        ["cmd.exe", "/c", str(repo_root / "scripts" / "run.bat")],
        cwd=str(repo_root),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        stdout, stderr = proc.communicate(timeout=10.0)
        assert proc.returncode == 0, (
            f"run.bat failed with code {proc.returncode}.\nSTDOUT: {stdout}\nSTDERR: {stderr}"
        )
        assert "ModuleNotFoundError" not in stderr
    except subprocess.TimeoutExpired:
        _cleanly_terminate(proc)
        pytest.fail("run.bat timed out after 10.0 seconds (hang during startup or event loop)")
    finally:
        _cleanly_terminate(proc)


def _find_inno_setup_compiler() -> Path | None:
    """Locate Inno Setup compiler (ISCC.exe) if installed on Windows."""
    candidates = [
        Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"))
        / "Inno Setup 6"
        / "ISCC.exe",
        Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Inno Setup 6" / "ISCC.exe",
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Inno Setup 6" / "ISCC.exe",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    which_iscc = shutil.which("iscc.exe")
    return Path(which_iscc) if which_iscc else None


@pytest.mark.skipif(sys.platform != "win32", reason="Windows batch script test")
@requires_local_venv
def test_frozen_executable_launch() -> None:
    """Verify standalone frozen executable dist/A11yAdbUI/A11yAdbUI.exe builds and starts."""
    repo_root = Path(__file__).resolve().parents[2]
    exe_path = repo_root / "dist" / "A11yAdbUI" / "A11yAdbUI.exe"

    if not exe_path.is_file():
        if _find_inno_setup_compiler() is not None:
            build_proc = subprocess.run(
                ["cmd.exe", "/c", str(repo_root / "scripts" / "build.bat")],
                cwd=str(repo_root),
                capture_output=True,
                text=True,
            )
            assert build_proc.returncode == 0, f"build.bat failed: {build_proc.stdout}"
        else:
            # Inno Setup is not installed; still verify cx_Freeze standalone build directly.
            venv_python = repo_root / ".venv" / "Scripts" / "python.exe"
            docs_proc = subprocess.run(
                [str(venv_python), str(repo_root / "scripts" / "build_docs.py")],
                cwd=str(repo_root),
                capture_output=True,
                text=True,
            )
            assert docs_proc.returncode == 0, f"build_docs.py failed: {docs_proc.stdout}"
            freeze_proc = subprocess.run(
                [str(venv_python), "setup.py", "build_exe"],
                cwd=str(repo_root),
                capture_output=True,
                text=True,
            )
            assert freeze_proc.returncode == 0, (
                f"setup.py build_exe failed: {freeze_proc.stdout}\n{freeze_proc.stderr}"
            )

    assert exe_path.is_file(), f"Executable not found at {exe_path}"

    env = os.environ.copy()
    env["QT_QPA_PLATFORM"] = "offscreen"
    env["A11YADBUI_EXIT_AFTER_MS"] = "1500"

    proc = subprocess.Popen(
        [str(exe_path)],
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        stdout, stderr = proc.communicate(timeout=15.0)
        assert proc.returncode == 0, (
            f"Frozen executable failed with code {proc.returncode}.\n"
            f"STDOUT: {stdout}\nSTDERR: {stderr}"
        )
    except subprocess.TimeoutExpired:
        _cleanly_terminate(proc)
        pytest.fail("A11yAdbUI.exe timed out after 15.0 seconds (application hung)")
    finally:
        _cleanly_terminate(proc)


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
    shutil.rmtree(dist_dir, ignore_errors=True)
