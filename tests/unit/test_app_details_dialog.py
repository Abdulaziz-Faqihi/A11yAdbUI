"""Unit tests for the redesigned accessible AppDetailsDialog."""

import pytest
from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QGuiApplication, QKeyEvent
from PySide6.QtWidgets import QApplication

from a11yadbui.core.models.package_info import PackageInfo
from a11yadbui.presentation.dialogs.app_details_dialog import AppDetailsDialog


@pytest.fixture
def qapp() -> QApplication:
    """Fixture providing QApplication."""
    app = QApplication.instance()
    if not isinstance(app, QApplication):
        app = QApplication(["--platform", "offscreen"])
    return app


@pytest.fixture
def sample_package() -> PackageInfo:
    """Fixture providing a sample PackageInfo instance."""
    return PackageInfo(
        package_name="com.example.accessibleapp",
        label="Accessible App",
        version_name="2.1.0",
        version_code=42,
        is_system_app=False,
        is_enabled=True,
        installer="com.android.vending",
        code_path="/data/app/~~abc/com.example.accessibleapp-1/base.apk",
    )


def test_dialog_field_is_readonly_accessible_text_edit(
    qapp: QApplication, sample_package: PackageInfo
) -> None:
    """Verify that all properties are displayed in a continuous AccessibleTextEditReadOnly."""
    dialog = AppDetailsDialog(sample_package)

    assert dialog.details_edit.isReadOnly()
    text = dialog.details_edit.toPlainText()
    assert "Application Name: Accessible App" in text
    assert "Package ID: com.example.accessibleapp" in text
    assert "Version: 2.1.0" in text
    assert "Version Code: 42" in text
    assert "Installer: com.android.vending" in text
    assert "APK Path: /data/app/~~abc/com.example.accessibleapp-1/base.apk" in text
    assert "Type: User" in text
    assert "Status: Enabled" in text


def test_copy_information_copies_to_clipboard_and_announces(
    qapp: QApplication, sample_package: PackageInfo
) -> None:
    """Verify that Copy Information formats text, copies to clipboard, and sets status."""
    dialog = AppDetailsDialog(sample_package)

    dialog.copy_information()

    clipboard = QGuiApplication.clipboard()
    assert clipboard is not None
    clipboard_text = clipboard.text()

    assert "Application Name: Accessible App" in clipboard_text
    assert "Package ID: com.example.accessibleapp" in clipboard_text
    assert "Version: 2.1.0" in clipboard_text
    assert "Version Code: 42" in clipboard_text
    assert "Installer: com.android.vending" in clipboard_text
    assert "APK Path: /data/app/~~abc/com.example.accessibleapp-1/base.apk" in clipboard_text
    assert "Type: User" in clipboard_text
    assert "Status: Enabled" in clipboard_text

    assert dialog.status_label.text() == "Application information copied to clipboard."


def test_close_button_is_default(qapp: QApplication, sample_package: PackageInfo) -> None:
    """Verify that the Close button is set as default button."""
    dialog = AppDetailsDialog(sample_package)
    assert dialog.close_button.isDefault() is True


def test_escape_key_dismisses_dialog(qapp: QApplication, sample_package: PackageInfo) -> None:
    """Verify that pressing Escape dismisses the dialog via reject()."""
    dialog = AppDetailsDialog(sample_package)
    dialog.show()
    qapp.processEvents()

    rejected = False

    def on_rejected() -> None:
        nonlocal rejected
        rejected = True

    dialog.rejected.connect(on_rejected)

    esc_event = QKeyEvent(
        QEvent.Type.KeyPress,
        Qt.Key.Key_Escape,
        Qt.KeyboardModifier.NoModifier,
    )
    dialog.keyPressEvent(esc_event)

    assert esc_event.isAccepted()
    assert rejected is True
    dialog.close()
