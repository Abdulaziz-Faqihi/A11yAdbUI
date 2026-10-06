# A11yAdbUI

An accessible graphical user interface for Android Debug Bridge (ADB), designed with Windows desktop accessibility (NVDA, JAWS, Narrator) and keyboard navigation as first-class requirements.

[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![Version 1.0.0](https://img.shields.io/badge/version-1.0.0-green.svg)](https://github.com/MesterPerfect/A11yAdbUI/releases)

---

## Documentation & User Guides / التوثيق ودليل الاستخدام

- 📖 **[دليل المستخدم الشامل باللغة العربية (Arabic User Guide)](docs/user_guide_ar.md)**
- 📖 **[Comprehensive User Guide in English](docs/user_guide_en.md)**

---

## المميزات الرئيسية / Key Features

### المميزات الرئيسية (العربية):
- **واجهة ميسّرة بالكامل (Accessibility First):** توافق كامل مع قارئات الشاشة (NVDA, JAWS, Narrator) وتنقل سلس عبر لوحة المفاتيح بدون الحاجة إلى الفأرة أو مصائد التركيز.
- **إدارة متقدمة للأجهزة:** استكشاف فوري وتلقائي للأجهزة المتصلة عبر USB والمحاكيات، دعم الاتصال اللاسلكي عبر Wi-Fi، وخيارات سريعة لإعادة التشغيل (System, Recovery, Bootloader).
- **إدارة شاملة للتطبيقات:** استعراض وتصنيف التطبيقات المثبتة (مستخدم، نظام، الكل)، تثبيت حزم APK بخيارات مرنة، إيقاف إجباري، مسح البيانات، إلغاء التثبيت، وسحب واستخراج ملفات APK إلى الحاسوب.
- **طرفية وسطر أوامر ذكي:** تنفيذ أوامر ADB بأمان وسرعة مع وضعين (الأوامر العادية والطرفية التفاعلية) وسجل تاريخ المدخلات.
- **مستعرض سجلات النظام الحي (Logcat):** متابعة سجلات النظام لحظياً، فلترة المستويات (Verbose حتى Fatal)، البحث السريع، وتصدير السجلات إلى ملفات نصية.
- **التقاط الشاشة وتسجيل الفيديو:** التقاط صور الشاشة بدقة عالية وحفظها كـ PNG مع المعاينة والنسخ، وتسجيل شاشة الجهاز كفيديو MP4.
- **نظام تحديثات داخلي مدمج:** فحص التحديثات عند بدء التشغيل أو يدوياً عبر زر الفحص والاختصار `F3`، مع نافذة لعرض المستجدات وشريط تقدم التحميل وتثبيت صامت آمن (SHA-256).
- **لغات ومظاهر متعددة:** دعم كامل للغتين العربية والإنجليزية مع اتجاه نصوص RTL أصيل، ومظاهر متعددة (داكن، فاتح، وعالي التباين High Contrast).
- **اختصارات عامة سريعة:**
  - `F1`: فتح دليل الاستخدام في المتصفح حسب لغة البرنامج.
  - `F2`: فتح مستجدات البرنامج وسجل التغييرات.
  - `F3`: التحقق الفوري من وجود تحديثات.

### Key Features (English):
- **Accessibility-First Design:** Fully compatible with screen readers (NVDA, JAWS, Narrator) and 100% keyboard navigable without mouse dependency or focus traps.
- **Device Management:** Auto-discovery of USB and emulator devices, wireless Wi-Fi connection, detailed hardware information, and reboot modes (System, Recovery, Bootloader).
- **Application Management:** List and filter installed packages (User, System, All), install APKs with configurable flags, force stop, clear data, uninstall, and extract APKs to PC.
- **Command & Shell Console:** Safe ADB command execution with history memory, quick output copying, and interactive shell mode.
- **Real-Time Logcat Stream:** Live system logs with priority filtering (Verbose to Fatal), text search, and export to text files.
- **Screen & Video Capture:** Take high-res device screenshots (PNG) with preview and clipboard copy, plus MP4 screen video recording.
- **In-App Updater:** Automated startup check or manual check (`F3`), accessible release notes dialog, SHA-256 integrity verification, and silent installer launch.
- **Languages & Themes:** Full Arabic and English support with native RTL layout; Dark, Light, and High Contrast themes.
- **Global Shortcuts:**
  - `F1`: Open User Guide in browser.
  - `F2`: Open What's New notes in browser.
  - `F3`: Check for updates.

---

## Screenshots

| Devices Tab (الأجهزة) | Apps Tab (التطبيقات) |
| :---: | :---: |
| ![Devices Tab](docs/screenshots/01_devices_tab.png) | ![Apps Tab](docs/screenshots/02_apps_tab.png) |

| Logcat Tab (سجلات النظام) | Shell Tab (الطرفية وسطر الأوامر) |
| :---: | :---: |
| ![Logcat Tab](docs/screenshots/04_logcat_tab.png) | ![Shell Tab](docs/screenshots/03_shell_tab.png) |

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

Run code formatting, lint, and static type analysis:
- Windows: `scripts\check.bat`
- macOS / Linux: `./scripts/check.sh`

---

## Standalone cx-Freeze Packaging

### Building the Standalone Application

To package A11yAdbUI into a standalone distribution (automatically cleans previous artifacts before building):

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
