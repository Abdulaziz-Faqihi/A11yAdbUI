"""Shell tab placeholder."""

from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget


class ShellTab(QWidget):
    """Tab providing ADB command execution and Android shell console."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setAccessibleName("Shell Tab")
        self.setAccessibleDescription("Execute ADB commands and access Android shell.")

        layout = QVBoxLayout(self)
        self.placeholder_label = QLabel("Shell and ADB console placeholder.", self)
        self.placeholder_label.setAccessibleName("Shell placeholder message")
        layout.addWidget(self.placeholder_label)
        layout.addStretch()
