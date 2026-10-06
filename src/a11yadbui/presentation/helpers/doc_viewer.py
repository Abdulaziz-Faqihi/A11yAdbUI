"""Documentation resolution and viewer helper."""

import logging
import sys
from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QMessageBox, QWidget

from a11yadbui.localization import _

logger = logging.getLogger(__name__)


def get_docs_directory() -> Path:
    """Resolve the active docs directory across development and frozen environments."""
    if getattr(sys, "frozen", False):
        candidate = Path(sys.executable).parent / "docs"
        if candidate.is_dir():
            return candidate

    repo_root = Path(__file__).resolve().parents[4]
    candidate = repo_root / "docs"
    if candidate.is_dir():
        return candidate

    cwd_candidate = Path.cwd() / "docs"
    if cwd_candidate.is_dir():
        return cwd_candidate

    return Path("docs")


def open_documentation(doc_type: str, language: str = "en", parent: QWidget | None = None) -> bool:
    """Open documentation HTML file in user's default browser.

    Args:
        doc_type: 'user_guide' or 'whats_new'
        language: Language code such as 'ar' or 'en'
        parent: Optional parent widget for warning dialog if file is missing.

    Returns:
        True if the file was found and opened, False otherwise.
    """
    docs_dir = get_docs_directory()
    suffix = "ar" if language.lower().startswith("ar") else "en"
    filename = f"{doc_type}_{suffix}.html"
    target_path = docs_dir / filename

    if not target_path.exists():
        fallback_name = f"{doc_type}_en.html"
        target_path = docs_dir / fallback_name

    if target_path.exists():
        url = QUrl.fromLocalFile(str(target_path.resolve()))
        logger.info("Opening documentation: %s", url.toString())
        return bool(QDesktopServices.openUrl(url))

    logger.warning("Documentation file not found in: %s", docs_dir)
    if parent is not None:
        title = _("User Guide") if doc_type == "user_guide" else _("What's New")
        QMessageBox.warning(
            parent,
            title,
            _("The documentation file was not found:\n{path}").format(path=str(target_path)),
        )
    return False
