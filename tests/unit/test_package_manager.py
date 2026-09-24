"""Unit tests for PackageManager application manager."""

from pathlib import Path

from a11yadbui.application.managers.operation_manager import OperationManager
from a11yadbui.application.managers.package_manager import PackageManager
from a11yadbui.core.events.event_bus import EventBus
from a11yadbui.core.interfaces.adb import AdbResult
from a11yadbui.core.operations.cancellation import CancellationToken
from a11yadbui.core.state.application_state import ApplicationState
from tests.mocks.fake_adb import FakeAdbClient


def test_list_packages_parsing_and_filters() -> None:
    """Verify package listing properly categorizes user, system, and disabled packages."""
    stdout_f = (
        "package:/system/priv-app/Settings/Settings.apk=com.android.settings\n"
        "package:/data/app/com.example.userapp/base.apk=com.example.userapp\n"
        "package:/data/app/com.example.disabled/base.apk=com.example.disabled\n"
    )
    stdout_d = "package:com.example.disabled\n"

    responses = {
        "pm list packages -f -u": AdbResult(exit_code=0, stdout=stdout_f, stderr=""),
        "pm list packages -d": AdbResult(exit_code=0, stdout=stdout_d, stderr=""),
    }
    client = FakeAdbClient(responses=responses)
    bus = EventBus()
    state = ApplicationState()
    op_mgr = OperationManager(bus, state)
    pkg_mgr = PackageManager(client, op_mgr, bus, state)

    # 1. All packages
    all_pkgs = pkg_mgr.list_packages(serial="emulator-5554", filter_type="all")
    assert len(all_pkgs) == 3
    pkg_names = [p.package_name for p in all_pkgs]
    assert pkg_names == ["com.android.settings", "com.example.disabled", "com.example.userapp"]

    settings_pkg = next(p for p in all_pkgs if p.package_name == "com.android.settings")
    assert settings_pkg.is_system_app is True
    assert settings_pkg.is_enabled is True

    disabled_pkg = next(p for p in all_pkgs if p.package_name == "com.example.disabled")
    assert disabled_pkg.is_system_app is False
    assert disabled_pkg.is_enabled is False

    user_pkg = next(p for p in all_pkgs if p.package_name == "com.example.userapp")
    assert user_pkg.is_system_app is False
    assert user_pkg.is_enabled is True

    # 2. Filter user only
    user_pkgs = pkg_mgr.list_packages(serial="emulator-5554", filter_type="user")
    assert len(user_pkgs) == 2
    assert all(not p.is_system_app for p in user_pkgs)

    # 3. Filter system only
    sys_pkgs = pkg_mgr.list_packages(serial="emulator-5554", filter_type="system")
    assert len(sys_pkgs) == 1
    assert sys_pkgs[0].package_name == "com.android.settings"


def test_get_package_details() -> None:
    """Verify parsing dumpsys output for detailed package metadata."""
    dumpsys_output = (
        "Packages:\n"
        "  Package [com.example.app] (4a21e0):\n"
        "    userId=10185\n"
        "    codePath=/data/app/com.example.app\n"
        "    versionCode=42 minSdk=26 targetSdk=34\n"
        "    versionName=2.1.0\n"
        "    installerPackageName=com.android.vending\n"
        "    enabled=1\n"
    )
    responses = {
        "dumpsys package com.example.app": AdbResult(exit_code=0, stdout=dumpsys_output, stderr=""),
    }
    client = FakeAdbClient(responses=responses)
    bus = EventBus()
    state = ApplicationState()
    op_mgr = OperationManager(bus, state)
    pkg_mgr = PackageManager(client, op_mgr, bus, state)

    details = pkg_mgr.get_package_details("emulator-5554", "com.example.app")
    assert details.package_name == "com.example.app"
    assert details.version_name == "2.1.0"
    assert details.version_code == 42
    assert details.installer == "com.android.vending"
    assert details.code_path == "/data/app/com.example.app"
    assert details.is_system_app is False
    assert details.is_enabled is True


def test_install_apk_success_and_failure(tmp_path: Path) -> None:
    """Verify install_apk handles validation, success, failure explanations, and cancellation."""
    apk_file = tmp_path / "valid.apk"
    apk_file.write_text("dummy apk content")

    # 1. Nonexistent file
    client = FakeAdbClient()
    bus = EventBus()
    state = ApplicationState()
    op_mgr = OperationManager(bus, state)
    pkg_mgr = PackageManager(client, op_mgr, bus, state)

    res_missing = pkg_mgr.install_apk("emulator-5554", tmp_path / "missing.apk")
    assert res_missing.success is False
    assert "could not be found" in res_missing.error_message

    # 2. Success install
    client_success = FakeAdbClient(
        responses={"install": AdbResult(exit_code=0, stdout="Success\n", stderr="")}
    )
    pkg_mgr_success = PackageManager(client_success, op_mgr, bus, state)
    res_ok = pkg_mgr_success.install_apk("emulator-5554", apk_file)
    assert res_ok.success is True
    assert "installed successfully" in str(res_ok.data)

    # 3. Failure with explanation
    client_fail = FakeAdbClient(
        responses={
            "install": AdbResult(
                exit_code=1,
                stdout="Failure [INSTALL_FAILED_INSUFFICIENT_STORAGE]\n",
                stderr="",
            )
        }
    )
    pkg_mgr_fail = PackageManager(client_fail, op_mgr, bus, state)
    res_fail = pkg_mgr_fail.install_apk("emulator-5554", apk_file)
    assert res_fail.success is False
    assert "storage space" in res_fail.error_message

    # 4. Cancellation
    token = CancellationToken()
    token.cancel()
    res_cancel = pkg_mgr_fail.install_apk("emulator-5554", apk_file, cancellation_token=token)
    assert res_cancel.success is False
    assert "cancelled" in res_cancel.error_message.lower()


def test_package_lifecycle_operations() -> None:
    """Verify uninstall, clear_data, force_stop, enable, disable, and launch commands."""
    responses = {
        "uninstall": AdbResult(exit_code=0, stdout="Success\n", stderr=""),
        "pm clear": AdbResult(exit_code=0, stdout="Success\n", stderr=""),
        "am force-stop": AdbResult(exit_code=0, stdout="", stderr=""),
        "pm enable": AdbResult(
            exit_code=0,
            stdout="Package com.test.app new state: enabled\n",
            stderr="",
        ),
        "pm disable-user": AdbResult(
            exit_code=0,
            stdout="Package com.test.app new state: disabled-user\n",
            stderr="",
        ),
        "monkey": AdbResult(exit_code=0, stdout="Events injected: 1\n", stderr=""),
    }
    client = FakeAdbClient(responses=responses)
    bus = EventBus()
    state = ApplicationState()
    op_mgr = OperationManager(bus, state)
    pkg_mgr = PackageManager(client, op_mgr, bus, state)

    # Uninstall
    res_un = pkg_mgr.uninstall_package("emulator-5554", "com.test.app")
    assert res_un.success is True

    # Clear data
    res_cd = pkg_mgr.clear_data("emulator-5554", "com.test.app")
    assert res_cd.success is True

    # Force stop
    res_fs = pkg_mgr.force_stop("emulator-5554", "com.test.app")
    assert res_fs.success is True

    # Enable
    res_en = pkg_mgr.enable_package("emulator-5554", "com.test.app")
    assert res_en.success is True

    # Disable
    res_dis = pkg_mgr.disable_package("emulator-5554", "com.test.app")
    assert res_dis.success is True

    # Launch
    res_ln = pkg_mgr.launch_package("emulator-5554", "com.test.app")
    assert res_ln.success is True


def test_launch_package_no_launcher_activity() -> None:
    """Verify launch_package provides friendly explanation when app has no launcher activity."""
    responses = {
        "monkey": AdbResult(
            exit_code=255,
            stdout="** No activities found to run, queryIntentActivities returned 0\n",
            stderr="",
        )
    }
    client = FakeAdbClient(responses=responses)
    bus = EventBus()
    state = ApplicationState()
    op_mgr = OperationManager(bus, state)
    pkg_mgr = PackageManager(client, op_mgr, bus, state)

    res = pkg_mgr.launch_package("emulator-5554", "com.test.service")
    assert res.success is False
    assert "launchable home-screen activity" in res.error_message
