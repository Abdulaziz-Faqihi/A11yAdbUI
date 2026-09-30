"""Global pytest fixtures and configuration."""

import os
from collections.abc import Generator

import pytest
from PySide6.QtWidgets import QApplication

from a11yadbui.localization import set_language


@pytest.fixture(scope="session")
def qapp() -> QApplication:
    """Fixture providing a QApplication instance in offscreen mode."""
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    app = QApplication.instance()
    if app is None:
        return QApplication(["--platform", "offscreen"])
    assert isinstance(app, QApplication)
    return app


@pytest.fixture(autouse=True)
def reset_global_language() -> Generator[None, None, None]:
    """Ensure every test starts with English as the active language and clean state."""
    set_language("en")
    yield
    set_language("en")
