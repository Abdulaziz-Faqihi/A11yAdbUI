"""cx_Freeze build configuration for A11yAdbUI."""

import sys

try:
    from cx_Freeze import Executable, setup

    # "gui" on Windows suppresses the console window for a clean desktop GUI experience.
    base = "gui" if sys.platform == "win32" else None

    build_exe_options = {
        "build_exe": "dist/A11yAdbUI",
        "packages": [
            "a11yadbui",
        ],
        "includes": [
            "PySide6.QtCore",
            "PySide6.QtGui",
            "PySide6.QtWidgets",
        ],
        "excludes": [
            "tkinter",
            "unittest",
            "pytest",
            "ruff",
            "mypy",
        ],
        "include_files": [
            ("languages", "languages"),
        ],
    }

    executables = [
        Executable(
            script="src/a11yadbui/__main__.py",
            base=base,
            target_name="A11yAdbUI.exe" if sys.platform == "win32" else "A11yAdbUI",
        ),
    ]

    setup(
        name="A11yAdbUI",
        version="0.1.0",
        description="An accessible graphical user interface for Android Debug Bridge (ADB)",
        options={"build_exe": build_exe_options},
        executables=executables,
    )
except ImportError:
    # Fallback when pip/setuptools invokes setup.py during environment setup
    # before development dependencies (like cx_Freeze) are installed in the build environment.
    from setuptools import setup

    setup()
