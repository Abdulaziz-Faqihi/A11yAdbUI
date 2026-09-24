"""Logcat tab placeholder."""

from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget


class LogcatTab(QWidget):
    """Tab providing live Logcat streaming and filtering."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setAccessibleName("Logcat Tab")
        self.setAccessibleDescription("View and filter real-time device system logs.")

        layout = QVBoxLayout(self)
        self.placeholder_label = QLabel("Logcat viewer placeholder.", self)
        self.placeholder_label.setAccessibleName("Logcat placeholder message")
        layout.addWidget(self.placeholder_label)
        layout.addStretch()
