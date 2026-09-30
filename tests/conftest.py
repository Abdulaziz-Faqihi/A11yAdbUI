"""Global pytest fixtures and configuration."""

from __future__ import annotations

from collections.abc import Generator

import pytest

from a11yadbui.localization import set_language


@pytest.fixture(autouse=True)
def reset_global_language() -> Generator[None, None, None]:
    """Ensure every test starts with English as the active language and clean state."""
    set_language("en")
    yield
    set_language("en")
