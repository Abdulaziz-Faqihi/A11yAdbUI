"""Automated screenshot capture for A11yAdbUI documentation."""

import sys
from pathlib import Path

# Ensure src and project root are on sys.path
REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "src"))
sys.path.insert(0, str(REPO_ROOT))


from a11yadbui.bootstrap import create_app  # noqa: E402
from a11yadbui.core.enums.device_state import DeviceState  # noqa: E402
from a11yadbui.core.models.adb_version import AdbVersion  # noqa: E402
from a11yadbui.core.models.device import Device  # noqa: E402
from a11yadbui.core.models.package_info import PackageInfo  # noqa: E402
from tests.mocks.fake_adb import FakeAdbClient  # noqa: E402


def capture_all() -> None:
    output_dir = REPO_ROOT / "docs" / "screenshots"
    output_dir.mkdir(parents=True, exist_ok=True)

    fake_device = Device(
        serial="emulator-5554",
        state=DeviceState.CONNECTED,
        model="Pixel 8 Pro",
        manufacturer="Google",
        android_version="14",
        sdk_version="34",
        connection_type="usb",
    )

    fake_client = FakeAdbClient(
        devices=[fake_device],
        version_info=AdbVersion(
            raw="Android Debug Bridge version 1.0.41\nVersion 34.0.5-12013333",
            version_string="1.0.41",
            installed_path="C:\\Android\\platform-tools\\adb.exe",
        ),
    )

    context = create_app(args=["--test"], adb_client=fake_client)
    qapp = context.qapp
    window = context.main_window
    window.resize(1024, 680)
    window.show()

    qapp.processEvents()

    # Discover and select device in state & manager
    context.device_manager.refresh_devices()
    context.device_manager.select_device("emulator-5554")
    qapp.processEvents()

    # Pre-populate some packages in apps tab
    sample_packages = [
        PackageInfo(
            package_name="com.android.chrome",
            installer=None,
            is_system_app=True,
            version_name="128.0.6613.88",
            version_code=661308833,
        ),
        PackageInfo(
            package_name="com.whatsapp",
            installer=None,
            is_system_app=False,
            version_name="2.24.18.77",
            version_code=241877000,
        ),
        PackageInfo(
            package_name="org.telegram.messenger",
            installer=None,
            is_system_app=False,
            version_name="10.14.5",
            version_code=50429,
        ),
        PackageInfo(
            package_name="com.google.android.youtube",
            installer=None,
            is_system_app=True,
            version_name="19.34.42",
            version_code=1545625440,
        ),
    ]
    if hasattr(window.apps_tab, "_all_packages"):
        window.apps_tab._all_packages = sample_packages
        window.apps_tab._displayed_packages = sample_packages
        window.apps_tab._populate_table(sample_packages)

    # Pre-populate some logcat output
    logcat_sample = (
        "10-06 18:42:01.120  1000  1234 I ActivityManager: Displayed com.whatsapp/.Main: +320ms\n"
        "10-06 18:42:02.450  1000  1234 D WindowManager: Relayout Window: viewVisibility=0\n"
        "10-06 18:42:03.001  5001  5001 I A11yAdbUI: Device connected: Pixel 8 Pro\n"
        "10-06 18:42:04.105  1000  1450 W PowerManager: Screen dim timed out; dimming screen\n"
        "10-06 18:42:05.900  1000  1234 I AudioService: Volume stream STREAM_MUSIC changed to 12\n"
    )
    if hasattr(window.logcat_tab, "log_edit"):
        window.logcat_tab.log_edit.setPlainText(logcat_sample)

    # Pre-populate shell tab
    if hasattr(window.shell_tab, "output_edit"):
        window.shell_tab.output_edit.setPlainText(
            "$ adb shell getprop ro.build.version.release\n14\n"
            "$ adb shell getprop ro.product.model\nPixel 8 Pro\n"
            "$ adb shell wm size\nPhysical size: 1344x2992\n"
        )

    tabs = [
        (0, "01_devices_tab.png"),
        (1, "02_apps_tab.png"),
        (2, "03_shell_tab.png"),
        (3, "04_logcat_tab.png"),
        (4, "05_screen_tab.png"),
        (5, "06_settings_tab.png"),
        (6, "07_about_tab.png"),
    ]

    for index, filename in tabs:
        window.tabs.setCurrentIndex(index)
        qapp.processEvents()
        pixmap = window.grab()
        file_path = output_dir / filename
        pixmap.save(str(file_path), "PNG")
        print(f"Captured {filename} ({pixmap.width()}x{pixmap.height()})")

    context.shutdown()
    print("All screenshots successfully captured!")


if __name__ == "__main__":
    capture_all()
