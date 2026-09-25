"""Accessible details dialog displaying comprehensive package metadata."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QAccessible, QAccessibleEvent, QGuiApplication, QKeyEvent
from PySide6.QtWidgets import (
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from a11yadbui.core.models.package_info import PackageInfo


class AppDetailsDialog(QDialog):
    """Accessible dialog presenting detailed information about an installed application."""

    def __init__(self, package_info: PackageInfo, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.package_info = package_info

        title = f"Details - {package_info.display_name}"
        self.setWindowTitle(title)
        self.setModal(True)
        self.setAccessibleName(f"Application details for {package_info.display_name}")
        self.setAccessibleDescription(
            "Dialog displaying package details. Tab through read-only fields or copy information."
        )
        self.resize(520, 380)

        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(12)

        form_layout = QFormLayout()
        form_layout.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        # Field dictionaries and controls
        self._fields: dict[str, QLineEdit] = {}

        self.name_edit = self._add_field(
            form_layout, "Application &Name:", package_info.display_name, "Application name"
        )
        self.package_edit = self._add_field(
            form_layout, "&Package ID:", package_info.package_name, "Package identifier"
        )
        self.version_edit = self._add_field(
            form_layout,
            "&Version:",
            package_info.version_name or "Not available",
            "Version name",
        )
        self.version_code_edit = self._add_field(
            form_layout,
            "Version &Code:",
            str(package_info.version_code)
            if package_info.version_code is not None
            else "Not available",
            "Version code number",
        )
        self.installer_edit = self._add_field(
            form_layout,
            "&Installer:",
            package_info.installer or "Not available",
            "Installer source package",
        )
        self.path_edit = self._add_field(
            form_layout,
            "APK &Path:",
            package_info.code_path or "Not available",
            "Filesystem path to APK",
        )
        self.type_edit = self._add_field(
            form_layout, "&Type:", package_info.app_type_label, "Application type"
        )
        self.status_edit = self._add_field(
            form_layout, "&Status:", package_info.state_label, "Application status"
        )

        main_layout.addLayout(form_layout)

        # Live status announcement label
        self.status_label = QLabel(self)
        self.status_label.setAccessibleName("Status announcement")
        main_layout.addWidget(self.status_label)

        main_layout.addStretch()

        # Action buttons
        button_layout = QHBoxLayout()
        button_layout.setSpacing(10)

        self.copy_button = QPushButton("&Copy Information", self)
        self.copy_button.setAccessibleName("Copy Information")
        self.copy_button.setAccessibleDescription(
            "Copy all displayed application details to the clipboard"
        )
        self.copy_button.clicked.connect(self.copy_information)
        button_layout.addWidget(self.copy_button)

        button_layout.addStretch()

        self.close_button = QPushButton("&Close", self)
        self.close_button.setAccessibleName("Close")
        self.close_button.setAccessibleDescription("Close details dialog")
        self.close_button.setDefault(True)
        self.close_button.clicked.connect(self.accept)
        button_layout.addWidget(self.close_button)

        main_layout.addLayout(button_layout)

        self.close_button.setFocus(Qt.FocusReason.OtherFocusReason)

    def _add_field(
        self,
        layout: QFormLayout,
        label_text: str,
        value_text: str,
        accessible_name: str,
    ) -> QLineEdit:
        label = QLabel(label_text, self)
        line_edit = QLineEdit(value_text, self)
        line_edit.setReadOnly(True)
        line_edit.setAccessibleName(accessible_name)
        line_edit.setAccessibleDescription(f"Read-only value: {value_text}")
        label.setBuddy(line_edit)
        layout.addRow(label, line_edit)
        self._fields[accessible_name] = line_edit
        return line_edit

    def format_details_text(self) -> str:
        """Format all displayed properties into structured text."""
        p = self.package_info
        lines = [
            f"Application Name: {p.display_name}",
            f"Package ID: {p.package_name}",
            f"Version: {p.version_name or 'Not available'}",
            f"Version Code: {p.version_code if p.version_code is not None else 'Not available'}",
            f"Installer: {p.installer or 'Not available'}",
            f"APK Path: {p.code_path or 'Not available'}",
            f"Type: {p.app_type_label}",
            f"Status: {p.state_label}",
        ]
        return "\n".join(lines)

    def copy_information(self) -> None:
        """Copy formatted details to the clipboard and announce accessible feedback."""
        text = self.format_details_text()
        clipboard = QGuiApplication.clipboard()
        if clipboard is not None:
            clipboard.setText(text)

        feedback_msg = "Application information copied to clipboard."
        self.status_label.setText(feedback_msg)

        if QAccessible.isActive():
            event = QAccessibleEvent(self.status_label, QAccessible.Event.Alert)
            QAccessible.updateAccessibility(event)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        """Handle Escape key to dismiss the dialog immediately."""
        if event.key() == Qt.Key.Key_Escape:
            self.reject()
            event.accept()
            return
        super().keyPressEvent(event)
