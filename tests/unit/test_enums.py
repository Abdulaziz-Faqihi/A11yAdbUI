"""Tests for core domain enumerations."""

from a11yadbui.core.enums.device_state import DeviceState
from a11yadbui.core.enums.operation_status import OperationStatus


def test_device_state_members() -> None:
    """Verify DeviceState has all expected architectural states."""
    expected_states = {
        "UNKNOWN",
        "CONNECTING",
        "CONNECTED",
        "UNAUTHORIZED",
        "OFFLINE",
        "DISCONNECTED",
    }
    actual_states = {state.name for state in DeviceState}
    assert actual_states == expected_states


def test_operation_status_members() -> None:
    """Verify OperationStatus has all expected architectural states."""
    expected_statuses = {
        "PENDING",
        "RUNNING",
        "CANCELLING",
        "COMPLETED",
        "FAILED",
        "CANCELLED",
    }
    actual_statuses = {status.name for status in OperationStatus}
    assert actual_statuses == expected_statuses
