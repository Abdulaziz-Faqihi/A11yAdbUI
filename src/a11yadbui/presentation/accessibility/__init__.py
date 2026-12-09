"""Presentation accessibility utilities."""

from a11yadbui.presentation.accessibility.announcer import announce
from a11yadbui.presentation.accessibility.description_helper import (
    apply_accessible_descriptions,
    configure_accessible_description,
)

__all__ = [
    "announce",
    "apply_accessible_descriptions",
    "configure_accessible_description",
]
