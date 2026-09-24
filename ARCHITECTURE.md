# A11yAdbUI Architecture

## 1. Overview

A11yAdbUI is an accessible graphical user interface for Android Debug Bridge (ADB).

The project is a:

> Modular Monolith

It is one desktop application with clearly separated internal modules.

It is not a plugin-based architecture.

---

## 2. Technology

| Area         | Choice              |
| ------------ | ------------------- |
| Language     | Python              |
| GUI          | PySide6             |
| Initial OS   | Windows             |
| Future OS    | Linux, macOS        |
| License      | GNU GPLv3           |
| Localization | GNU gettext / `.po` |
| Architecture | Modular Monolith    |

---

## 3. Initial Features

The first releases focus on:

* Device detection
* Device information
* APK installation
* Application uninstall
* APK extraction
* Application management
* ADB Shell
* ADB command console
* Device reboot
* Logcat
* Screenshot
* Screen recording

Additional features will be added incrementally.

---

## 4. Architectural Goals

The architecture must:

1. Keep UI independent from ADB implementation.
2. Keep Core independent from Qt.
3. Keep external process execution isolated.
4. Make long-running operations asynchronous.
5. Centralize application state.
6. Provide an event-driven communication mechanism.
7. Make ADB replaceable and testable.
8. Support fake implementations for tests.
9. Prepare the project for additional Android tools.
10. Support future Linux/macOS implementations.
11. Make accessibility a first-class consideration.
12. Avoid unnecessary complexity.

---

# 5. Layered Architecture

```text
┌─────────────────────────────────────────┐
│              Presentation               │
│               PySide6                   │
├─────────────────────────────────────────┤
│              Application                │
│          Use Cases / Services           │
├─────────────────────────────────────────┤
│                 Core                    │
│ Models / Events / Operations / Ports    │
├─────────────────────────────────────────┤
│             Infrastructure              │
│ ADB / Processes / Storage / Platform    │
└─────────────────────────────────────────┘
```

Dependency direction:

```text
Presentation
      ↓
Application
      ↓
Core

Infrastructure
      ↓
Core
```

Core must not depend on Infrastructure or Presentation.

---

# 6. Project Structure

```text
a11yAdbUI/
│
├── src/
│   └── a11yadbui/
│       │
│       ├── core/
│       │   ├── models/
│       │   ├── enums/
│       │   ├── errors/
│       │   ├── events/
│       │   ├── operations/
│       │   ├── state/
│       │   ├── commands/
│       │   └── interfaces/
│       │
│       ├── application/
│       │   ├── services/
│       │   ├── use_cases/
│       │   └── managers/
│       │
│       ├── infrastructure/
│       │   ├── adb/
│       │   ├── android_tools/
│       │   ├── processes/
│       │   ├── devices/
│       │   ├── logging/
│       │   ├── settings/
│       │   ├── updates/
│       │   ├── filesystem/
│       │   └── platform/
│       │
│       ├── presentation/
│       │   ├── app/
│       │   ├── windows/
│       │   ├── widgets/
│       │   ├── dialogs/
│       │   ├── tabs/
│       │   ├── models/
│       │   └── accessibility/
│       │
│       ├── localization/
│       │
│       ├── bootstrap.py
│       └── __main__.py
│
├── resources/
├── tests/
├── docs/
├── packaging/
│
├── AGENTS.md
├── ARCHITECTURE.md
├── CONTRIBUTING.md
├── SECURITY.md
├── CHANGELOG.md
├── LICENSE
└── pyproject.toml
```

---

# 7. Core

Core defines stable concepts and contracts.

Examples:

```text
Device
Operation
AdbResult
AdbVersion
ApplicationState
Events
Enums
Protocols
```

Core must not import:

```python
PySide6
subprocess
win32 APIs
requests
GitHub clients
```

unless a future architectural decision explicitly changes this rule.

---

# 8. Application Layer

Application coordinates user actions.

Examples:

```text
InstallApkUseCase
UninstallAppUseCase
ExtractApkUseCase
RebootDeviceUseCase
ListApplicationsUseCase
TakeScreenshotUseCase
StartLogcatUseCase
ExecuteAdbCommandUseCase
```

A use case should express:

> What the application wants to accomplish.

It should not contain GUI code.

---

# 9. Infrastructure

Infrastructure implements external concerns.

Examples:

```text
SubprocessProcessRunner
SubprocessAdbTransport
AdbClientImplementation
JsonSettingsRepository
GitHubUpdateService
WindowsPathProvider
FileLogger
```

Infrastructure may use:

* subprocess
* pathlib
* Windows APIs
* HTTP clients
* filesystem
* external executables

but those details must remain outside Core.

---

# 10. Presentation

Presentation implements the PySide6 application.

Main areas:

```text
Devices
Apps
Shell
Logcat
Screen
Settings
```

The main window also contains a status area that communicates important current activity.

The UI receives application state and events.

It does not directly manage ADB processes.

---

# 11. ADB Architecture

ADB access follows:

```text
Presentation
      ↓
Use Case
      ↓
AdbClient
      ↓
AdbTransport
      ↓
ProcessRunner
      ↓
adb.exe
```

The transport is responsible for converting structured arguments into an external process invocation.

---

# 12. Process Architecture

External processes are isolated behind:

```text
ProcessRunner
```

A process invocation uses:

```text
executable
arguments
environment
working directory
timeout
```

where applicable.

Normal ADB execution must use argument arrays.

Do not depend on shell command parsing.

---

# 13. ADB Command Model

Commands should be represented structurally.

Conceptually:

```text
AdbCommand
├── command
├── arguments
└── target device
```

Example:

```text
command = install
arguments = [apk_path]
```

The transport converts this representation into:

```text
adb.exe install <apk_path>
```

without unnecessary shell interpretation.

---

# 14. Device Architecture

The application maintains a device registry.

```text
DeviceManager
      │
      ├── discover
      ├── refresh
      ├── monitor
      ├── current device
      └── device state
```

The first release supports one active device.

The architecture must not make future multi-device support impossible.

---

# 15. Device States

```text
UNKNOWN
CONNECTING
CONNECTED
UNAUTHORIZED
OFFLINE
DISCONNECTED
```

A device object may contain:

```text
serial
state
model
manufacturer
android_version
sdk_version
connection_type
```

Additional information should be fetched only when needed.

---

# 16. Current Device

The application exposes one:

```text
Current Device
```

All relevant tabs use this device.

Changing the current device publishes:

```text
CurrentDeviceChangedEvent
```

and dependent views update accordingly.

---

# 17. Application State

Central state includes:

```text
devices
current_device
adb_status
active_operations
settings
application_status
```

Components should not create competing global state.

---

# 18. Event Bus

The application uses a framework-independent Event Bus.

Important events include:

```text
DeviceConnectedEvent
DeviceDisconnectedEvent
DeviceChangedEvent

OperationStartedEvent
OperationProgressEvent
OperationCompletedEvent
OperationFailedEvent
OperationCancelledEvent

SettingsChangedEvent
AdbErrorEvent
```

Qt Signals may be used by Presentation, but Core events must not depend on Qt.

---

# 19. Operations

Long-running work is represented by Operations.

Conceptual model:

```text
Operation
├── id
├── type
├── status
├── progress
├── message
├── cancellable
├── cancellation_requested
├── result
└── error
```

States:

```text
PENDING
RUNNING
CANCELLING
COMPLETED
FAILED
CANCELLED
```

---

# 20. Concurrency

The UI thread must remain responsive.

Long-running operations execute through the project's worker system.

Conceptually:

```text
UI Thread
    │
    ├── Worker
    │     └── ADB command
    │
    ├── Worker
    │     └── Device monitoring
    │
    └── Worker
          └── Logcat
```

Core remains Qt-independent.

The worker implementation belongs to Infrastructure/Application integration, not Core.

---

# 21. Cancellation

Operations can expose cancellation capability.

Cancellation may result in:

```text
Cancellation requested
        ↓
Worker stops when safe
        ↓
External process terminated where possible
        ↓
Operation becomes CANCELLED
```

Some ADB operations may only support best-effort cancellation.

---

# 22. Logcat

Logcat will eventually be implemented as a dedicated tab.

Architecture:

```text
Logcat Tab
    ↓
Logcat Use Case
    ↓
ADB Client
    ↓
Streaming Process
    ↓
adb logcat
```

It should support, as applicable:

* live output
* filtering
* search
* clearing
* saving
* package filtering
* log level filtering

Logcat streaming must not block the UI.

---

# 23. Shell

Two modes exist.

### ADB Command Console

For commands such as:

```text
adb devices
adb reboot
adb install ...
adb shell pm list packages
```

### Android Shell

For:

```text
adb shell
```

The UI must clearly distinguish these modes.

---

# 24. Application Management

The Apps tab will use dedicated application services.

Conceptually:

```text
Apps Tab
    ↓
Package/Application Use Cases
    ↓
ADB Client
```

Application data should be represented by domain models rather than raw command output.

Basic information may include:

```text
application name
package name
version
version code
system/user
enabled state
```

Detailed information can be requested separately.

---

# 25. Screen Tools

Screen functionality is a dedicated area.

Initial capabilities:

```text
Screenshot
Screen Recording
```

Future capabilities may include:

```text
Live Screen
Scrcpy integration
```

These should not be coupled directly to the existing Screenshot implementation.

---

# 26. Settings

User settings include:

```text
Language
Theme
Default save location
ADB path
Logcat settings
Dangerous operation confirmation
```

Application data should be stored under:

```text
%APPDATA%\tecwindow\a11yAdbUI\
```

Possible directories:

```text
config/
logs/
cache/
```

The exact storage format is an implementation detail.

---

# 27. ADB Provider

The application supports:

1. Bundled ADB.
2. External ADB.

The user can configure the ADB location.

Conceptually:

```text
ADB Provider
├── Bundled ADB
└── External ADB
```

The selected provider should be resolved centrally.

---

# 28. Future Platforms

Windows is the first platform.

The architecture should allow:

```text
infrastructure/platform/
├── windows/
├── linux/
└── macos/
```

Do not implement unused platform code prematurely.

---

# 29. Future Android Tools

Future tools may include:

```text
ADB
Fastboot
Scrcpy
Other Android tooling
```

They should be integrated through appropriate infrastructure boundaries.

Do not turn the project into a plugin system.

---

# 30. Dependency Injection

Dependencies are assembled by the application's composition root.

Conceptually:

```text
bootstrap
    ↓
ProcessRunner
    ↓
AdbTransport
    ↓
AdbClient
    ↓
Managers / Services
    ↓
Use Cases
    ↓
Presentation
```

Widgets must not construct infrastructure implementations directly.

---

# 31. Testing Architecture

Production:

```text
Use Case
    ↓
Real AdbClient
    ↓
Real Transport
    ↓
Real ProcessRunner
```

Testing:

```text
Use Case
    ↓
Fake AdbClient
    ↓
Fake Transport
```

This allows tests without an Android device.

---

# 32. Accessibility Architecture

Accessibility is primarily handled by Presentation.

Areas include:

```text
Keyboard navigation
Focus management
Accessible names
Accessible descriptions where needed
Status feedback
Dialogs
Tables/lists
Progress reporting
Error reporting
```

Native Qt accessibility should be preferred before custom accessibility logic.

---

# 33. Localization Architecture

Translations use gettext.

Conceptually:

```text
localization/
├── en/
│   └── LC_MESSAGES/
│       └── a11yadbui.po
└── ar/
    └── LC_MESSAGES/
        └── a11yadbui.po
```

Internal identifiers must not depend on translated text.

---

# 34. Logging Architecture

Two logical systems:

```text
Application Logger
        ↓
Technical diagnostics

Operation Logger
        ↓
User operation history
```

Both may ultimately be persisted under the application data directory.

---

# 35. Updates

The application supports update checking from the beginning.

Update logic belongs behind:

```text
UpdateService
```

The first implementation may use GitHub Releases.

Presentation should only consume an update result.

It should not call GitHub directly.

---

# 36. Packaging

Initial distribution targets:

```text
Windows Installer
GitHub Releases
WinGet
```

Packaging must keep application code separate from external Android tooling.

Licensing of redistributed third-party components must be reviewed before release.

---

# 37. Architectural Principle

The most important rule is:

> Features depend on abstractions, not implementations.

For example:

```text
Install APK
    ↓
InstallApkUseCase
    ↓
AdbClient
```

not:

```text
Install APK
    ↓
subprocess.Popen(...)
```

This principle should guide future development.
