"""Accessible dialog displaying update details, release notes, and download progress."""

import logging
from typing import Any

from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from a11yadbui.core.models.update_info import UpdateInfo
from a11yadbui.infrastructure.updates.update_downloader import UpdateDownloader
from a11yadbui.infrastructure.updates.update_installer import launch_update_file
from a11yadbui.localization import _
from a11yadbui.presentation.widgets.accessible_text_edit import AccessibleTextEditReadOnly

logger = logging.getLogger(__name__)


class UpdateDialog(QDialog):
    """Accessible dialog showing new version, release notes, and progress bar for updates."""

    def __init__(self, update_info: UpdateInfo, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.update_info = update_info
        self.downloader: UpdateDownloader | None = None

        self.setWindowTitle(_("New Update Available"))
        self.setMinimumWidth(560)
        self.setMinimumHeight(400)
        self.setModal(True)
        self.setAccessibleName(_("New Update Available Dialog"))

        self._init_ui()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        # Header Title
        title_text = _("A new version is available: v{version}").format(
            version=self.update_info.version
        )
        if self.update_info.release_date:
            title_text += f" ({self.update_info.release_date})"
        self.title_label = QLabel(f"<h3>{title_text}</h3>", self)
        self.title_label.setAccessibleName(title_text)
        layout.addWidget(self.title_label)

        # Release Notes Label & Text Area
        self.notes_label = QLabel(_("Release Notes & What's New:"), self)
        layout.addWidget(self.notes_label)

        self.notes_edit = AccessibleTextEditReadOnly(self)
        self.notes_edit.set_accessible_name(_("Release Notes and Changelog"))
        self.notes_label.setBuddy(self.notes_edit)
        self.notes_edit.setPlainText(
            self.update_info.release_notes or _("No release notes provided.")
        )
        layout.addWidget(self.notes_edit)

        # Download Progress Bar (initially hidden)
        self.progress_bar = QProgressBar(self)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setAccessibleName(_("Update download progress"))
        self.progress_bar.hide()
        layout.addWidget(self.progress_bar)

        # Status / Feedback label
        self.status_label = QLabel("", self)
        self.status_label.setAccessibleName(_("Update Status"))
        layout.addWidget(self.status_label)

        # Action Buttons
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(8)

        self.copy_btn = QPushButton(_("&Copy Notes"), self)
        self.copy_btn.setAccessibleName(_("Copy Release Notes to Clipboard"))
        self.copy_btn.clicked.connect(self._on_copy_notes)
        btn_layout.addWidget(self.copy_btn)

        btn_layout.addStretch()

        self.update_btn = QPushButton(_("&Update Now"), self)
        self.update_btn.setAccessibleName(_("Download and install update now"))
        self.update_btn.setDefault(True)
        self.update_btn.clicked.connect(self._on_start_download)
        btn_layout.addWidget(self.update_btn)

        self.later_btn = QPushButton(_("&Later"), self)
        self.later_btn.setAccessibleName(_("Dismiss update for now"))
        self.later_btn.clicked.connect(self.reject)
        btn_layout.addWidget(self.later_btn)

        layout.addLayout(btn_layout)

    def _on_copy_notes(self) -> None:
        clipboard = QApplication.clipboard()
        clipboard.setText(self.update_info.release_notes)
        self.status_label.setText(_("Release notes copied to clipboard."))

    def _on_start_download(self) -> None:
        self.update_btn.setEnabled(False)
        self.update_btn.hide()
        self.copy_btn.setEnabled(False)

        self.later_btn.setText(_("&Cancel"))
        self.later_btn.setAccessibleName(_("Cancel update download"))
        self.later_btn.clicked.disconnect()
        self.later_btn.clicked.connect(self._on_cancel_download)

        self.progress_bar.setValue(0)
        self.progress_bar.show()
        self.status_label.setText(_("Downloading update... Please wait."))

        self.downloader = UpdateDownloader(
            download_url=self.update_info.download_url,
            target_version=self.update_info.version,
            expected_hash=self.update_info.expected_hash,
        )
        self.downloader.progress_updated.connect(self._on_progress_updated)
        self.downloader.download_complete.connect(self._on_download_complete)
        self.downloader.error_occurred.connect(self._on_download_error)
        self.downloader.start()

    def _on_progress_updated(self, progress: int) -> None:
        self.progress_bar.setValue(progress)
        self.status_label.setText(_("Downloading update: {percent}%").format(percent=progress))

    def _on_download_complete(self, file_path: str) -> None:
        self.progress_bar.setValue(100)
        self.status_label.setText(_("Download complete. Launching installer..."))

        QMessageBox.information(
            self,
            _("Update Downloaded"),
            _(
                "The update was downloaded successfully.\n"
                "The application will now close and apply the update."
            ),
        )

        self.accept()
        launch_update_file(file_path)

    def _on_download_error(self, error: str) -> None:
        QMessageBox.critical(self, _("Update Error"), error)
        self.progress_bar.hide()
        self.status_label.setText(error)

        self.update_btn.setEnabled(True)
        self.update_btn.show()
        self.copy_btn.setEnabled(True)

        self.later_btn.setText(_("&Later"))
        self.later_btn.setAccessibleName(_("Dismiss update for now"))
        self.later_btn.clicked.disconnect()
        self.later_btn.clicked.connect(self.reject)

    def _on_cancel_download(self) -> None:
        if self.downloader and self.downloader.isRunning():
            self.downloader.cancel()
            self.downloader.wait()
        self.reject()

    def closeEvent(self, event: Any) -> None:
        if self.downloader and self.downloader.isRunning():
            self.downloader.cancel()
            self.downloader.wait()
        super().closeEvent(event)
