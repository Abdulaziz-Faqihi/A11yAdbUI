# Contributing to A11yAdbUI

Thank you for contributing to A11yAdbUI.

A11yAdbUI is an open-source project licensed under the GNU General Public License v3.0.

---

## 1. Before You Start

Read:

```text
README.md
AGENTS.md
ARCHITECTURE.md
```

Before implementing a feature, understand which architectural layer owns the behavior.

---

## 2. Development Principles

A11yAdbUI follows these principles:

* Keep the UI separate from backend logic.
* Keep Core independent of Qt.
* Keep external processes behind abstractions.
* Keep long-running work outside the UI thread.
* Prefer simple designs over unnecessary abstraction.
* Write tests for new behavior.
* Consider accessibility during UI development.
* Keep user-facing strings translatable.
* Avoid unrelated changes.

---

## 3. Repository Structure

```text
src/
    a11yadbui/
        core/
        application/
        infrastructure/
        presentation/
        localization/

tests/
    unit/
    integration/
    mocks/
    fixtures/

docs/
resources/
packaging/
```

---

## 4. Adding a Feature

Follow:

```text
Requirement
    ↓
Architecture review
    ↓
Core contract if needed
    ↓
Application use case
    ↓
Infrastructure implementation
    ↓
Presentation
    ↓
Tests
    ↓
Accessibility verification
```

Not every feature requires every layer.

Do not create a layer merely to follow a diagram.

---

## 5. UI Development

When modifying PySide6 UI:

* Ensure keyboard navigation works.
* Ensure focus behavior is logical.
* Use native Qt controls where possible.
* Do not rely solely on visual indicators.
* Provide meaningful accessible names when native semantics are insufficient.
* Ensure errors and important state changes are communicated.
* Avoid unnecessary custom widgets when a standard accessible widget works.

Test with a screen reader when possible.

---

## 6. ADB Development

Never execute ADB directly from a widget.

Use:

```text
Use Case
    ↓
AdbClient
    ↓
AdbTransport
    ↓
ProcessRunner
```

Do not introduce:

```python
subprocess.run("adb ...", shell=True)
```

for ordinary operations.

Use structured argument lists.

---

## 7. Tests

Before submitting changes:

```text
pytest
```

must pass.

Add unit tests for:

* new models
* state transitions
* command construction
* error handling
* use cases
* cancellation behavior

Integration tests should be used where interactions between components need verification.

Hardware-dependent Android tests should be clearly separated.

---

## 8. Fake Implementations

Use fake implementations instead of requiring physical hardware for ordinary tests.

Examples:

```text
FakeProcessRunner
FakeAdbTransport
FakeAdbClient
FakeDevice
```

Fakes should reproduce the behavior required by the test, not become a second implementation of the entire application.

---

## 9. Code Style

Use:

* type hints
* clear names
* small functions
* small focused classes
* pathlib
* dataclasses where appropriate

Avoid:

* global mutable state
* hidden dependencies
* circular imports
* giant functions
* giant classes
* unnecessary inheritance
* unnecessary abstractions

---

## 10. Dependencies

Before adding a dependency:

1. Check whether the standard library is sufficient.
2. Check existing project dependencies.
3. Check Python compatibility.
4. Check Windows compatibility.
5. Check license compatibility.
6. Consider maintenance cost.

Document meaningful new dependencies.

---

## 11. Localization

All user-facing text should be prepared for gettext translation.

Do not use translated strings as internal identifiers.

When adding UI text, update the translation workflow as appropriate.

---

## 12. Logging

Use the application's logging infrastructure.

Do not add random `print()` statements for permanent diagnostics.

Temporary debugging output should not remain in production code.

Do not log sensitive information unnecessarily.

---

## 13. Error Handling

GUI errors should be understandable.

Where possible provide:

```text
What happened?
Why did it happen?
What can the user do?
```

Do not hide useful technical information.

Do not replace raw shell output when the user is explicitly using the shell.

---

## 14. Commit Messages

Use focused commits.

Examples:

```text
feat: add device discovery
feat: add APK installation
fix: handle unauthorized ADB devices
test: add device state tests
docs: document ADB transport
refactor: isolate process execution
```

Do not combine unrelated changes.

---

## 15. Pull Requests

A pull request should explain:

### What changed?

Describe the implementation.

### Why?

Describe the problem being solved.

### Testing

List the tests executed.

### Accessibility

For UI changes, explain what was checked.

Example:

```text
Accessibility:
- Keyboard navigation tested.
- NVDA tested.
- Focus order verified.
- Error dialog announced correctly.
```

---

## 16. Pull Request Checklist

Before submitting:

```text
[ ] Architecture rules followed
[ ] No direct ADB execution from Presentation
[ ] No unnecessary Qt dependency in Core
[ ] UI remains responsive
[ ] Tests added/updated
[ ] Existing tests pass
[ ] Accessibility checked for UI changes
[ ] Localization considered
[ ] Error handling implemented
[ ] Documentation updated where needed
[ ] No debug code remains
[ ] Git diff reviewed
```

---

## 17. Working With AI Coding Agents

A11yAdbUI may be developed with AI coding agents such as Antigravity.

AI-generated changes are subject to exactly the same standards as manually written code.

The agent must:

1. Read `AGENTS.md`.
2. Read `ARCHITECTURE.md`.
3. Inspect existing code before creating new abstractions.
4. Make focused changes.
5. Add tests.
6. Run the relevant checks.
7. Review its own diff.
8. Clearly report assumptions and verification results.

Never accept generated code merely because it compiles.

---

## 18. Architectural Changes

Large architectural changes should be discussed before implementation.

Examples:

* Changing the concurrency model.
* Introducing a new architectural layer.
* Replacing PySide6.
* Introducing a plugin system.
* Changing the ADB abstraction.
* Changing persistence architecture.
* Adding a major external framework.

Small implementation details do not require architectural discussion.

---

## 19. Licensing

Contributions to A11yAdbUI are distributed under the project's GNU GPLv3 licensing terms.

Contributors must ensure that submitted code can legally be distributed under the project's license.

Do not copy code from projects with incompatible licenses.

When incorporating third-party components, document their licenses and obligations.

---

## 20. Final Principle

The project should become easier to maintain as it grows.

When choosing between:

```text
clever
```

and:

```text
clear
```

prefer:

```text
clear
```

When choosing between:

```text
more abstraction
```

and:

```text
the smallest abstraction that solves the problem
```

prefer the latter.
