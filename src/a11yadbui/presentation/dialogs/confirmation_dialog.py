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


class ConfirmationDialog(QDialog):
    """Accessible modal confirmation dialog for destructive actions."""

    def __init__(
        self,
        title: str,
        message: str,
        confirm_button_text: str = "Confirm",
        is_destructive: bool = True,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(True)
        self.setAccessibleName(title)
        self.setAccessibleDescription(message)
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
        self.cancel_button.setAccessibleDescription("Cancel this action and close the dialog.")
        self.cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(self.cancel_button)

        self.confirm_button = QPushButton(confirm_button_text, self)
        self.confirm_button.setAccessibleName(f"{confirm_button_text} action")
        self.confirm_button.setAccessibleDescription(f"Confirm and proceed with {title}.")
        self.confirm_button.clicked.connect(self.accept)
        button_layout.addWidget(self.confirm_button)

        layout.addLayout(button_layout)

        # Default keyboard focus on Cancel for destructive safety
        self.cancel_button.setDefault(True)
        self.cancel_button.setFocus(Qt.FocusReason.OtherFocusReason)

    @classmethod
    def confirm_action(
        cls,
        parent: QWidget | None,
        title: str,
        message: str,
        confirm_text: str = "Confirm",
    ) -> bool:
        """Helper to display confirmation dialog and return whether user confirmed."""
        dialog = cls(
            title=title,
            message=message,
            confirm_button_text=confirm_text,
            is_destructive=True,
            parent=parent,
        )
        return dialog.exec() == QDialog.DialogCode.Accepted
