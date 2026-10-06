# What's New — A11yAdbUI

## Version v1.0.0 (Official Initial Release) — October 6, 2026

We are thrilled to announce the official release of **A11yAdbUI**; an accessible, modern, open-source graphical user interface for the Android Debug Bridge (ADB).

---

### 🌟 Key Highlights & Features in This Release:

#### ♿ 1. Accessibility First
- **Full Screen Reader Compatibility**: Engineered for NVDA, JAWS, and Windows Narrator with explicit accessible names and descriptive text.
- **No Focus Traps**: Custom-built table and text edit controls prevent keyboard traps and allow standard `Tab` / `Shift+Tab` traversal.
- **Complete Keyboard Navigation**: Rapid access to all application tabs (`Alt+D`, `Alt+A`, `Alt+S`, `Alt+L`, `Alt+C`, `Alt+E`, `Alt+B`).
- **New Global Function Keys**:
  - `F1`: Open the comprehensive HTML User Guide.
  - `F2`: Display What's New notes.
  - `F3`: Trigger an instant check for updates.
- **High Contrast Theme**: Specially tuned high-contrast palette for low-vision users, alongside Dark, Light, and System modes.

#### 📱 2. Advanced Device Management
- **Real-Time Discovery**: Continuous, instant detection of USB and network-connected devices.
- **Wireless Connection & Pairing**: Connect over Wi-Fi and pair via pairing codes for Android 11+ devices.
- **Hardware Diagnostics**: View battery level, charge status, Android version, SDK level, and hardware details.
- **Safe Reboot Control**: Reboot to Normal, Recovery, Bootloader, and Fastboot modes.

#### 📦 3. Application Lifecycle Management
- **Install APKs**: Drag-and-drop file support with options for version downgrade, reinstall, and automatic permission granting.
- **Extract APKs**: Pull any installed application package directly to your computer with a single click.
- **App Control**: Launch activities, force stop processes, clear data and cache, and uninstall with optional data preservation.
- **Package Details**: Inspect permissions, installation times, and APK file paths.

#### 📋 4. Real-Time Logcat Stream
- High-performance circular buffer prevents UI stutter even during heavy log bursts.
- Instant search and filtering by level (Verbose, Debug, Info, Warn, Error, Fatal).
- Auto-scroll toggle, pause/resume streaming, and file export.

#### 💻 5. ADB Shell & Terminal
- **Standard Command Mode**: Tokenized and safe argument execution with history navigation.
- **Advanced Terminal Mode**: Interactive shell execution for power users.

#### 📸 6. Screen Capture & Recording
- Full native resolution screenshot capture with preview and auto-save.
- Video screen recording with an active timer and automated MP4 extraction.

#### 🔄 7. Integrated In-App Updates
- Automatic once-per-startup update check (customizable in Settings).
- Interactive update dialog with localized release notes, SHA-256 verification, and automated background installation.

---

### 🚀 Roadmap & Future Enhancements:
- **Screen Mirroring**: Real-time display streaming and computer-based input control via Scrcpy.
- **A11yAdbUI Companion Bridge**: Extraction of localized application labels and high-resolution icons.
- **Extended Fastboot Tooling**: Additional firmware flashing and partition management tools.
