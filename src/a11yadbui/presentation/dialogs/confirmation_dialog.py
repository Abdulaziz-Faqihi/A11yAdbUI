"""Accessible confirmation dialog for destructive package operations."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from a11yadbui.presentation.accessibility import apply_accessible_descriptions


class ConfirmationDialog(QDialog):
    """Accessible modal confirmation dialog for destructive actions."""

    def __init__(
        self,
        title: str,
        message: str,
        confirm_button_text: str = "Confirm",
        is_destructive: bool = True,
        parent: QWidget | None = None,
        *,
        enable_detailed_descriptions: bool = True,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(True)
        self.setAccessibleName(title)
        self._enable_detailed_descriptions = enable_detailed_descriptions
        self.resize(460, 200)

        layout = QVBoxLayout(self)
        layout.setSpacing(16)

        # Message label
        self.message_label = QLabel(message, self)
        self.message_label.setWordWrap(True)
        self.message_label.setAccessibleName("Confirmation description")
        layout.addWidget(self.message_label)

        layout.addStretch()

        # Action buttons
        button_layout = QHBoxLayout()
        button_layout.addStretch()

        self.cancel_button = QPushButton("&Cancel", self)
        self.cancel_button.setAccessibleName("Cancel action")
        self.cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(self.cancel_button)

        self.confirm_button = QPushButton(confirm_button_text, self)
        self.confirm_button.setAccessibleName(f"{confirm_button_text} action")
        self.confirm_button.clicked.connect(self.accept)
        button_layout.addWidget(self.confirm_button)

        layout.addLayout(button_layout)

        self.apply_detailed_descriptions(self._enable_detailed_descriptions)

        # Default keyboard focus on Cancel for destructive safety
        self.cancel_button.setDefault(True)
        self.cancel_button.setFocus(Qt.FocusReason.OtherFocusReason)

    def apply_detailed_descriptions(self, enabled: bool) -> None:
        """Apply or clear detailed accessible descriptions for ConfirmationDialog controls."""
        self._enable_detailed_descriptions = enabled
        descriptions = {
            self: self.message_label.text(),
            self.cancel_button: "Cancel this action and close the dialog.",
            self.confirm_button: f"Confirm and proceed with {self.windowTitle()}.",
        }
        apply_accessible_descriptions(descriptions, enabled=enabled)

    @classmethod
    def confirm_action(
        cls,
        parent: QWidget | None,
        title: str,
        message: str,
        confirm_text: str = "Confirm",
        enable_detailed_descriptions: bool = True,
    ) -> bool:
        """Helper to display confirmation dialog and return whether user confirmed."""
        dialog = cls(
            title=title,
            message=message,
            confirm_button_text=confirm_text,
            is_destructive=True,
            parent=parent,
            enable_detailed_descriptions=enable_detailed_descriptions,
        )
        return dialog.exec() == QDialog.DialogCode.Accepted
