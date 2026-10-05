# A11yAdbUI

An accessible graphical user interface for Android Debug Bridge (ADB), designed with Windows desktop accessibility (NVDA, JAWS, Narrator) and keyboard navigation as first-class requirements.

---

## Development Setup

### Automated Setup

**Windows:**
```cmd
scripts\setup_env.bat
```

**macOS / Linux:**
```bash
chmod +x scripts/*.sh
./scripts/setup_env.sh
```

This script:
1. Detects Python 3.11+.
2. Creates the `.venv` virtual environment if it does not already exist.
3. Upgrades pip and installs `a11yadbui` in editable mode with development and build dependencies (`cx_Freeze`, `pytest`, `ruff`, `mypy`).

### Manual Setup

**Windows:**
```cmd
python -m venv .venv
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -e .[dev]
```

**macOS / Linux:**
```bash
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -e .[dev]
```

---

## Running the Application

### Via Script

**Windows:**
```cmd
scripts\run.bat
```

**macOS / Linux:**
```bash
./scripts/run.sh
```

### Via Python Module

**Windows:**
```cmd
.venv\Scripts\python.exe -m a11yadbui
```

**macOS / Linux:**
```bash
.venv/bin/python -m a11yadbui
```

---

## Testing & Quality Assurance

Run the test suite:
- Windows: `scripts\test.bat`
- macOS / Linux: `./scripts/test.sh`

Run code formatting and lint checks:
- Windows: `scripts\lint.bat`
- macOS / Linux: `./scripts/lint.sh`

Run static type analysis:
- Windows: `scripts\typecheck.bat`
- macOS / Linux: `./scripts/typecheck.sh`

---

## Standalone cx-Freeze Packaging

### Building the Standalone Application

To package A11yAdbUI into a standalone distribution:

**Windows:**
```cmd
scripts\build.bat
```

**macOS / Linux:**
```bash
./scripts/build.sh
```

The resulting distribution is built into:
```
dist/A11yAdbUI/
    A11yAdbUI (or A11yAdbUI.exe on Windows)
    lib/
    ...
```

To clean previous build and distribution artifacts:
- Windows: `scripts\clean_build.bat`
- macOS / Linux: `./scripts/clean_build.sh`

### Running the Packaged Executable

Launch directly without activating the virtual environment:
- Windows: `dist\A11yAdbUI\A11yAdbUI.exe`
- macOS / Linux: `dist/A11yAdbUI/A11yAdbUI`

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
