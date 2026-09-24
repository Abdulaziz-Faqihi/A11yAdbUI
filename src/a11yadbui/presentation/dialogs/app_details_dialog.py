"""Accessible details dialog displaying comprehensive package metadata."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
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
            "Dialog displaying package name, version, state, type, and system paths."
        )
        self.resize(500, 320)

        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(14)

        form_layout = QFormLayout()
        form_layout.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        # Fields
        self._add_field(form_layout, "Application Label:", package_info.display_name)
        self._add_field(form_layout, "Package Name:", package_info.package_name)
        self._add_field(form_layout, "Type:", package_info.app_type_label)
        self._add_field(form_layout, "Status:", package_info.state_label)

        version_str = package_info.version_name or "Not available"
        if package_info.version_code is not None:
            version_str += f" (code {package_info.version_code})"
        self._add_field(form_layout, "Version:", version_str)

        if package_info.installer:
            self._add_field(form_layout, "Installer:", package_info.installer)

        if package_info.code_path:
            self._add_field(form_layout, "Code Path:", package_info.code_path)

        main_layout.addLayout(form_layout)
        main_layout.addStretch()

        # Close button
        button_layout = QHBoxLayout()
        button_layout.addStretch()

        self.close_button = QPushButton("&Close", self)
        self.close_button.setAccessibleName("Close details dialog")
        self.close_button.clicked.connect(self.accept)
        button_layout.addWidget(self.close_button)

        main_layout.addLayout(button_layout)
        self.close_button.setDefault(True)
        self.close_button.setFocus(Qt.FocusReason.OtherFocusReason)

    def _add_field(self, layout: QFormLayout, label_text: str, value_text: str) -> None:
        label = QLabel(label_text, self)
        value = QLabel(value_text, self)
        value.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByKeyboard)
        value.setAccessibleName(f"{label_text} {value_text}")
        layout.addRow(label, value)
