"""Tests for package parsing logic and error explanation mappings."""

from a11yadbui.core.errors.adb_error import explain_adb_install_error


def test_explain_adb_install_error_known_codes() -> None:
    """Verify specific ADB failure codes are mapped to clear beginner explanations."""
    assert "already installed" in explain_adb_install_error(
        "Failure [INSTALL_FAILED_ALREADY_EXISTS]"
    )
    assert "storage space" in explain_adb_install_error(
        "Failure [INSTALL_FAILED_INSUFFICIENT_STORAGE]"
    )
    assert "corrupt, incomplete" in explain_adb_install_error(
        "Failure [INSTALL_FAILED_INVALID_APK]"
    )
    assert "newer version of Android" in explain_adb_install_error(
        "Failure [INSTALL_FAILED_OLDER_SDK]"
    )
    assert "newer version of this application is already installed" in explain_adb_install_error(
        "Failure [INSTALL_FAILED_VERSION_DOWNGRADE]"
    )
    assert "signature" in explain_adb_install_error("Failure [INSTALL_FAILED_UPDATE_INCOMPATIBLE]")
    assert "processor architecture" in explain_adb_install_error(
        "Failure [INSTALL_FAILED_CPU_ABI_INCOMPATIBLE]"
    )
    assert "test-only" in explain_adb_install_error("Failure [INSTALL_FAILED_TEST_ONLY]")
    assert "user restrictions" in explain_adb_install_error(
        "Failure [INSTALL_FAILED_USER_RESTRICTED]"
    )


def test_explain_adb_install_error_fallbacks() -> None:
    """Verify generic failures and unknown outputs receive safe informative messages."""
    assert "rejected the package" in explain_adb_install_error("Failure [SOME_UNKNOWN_CODE]")
    assert "review the technical error" in explain_adb_install_error("Unexpected output format")
