# A11yAdbUI

An accessible graphical user interface for Android Debug Bridge (ADB), designed with Windows desktop accessibility (NVDA, JAWS, Narrator) and keyboard navigation as first-class requirements.

---

## Development Setup

### Automated Setup (Windows)

Run the setup batch script from the repository root:

```cmd
scripts\setup_env.bat
```

This script:
1. Detects Python 3.11+.
2. Creates the `.venv` virtual environment if it does not already exist.
3. Upgrades pip and installs `a11yadbui` in editable mode with development and build dependencies (`cx_Freeze`, `pytest`, `ruff`, `mypy`).

### Manual Setup

```cmd
python -m venv .venv
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -e .[dev]
```

---

## Running the Application

### Via Batch Script

```cmd
scripts\run.bat
```

### Via Python Module

```cmd
.venv\Scripts\python.exe -m a11yadbui
```

---

## Testing & Quality Assurance

Run the test suite:
```cmd
scripts\test.bat
```

Run code formatting and lint checks:
```cmd
scripts\lint.bat
```

Run static type analysis:
```cmd
scripts\typecheck.bat
```

---

## Standalone cx-Freeze Packaging

### Building the Standalone Application

To package A11yAdbUI into a standalone Windows distribution:

```cmd
scripts\build.bat
```

The resulting distribution is built into:
```
dist\A11yAdbUI\
    A11yAdbUI.exe
    lib\
    ...
```

To clean previous build and distribution artifacts:
```cmd
scripts\clean_build.bat
```

### Running the Packaged Executable

Launch directly without activating the virtual environment:
```cmd
dist\A11yAdbUI\A11yAdbUI.exe
```

---

## ADB Provider Modes

A11yAdbUI supports three ADB provider strategies:

1. **Bundled ADB**:
   - The application automatically checks for `adb.exe` or `platform-tools\adb.exe` in the application root directory (alongside `A11yAdbUI.exe` in the frozen package, or in the repository root during development).
   - To ship a fully standalone bundle with ADB included, copy the Android SDK `platform-tools` folder into `dist\A11yAdbUI\`.
2. **System PATH ADB**:
   - If no bundled ADB binary is found in the application directory, the application falls back automatically to the system `adb` executable available in the `PATH` environment variable.
3. **Custom ADB**:
   - Users can specify any custom path to an `adb.exe` binary via the **Settings** tab. The custom path is validated asynchronously via the "Test ADB" button.

---

## Configuration & User Data

User preferences (theme, language, save directory, ADB provider selection, and Logcat buffer capacity) are stored outside the installation folder in the standard user application data directory:

- **Windows**: `%APPDATA%\tecwindow\a11yAdbUI\config\settings.json`
- **Linux / macOS**: `~/.config/a11yadbui/settings.json`

This ensures that preferences persist across application upgrades and that administrator privileges are never required to run or configure the application.
