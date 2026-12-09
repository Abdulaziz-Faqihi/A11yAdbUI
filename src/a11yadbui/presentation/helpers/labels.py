"""Translated display labels for core enum values shared by several views."""

from __future__ import annotations

from a11yadbui.core.enums.device_state import DeviceState
from a11yadbui.localization import _


def device_state_label(state: DeviceState) -> str:
    """Return a translated, user-facing description of a device state."""
    mapping = {
        DeviceState.CONNECTED: _("Connected / Authorized"),
        DeviceState.UNAUTHORIZED: _("Unauthorized (Accept prompt on device)"),
        DeviceState.OFFLINE: _("Device Offline"),
        DeviceState.CONNECTING: _("Connecting..."),
        DeviceState.DISCONNECTED: _("Disconnected"),
        DeviceState.UNKNOWN: _("Unknown State"),
    }
    return mapping.get(state, _("Unknown"))
