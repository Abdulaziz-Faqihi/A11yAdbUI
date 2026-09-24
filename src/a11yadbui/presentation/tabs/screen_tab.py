"""Screen tab placeholder."""

from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget


class ScreenTab(QWidget):
    """Tab providing screenshot and screen recording tools."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setAccessibleName("Screen Tab")
        self.setAccessibleDescription("Capture screenshots and record device screen.")

        layout = QVBoxLayout(self)
        self.placeholder_label = QLabel("Screen tools placeholder.", self)
        self.placeholder_label.setAccessibleName("Screen placeholder message")
        layout.addWidget(self.placeholder_label)
        layout.addStretch()
