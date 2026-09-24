"""Apps tab placeholder."""

from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget


class AppsTab(QWidget):
    """Tab displaying installed Android packages and application management actions."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setAccessibleName("Apps Tab")
        self.setAccessibleDescription(
            "Manage installed applications, install, and uninstall packages."
        )

        layout = QVBoxLayout(self)
        self.placeholder_label = QLabel("Applications view placeholder.", self)
        self.placeholder_label.setAccessibleName("Apps placeholder message")
        layout.addWidget(self.placeholder_label)
        layout.addStretch()
