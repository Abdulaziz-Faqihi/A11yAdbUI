# Comprehensive User Guide — A11yAdbUI (Version 1.0.0)

Welcome to **A11yAdbUI**, an accessible, full-featured graphical user interface for Android Debug Bridge (ADB). Built for Windows, Linux, and macOS, A11yAdbUI is designed with desktop accessibility (NVDA, JAWS, Windows Narrator) and keyboard navigation as first-class citizens, providing an intuitive interface for beginners and powerful tools for advanced developers.

---

## Key Features

- **Accessibility-First Design:** Fully compatible with screen readers (NVDA, JAWS, Windows Narrator) and 100% keyboard navigable without mouse traps or inaccessible controls.
- **Device Management:** Auto-discovery of USB and emulator devices, wireless Wi-Fi pairing/connection, detailed specs, and fast device reboot modes (System, Recovery, Bootloader).
- **Application Management:** List and filter installed apps (User, System, All), install APKs with configurable flags, force stop, clear data, uninstall, and extract APKs to PC.
- **Command & Shell Console:** Safe ADB command execution with history memory, quick output copy, and interactive shell mode.
- **Real-Time Logcat Stream:** Live system logs with priority filtering (Verbose to Fatal), search, and text export.
- **Screen & Video Capture:** Take high-res device screenshots (PNG) with preview and clipboard copy, plus MP4 screen video recording.
- **In-App Updater:** Automated startup check or manual check (`F3`), accessible release notes dialog, SHA-256 integrity verification, and silent installer launch.
- **Languages & Themes:** Full Arabic and English support with native RTL layout; Dark, Light, and High Contrast themes.
- **Global Shortcuts:**
  - `F1`: Open User Guide in browser.
  - `F2`: Open What's New notes in browser.
  - `F3`: Check for updates.

---

## Table of Contents

1. [Requirements & Installation](#1-requirements--installation)
2. [Interface Overview & Keyboard Shortcuts](#2-interface-overview--keyboard-shortcuts)
3. [Devices Tab](#3-devices-tab)
4. [Apps Tab](#4-apps-tab)
5. [Shell & Terminal Tab](#5-shell--terminal-tab)
6. [Logcat Tab](#6-logcat-tab)
7. [Screen & Media Tab](#7-screen--media-tab)
8. [Settings Tab](#8-settings-tab)
9. [About Tab](#9-about-tab)
10. [Frequently Asked Questions & Troubleshooting](#10-frequently-asked-questions--troubleshooting)

---

## 1. Requirements & Installation

### System Requirements
- **Operating System**: Windows 10 or 11 (64-bit) [with support for Linux and macOS].
- **Android Device**: USB Debugging enabled under Developer Options.
- **ADB Executable**:
  - Automatically detected if installed in system `PATH`.
  - Or place the Android SDK `platform-tools` folder alongside the application executable.
  - Or configure a custom path in the Settings tab.

### Installation Options
1. **Windows Installer**:
   - Download and run `A11yAdbUI_Setup.exe`.
   - Follow the bilingual setup wizard to create desktop and Start Menu shortcuts.
2. **Portable Distribution**:
   - Extract `A11yAdbUI_Windows_Portable_v1.0.0.zip`.
   - Run `A11yAdbUI.exe` directly without installation or administrator privileges.

---

## 2. Interface Overview & Keyboard Shortcuts

A11yAdbUI prevents keyboard focus traps in tables and text areas, ensuring smooth navigation for keyboard and screen reader users.

| Shortcut | Description |
| :--- | :--- |
| `F1` | Open interactive User Guide in browser |
| `F2` | Open What's New changelog in browser |
| `F3` | Trigger manual check for updates |
| `Alt + D` | Switch directly to **Devices** tab |
| `Alt + A` | Switch directly to **Apps** tab |
| `Alt + S` | Switch directly to **Shell** tab |
| `Alt + L` | Switch directly to **Logcat** tab |
| `Alt + C` | Switch directly to **Screen** tab |
| `Alt + E` | Switch directly to **Settings** tab |
| `Alt + B` | Switch directly to **About** tab |
| `Ctrl + Tab` | Navigate to next tab |
| `Ctrl + Shift + Tab` | Navigate to previous tab |
| `Shift + F10` or `Apps Key` | Open context menu on selected item in tables |

---

## 3. Devices Tab

![Devices Tab](screenshots/01_devices_tab.png)

Manage connected Android devices and monitor connection status in real-time.

### Key Features:
1. **Device List Table**:
   - Displays USB, emulator, and network-connected devices.
   - Shows serial number, connection state (Connected, Unauthorized, Offline), device model, and manufacturer.
2. **Wireless Connection**:
   - Connect to devices over Wi-Fi using IP address and Port.
   - Full support for Android 11+ Wireless Pairing with 6-digit pairing code.
3. **Hardware Diagnostics**:
   - Real-time battery status and charge percentage.
   - Android release version and SDK API level.
4. **Device Reboot Modes**:
   - Safe reboot options: Normal Reboot, Recovery, Bootloader, and Fastboot.

---

## 4. Apps Tab

![Apps Tab](screenshots/02_apps_tab.png)

Complete package management without typing manual `adb shell pm` commands.

### Key Features:
1. **Install APK**:
   - Interactive file browser with support for drag-and-drop.
   - Advanced flags: Allow version downgrade, reinstall existing app, and grant all runtime permissions automatically.
2. **Search & Filter**:
   - Instant search bar filtering by package name or label.
   - Filter dropdown: All applications, User-installed applications, or System applications.
3. **Application Lifecycle Controls**:
   - **Launch**: Start the main activity.
   - **Force Stop**: Terminate running app processes.
   - **Clear Data & Cache**: Reset app storage.
   - **Extract APK**: Pull the `.apk` package file from device to local PC.
   - **Uninstall**: Clean removal with optional data retention.
   - **Details Dialog**: Inspect package version, permissions, install dates, and APK paths.

---

## 5. Shell & Terminal Tab

![Shell Tab](screenshots/03_shell_tab.png)

Execute ADB commands in a safe, accessible environment.

### Key Features:
1. **Standard Command Mode**:
   - Tokenizes and safely parses arguments to prevent accidental command errors.
   - Navigable command history (Up / Down arrows).
2. **Advanced Interactive Terminal**:
   - Provides unrestricted shell access for power users.
3. **Accessibility Utilities**:
   - Single-click output copying, clear console, and screen reader announcements for command outcomes.

---

## 6. Logcat Tab

![Logcat Tab](screenshots/04_logcat_tab.png)

Stream real-time Android system logs with high performance.

### Key Features:
1. **High-Performance Streaming**:
   - Uses a configurable circular buffer to prevent UI stutter even when thousands of log lines arrive per second.
2. **Filtering & Search**:
   - Filter by log level: Verbose, Debug, Info, Warn, Error, Fatal.
   - Instant search and tag filter bar.
3. **Stream Management**:
   - Pause and resume live stream.
   - Toggle auto-scroll.
   - Export and save logcat output to a text file.

---

## 7. Screen & Media Tab

![Screen Tab](screenshots/05_screen_tab.png)

High-resolution screen capture and video recording.

### Key Features:
1. **Screenshot Capture**:
   - Capture device screen instantly in full native resolution.
   - Built-in preview widget.
   - Automatic save to default directory with copy and save-as options.
2. **Screen Video Recording**:
   - Start and stop recording with elapsed time counter.
   - Automatically downloads the `.mp4` video file to local storage when stopped.

---

## 8. Settings Tab

![Settings Tab](screenshots/06_settings_tab.png)

Customize preferences and ADB resolution strategies.

### Key Features:
1. **ADB Provider Configuration**:
   - **Bundled / System PATH**: Automatically detects local or system ADB binary.
   - **Custom ADB Path**: Specify an explicit `adb.exe` path with a test connection validator.
2. **Language & Layout**:
   - Seamlessly switch between **English** and **Arabic** with instant RTL/LTR interface adaptation.
3. **Theming**:
   - High Contrast theme for low-vision users, Light mode, Dark mode, and System default.
4. **Safety & Accessibility**:
   - Confirmation prompts before destructive actions.
   - Detailed accessible description toggle.

---

## 9. About Tab

![About Tab](screenshots/07_about_tab.png)

Displays current version (1.0.0), GNU GPLv3 license terms, developer metadata, diagnostic environment info, and official GitHub repository links.

---

## 10. Frequently Asked Questions & Troubleshooting

### Q1: The device is not detected when plugged in via USB?
- Ensure **USB Debugging** is enabled in device Developer Options.
- Check the phone screen and tap "Always allow from this computer".
- Verify that Windows OEM USB drivers are installed.

### Q2: How do I connect to my phone over Wi-Fi?
1. On Android 11+, go to Developer Options > Wireless Debugging.
2. Tap "Pair device with pairing code", then enter the IP, port, and 6-digit code in the A11yAdbUI pairing dialog.
3. Once paired, enter the connection IP/Port and click **Connect Wirelessly**.

### Q3: Does A11yAdbUI require Administrator privileges?
- No. Both the installer and portable version run under standard user privileges. All configuration is stored safely in `%APPDATA%\tecwindow\a11yAdbUI`.
