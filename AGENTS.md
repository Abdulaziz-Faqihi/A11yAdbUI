# A11yAdbUI — Agent Instructions

## 1. Project Identity

A11yAdbUI is an open-source, accessible graphical user interface for Android Debug Bridge (ADB).

Project goals:

* Provide a simple GUI for ADB.
* Target beginners first.
* Remain useful for advanced users.
* Provide an accessible desktop experience.
* Support Windows first.
* Keep the architecture ready for Linux and macOS.
* Expand later to additional Android tools such as Fastboot and Scrcpy.

Technology:

* Python
* PySide6
* GNU GPLv3
* Modular Monolith architecture

---

## 2. Mandatory Rules

Before modifying the project:

1. Read `ARCHITECTURE.md`.
2. Read the relevant documentation under `docs/`.
3. Identify which architectural layer is affected.
4. Keep changes within the appropriate layer.
5. Add or update tests for behavioral changes.
6. Check accessibility implications for UI changes.
7. Do not introduce unnecessary abstractions.
8. Do not bypass existing interfaces merely to make an implementation easier.

Do not rewrite unrelated code.

Do not perform large refactors unless explicitly requested.

---

## 3. Architecture Rules

The project uses a Modular Monolith.

Main layers:

```text
Presentation
    ↓
Application
    ↓
Core
    ↑
Infrastructure
```

More precisely:

```text
Presentation → Application → Core
Infrastructure → Core
```

Infrastructure implementations are injected into the application.

### Core

Core contains:

* Domain models
* Enums
* Events
* Operations
* Interfaces
* Domain-level errors
* Application state models

Core MUST NOT depend on:

* PySide6
* Qt
* subprocess
* Windows APIs
* ADB executable
* GitHub APIs
* concrete filesystem implementations

### Application

Application contains:

* Use cases
* Application services
* Coordinating logic
* Device/application workflows

Application MUST NOT directly manipulate Qt widgets.

### Infrastructure

Infrastructure contains implementations for:

* ADB
* External processes
* Filesystem
* Settings persistence
* Logging
* Updates
* Platform-specific functionality
* Future Android tools

### Presentation

Presentation contains:

* PySide6 windows
* Tabs
* Dialogs
* Widgets
* View models/controllers where appropriate
* Accessibility helpers
* Keyboard interaction

Presentation MUST NOT execute ADB directly.

Never create an ADB subprocess from a widget.

---

## 4. ADB Rules

ADB access must follow this architecture:

```text
Use Case
    ↓
ADB Client
    ↓
ADB Transport
    ↓
Process Runner
    ↓
adb.exe
```

Do not bypass this chain.

Do not use:

```python
subprocess.run("adb ...", shell=True)
```

for normal ADB operations.

Prefer argument lists:

```python
[
    "adb.exe",
    "install",
    apk_path,
]
```

Paths and arguments must be handled safely and correctly on Windows.

---

## 5. Shell / Terminal

The application supports two concepts:

### Normal command mode

Commands are parsed into arguments whenever possible.

### Advanced terminal mode

The user may explicitly request terminal-like behavior.

Advanced mode must be clearly identified in the UI.

Do not silently enable unsafe shell execution.

Never use `shell=True` merely for convenience.

---

## 6. UI Thread

The UI must never block because of:

* ADB commands
* Device discovery
* APK installation
* APK extraction
* Logcat
* Screenshot operations
* Shell processes
* External tools
* File operations that may take significant time

Long-running work must run outside the UI thread.

Use the project's worker/concurrency architecture.

Do not introduce random mixtures of:

* QThread
* QThreadPool
* Python ThreadPoolExecutor
* asyncio

without first checking the established concurrency design.

---

## 7. Operations

Long-running operations use the common Operation system.

An operation should expose concepts such as:

```text
id
type
status
progress
message
cancellable
cancellation_requested
result
error
```

Typical states:

```text
PENDING
RUNNING
CANCELLING
COMPLETED
FAILED
CANCELLED
```

If an operation cannot provide real progress, do not invent a percentage.

Use an indeterminate progress state where appropriate.

---

## 8. Cancellation

Cancellation must be designed into operations where practical.

Cancellation may be:

* fully supported
* best effort
* unsupported

The UI must not claim that an operation is cancellable if it cannot actually be cancelled.

When cancellation is best effort, communicate that appropriately.

---

## 9. Application State

The application has centralized state.

Important state includes:

```text
devices
current_device
adb_status
active_operations
settings
application_status
```

Tabs should not independently maintain conflicting versions of global device state.

The currently selected device is shared across relevant tabs.

---

## 10. Device Management

The application continuously tracks device state.

Possible states include:

```text
UNKNOWN
CONNECTING
CONNECTED
UNAUTHORIZED
OFFLINE
DISCONNECTED
```

Device changes should propagate through the Event Bus.

Examples:

```text
DeviceConnectedEvent
DeviceDisconnectedEvent
CurrentDeviceChangedEvent
```

When a device is disconnected:

* preserve the current UI where practical
* inform the user
* disable operations requiring a device
* offer reconnection
* do not crash or close the application

---

## 11. Event Bus

Use the application Event Bus for cross-component events.

Examples:

```text
DeviceConnected
DeviceDisconnected
DeviceChanged

OperationStarted
OperationProgress
OperationCompleted
OperationFailed
OperationCancelled

SettingsChanged
AdbError
```

Do not make Core dependent on Qt Signals.

Qt-specific signal handling belongs in Presentation.

---

## 12. Accessibility

Accessibility is a project requirement.

The primary accessibility target is Windows desktop accessibility, especially:

* NVDA
* JAWS
* Narrator

The UI should also avoid unnecessarily blocking compatibility with other assistive technologies.

Accessibility must be considered during implementation, not added at the end.

For meaningful interactive controls, consider:

* accessible name
* useful accessible description when needed
* appropriate role
* keyboard access
* logical focus order
* visible focus
* meaningful status information

Do not add accessibility metadata mechanically to every widget.

Only add it when the native Qt semantics are insufficient or clarification is useful.

---

## 13. Keyboard First

Important functionality must be usable without a mouse.

Keyboard navigation should be logical.

Global shortcuts may be introduced for common actions, but avoid shortcut conflicts.

Examples may include:

```text
Refresh
Install APK
Open Shell
Screenshot
Logcat
```

Do not hard-code shortcuts when the architecture supports configurable shortcuts.

---

## 14. Localization

The initial languages are:

* English
* Arabic

Use GNU gettext-compatible `.po` files.

Do not hard-code user-facing text in a way that prevents extraction or translation.

Avoid using translated strings as internal identifiers.

Internal identifiers must remain language-independent.

---

## 15. RTL

Arabic support should work correctly, but do not introduce unnecessary RTL complexity unless required by the actual UI.

Do not allow localization work to compromise the application's accessibility or keyboard behavior.

---

## 16. Logging

The application has two distinct logging concepts:

### Application logs

Technical logs:

```text
DEBUG
INFO
WARNING
ERROR
CRITICAL
```

### Operation history

User-facing actions such as:

```text
Installed application
Uninstalled application
Rebooted device
Captured screenshot
```

Keep these concepts logically separate.

Do not expose sensitive command data unnecessarily.

---

## 17. Error Handling

For GUI operations, errors should provide:

1. The original technical error when useful.
2. A clear explanation for the user.
3. A possible next action when one is reasonably known.

Example:

```text
ADB error:
device unauthorized

Explanation:
The Android device has not authorized this computer for USB debugging.

Suggested action:
Check the device screen and accept the USB debugging authorization dialog.
```

For the terminal/shell itself, preserve the original ADB output.

Do not rewrite shell output into artificial messages.

---

## 18. Security

Never weaken security simply to make an implementation easier.

Avoid:

* unnecessary `shell=True`
* unsafe temporary files
* uncontrolled command construction
* unsafe path handling
* leaking credentials or sensitive logs
* executing user-provided data as commands

ADB shell commands are inherently powerful.

The application should not pretend otherwise.

Dangerous GUI actions should request confirmation.

---

## 19. Testing

New behavior should normally include tests.

Test layers separately:

```text
tests/
├── unit/
├── integration/
├── mocks/
└── fixtures/
```

The project must support fake implementations such as:

```text
FakeProcessRunner
FakeADBTransport
FakeADBClient
FakeDevice
```

Tests must not require a physical Android device unless explicitly marked as hardware/integration tests.

---

## 20. Testability

Do not make code difficult to test by hiding dependencies inside constructors.

Prefer dependency injection.

Avoid:

```python
class AppsService:
    def __init__(self):
        self.adb = RealAdbClient()
```

Prefer dependencies supplied from outside.

---

## 21. Future Android Tools

The architecture must remain capable of supporting:

```text
ADB
Fastboot
Scrcpy
Other Android tools
```

Do not implement Fastboot now unless requested.

Do not create speculative abstractions merely because a future feature might exist.

Create stable abstractions where the current requirements already justify them.

---

## 22. Plugins

A plugin system is NOT part of the current architecture.

Do not add:

* plugin discovery
* plugin registries
* plugin APIs
* dynamic plugin loading

unless explicitly requested later.

The project is a Modular Monolith.

---

## 23. Dependencies

Before adding a dependency:

1. Verify that the standard library or existing project code cannot reasonably solve the problem.
2. Check whether the dependency supports the required Python versions.
3. Consider Windows compatibility.
4. Consider accessibility implications.
5. Consider license compatibility with GPLv3.
6. Keep dependency count reasonable.

Do not add dependencies simply for convenience.

---

## 24. Code Quality

Prefer:

* clear names
* small focused classes
* explicit types
* type hints
* dataclasses where appropriate
* pathlib
* immutable data where appropriate
* clear error types
* dependency injection

Avoid:

* giant classes
* giant functions
* global mutable state
* circular imports
* magic strings
* unnecessary abstractions
* premature optimization

---

## 25. Git

Make focused commits.

Preferred style:

```text
feat: add ADB process transport
feat: add device discovery
test: add device state tests
fix: handle unauthorized devices
docs: document ADB architecture
```

Do not mix unrelated changes in one commit.

---

## 26. Agent Workflow

For each requested feature:

```text
1. Understand the requirement.
2. Read relevant architecture documentation.
3. Identify affected layers.
4. Check existing interfaces.
5. Design the smallest appropriate change.
6. Implement.
7. Add/update tests.
8. Check accessibility if UI is affected.
9. Run formatting/linting/tests.
10. Review the diff.
11. Report what changed and what was verified.
```

Do not begin by generating large amounts of code.

---

## 27. Before Adding an Abstraction

Ask:

```text
Does this abstraction solve a current problem?
Does it isolate an external dependency?
Does it improve testing?
Does it protect an architectural boundary?
Will it make the code clearer?
```

If the answer is no, prefer simpler code.

---

## 28. Definition of Done

A feature is not complete merely because the code runs.

For applicable changes:

```text
[ ] Architecture respected
[ ] Tests added/updated
[ ] Type checking considered
[ ] Linting/formatting passes
[ ] UI does not block
[ ] Accessibility checked
[ ] Localization considered
[ ] Errors handled
[ ] Documentation updated if needed
[ ] Git diff reviewed
```

---

## 29. Final Rule

When uncertain, do not invent a new architecture.

Read:

```text
ARCHITECTURE.md
```

and preserve the existing design.

If the current architecture genuinely cannot support the requested feature, explain the conflict before performing a large architectural change.
