"""Settings tab placeholder."""

from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget


class SettingsTab(QWidget):
    """Tab providing application preferences and ADB path configuration."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setAccessibleName("Settings Tab")
        self.setAccessibleDescription("Configure application settings, language, and ADB provider.")

        layout = QVBoxLayout(self)
        self.placeholder_label = QLabel("Settings view placeholder.", self)
        self.placeholder_label.setAccessibleName("Settings placeholder message")
        layout.addWidget(self.placeholder_label)
        layout.addStretch()
