"""Accessible details dialog displaying comprehensive package metadata."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QAccessible, QAccessibleEvent, QGuiApplication, QKeyEvent
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from a11yadbui.core.models.package_info import PackageInfo
from a11yadbui.presentation.widgets import AccessibleTextEditReadOnly


class AppDetailsDialog(QDialog):
    """Accessible dialog presenting detailed information about an installed application.

    Presents package metadata in a single continuous read-only text view.
    """

    def __init__(self, package_info: PackageInfo, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.package_info = package_info

        title = f"Details - {package_info.display_name}"
        self.setWindowTitle(title)
        self.setModal(True)
        self.setAccessibleName(f"Application details for {package_info.display_name}")
        self.setAccessibleDescription(
            "Dialog displaying package details. Read continuous details or copy information."
        )
        self.resize(520, 380)

        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(10)

        # Label buddy for details view
        self.details_label = QLabel("&Application Details:", self)
        main_layout.addWidget(self.details_label)

        # Continuous read-only text edit
        self.details_edit = AccessibleTextEditReadOnly(self)
        self.details_edit.setAccessibleName(f"Application details for {package_info.display_name}")
        self.details_edit.setAccessibleDescription(
            "Continuous read-only details of the application. "
            "Use arrow keys to navigate, Tab to move to action buttons."
        )
        self.details_label.setBuddy(self.details_edit)
        self.details_edit.setPlainText(self.format_details_text())
        main_layout.addWidget(self.details_edit)

        # Live status announcement label
        self.status_label = QLabel(self)
        self.status_label.setAccessibleName("Status announcement")
        main_layout.addWidget(self.status_label)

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
