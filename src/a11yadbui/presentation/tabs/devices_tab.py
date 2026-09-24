"""Devices tab placeholder."""

from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget


class DevicesTab(QWidget):
    """Tab displaying connected Android devices and device details."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setAccessibleName("Devices Tab")
        self.setAccessibleDescription("Manage and view connected Android devices.")

        layout = QVBoxLayout(self)
        self.placeholder_label = QLabel(
            "Devices view placeholder. Connect a device to begin.", self
        )
        self.placeholder_label.setAccessibleName("Devices placeholder message")
        layout.addWidget(self.placeholder_label)
        layout.addStretch()
