"""Tests for PackageInfo domain model."""

from dataclasses import FrozenInstanceError

import pytest

from a11yadbui.core.models.package_info import PackageInfo


def test_package_info_properties() -> None:
    """Verify PackageInfo properties and computed labels."""
    pkg = PackageInfo(
        package_name="com.example.app",
        label="Example App",
        version_name="1.0.0",
        version_code=100,
        is_system_app=False,
        is_enabled=True,
        installer="com.android.vending",
        code_path="/data/app/com.example.app/base.apk",
    )

    assert pkg.package_name == "com.example.app"
    assert pkg.label == "Example App"
    assert pkg.display_name == "Example App"
    assert pkg.app_type_label == "User"
    assert pkg.state_label == "Enabled"
    assert pkg.version_name == "1.0.0"
    assert pkg.version_code == 100


def test_package_info_defaults_and_fallback_label() -> None:
    """Verify display_name falls back to package_name when label is missing."""
    pkg = PackageInfo(
        package_name="com.android.settings",
        is_system_app=True,
        is_enabled=False,
    )

    assert pkg.display_name == "com.android.settings"
    assert pkg.app_type_label == "System"
    assert pkg.state_label == "Disabled"
    assert pkg.version_name is None
    assert pkg.version_code is None


def test_package_info_immutability() -> None:
    """Verify PackageInfo is frozen and attributes cannot be mutated."""
    pkg = PackageInfo(package_name="com.example.frozen")
    with pytest.raises(FrozenInstanceError):
        pkg.package_name = "com.example.mutated"  # type: ignore[misc]
