# A11yAdbUI: واجهة رسومية ميسرة وسلسة لإدارة أجهزة أندرويد عبر ADB

![الواجهة الرئيسية لبرنامج A11yAdbUI](docs/screenshots/01_devices_tab.png)

[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![Version 1.0.0](https://img.shields.io/badge/version-1.0.0-green.svg)](https://github.com/MesterPerfect/A11yAdbUI/releases)

---

## ما هو A11yAdbUI؟

**A11yAdbUI** هو برنامج مجاني ومفتوح المصدر متعدد المنصات (Cross-Platform) يعمل بتوافق كامل على أنظمة **Windows** و**Linux** و**macOS**، ويهدف إلى تسهيل التعامل مع أداة أندرويد الرسمية Android Debug Bridge (ADB) عبر واجهة رسومية عصرية وبسيطة وميسرة.

صُمم البرنامج لتكون **إمكانية الوصول (Accessibility)** والتوافق مع قارئات الشاشة أولوية قصوى منذ أول سطر برمجي؛ حيث يدعم بشكل أصيل قارئات الشاشة على ويندوز (مثل NVDA وJAWS وWindows Narrator)، وقارئ الشاشة Orca على Linux، وقارئ الشاشة VoiceOver على macOS، مع توفير تجربة استخدام ممتعة وسلسة للمبتدئين، وقوة ومرونة تلبي احتياجات المطورين والمستخدمين المتقدمين.

البرنامج مفتوح المصدر ومرخص تحت رخصة جنو العمومية الإصدار الثالث (GNU GPLv3)، لضمان الشفافية وحرية الاستخدام والتطوير المشترك.

---

## الميزات الرئيسية

يوفر البرنامج مجموعة متكاملة من الأدوات التي تسهل إدارة أجهزة أندرويد والتحكم بها، ومنها:

- استكشاف وإدارة الأجهزة المتصلة سلكيًا عبر USB أو بالمحاكيات تلقائيًا ولحظيًا.
- دعم الاتصال والاقتران اللاسلكي عبر شبكة Wi-Fi لأجهزة أندرويد الحديثة.
- عرض تفاصيل شاملة ودقيقة عن عتاد الجهاز، إصدار النظام، ومستوى البطارية.
- خيارات متعددة وآمنة لإعادة تشغيل الجهاز (الوضع العادي، وضع الاسترداد Recovery، محمل الإقلاع Bootloader، والـ Fastboot).
- استعراض وتصنيف التطبيقات المثبتة على الجهاز (تطبيقات المستخدم، تطبيقات النظام، أو كافة التطبيقات).
- تثبيت حزم وتطبيقات APK مع خيارات متقدمة تشمل السماح بالرجوع لإصدار أقدم، إعادة التثبيت، والترقية.
- استخراج حزم APK للتطبيقات المثبتة وحفظها مباشرة على الحاسوب.
- التحكم الكامل في دورة حياة التطبيقات (تشغيل التطبيق، إيقاف إجباري، مسح البيانات، وإلغاء التثبيت).
- طرفية وسطر أوامر ADB ذكي وآمن مع الاحتفاظ بسجل الأوامر السابقة وسهولة نسخ المخرجات.
- مستعرض سجلات النظام الحي (Logcat) مع فلترة المستويات والبحث والتصدير إلى ملفات نصية.
- التقاط لقطات شاشة بجودة أصلية كاملة مع إمكانية المعاينة والنسخ إلى الحافظة والحفظ المباشر.
- تسجيل شاشة الجهاز كفيديو عالي الجودة بصيغة MP4 مع مؤقت زمني وإيقاف آمن.
- كشف ذكي وتلقائي عن أداة ADB (سواء المضمنة، من مسار النظام PATH، أو من مسار مخصص).
- توافقية كاملة مع قارئات الشاشة وتسميات واضحة وتنقل انسيابي وسلس عبر لوحة المفاتيح.
- واجهة ثنائية اللغة تدعم اللغتين العربية والإنجليزية بشكل أصيل مع اتجاه نصوص RTL وLTR.
- مظاهر متعددة تلائم راحة العين تشمل المظهر الفاتح والداكن ونمط عالي التباين (High Contrast).
- نظام فحص وتثبيت التحديثات الداخلي المدمج للتحقق من أحدث الإصدارات والمستجدات مباشرة.

---

## تحميل البرنامج - Download

يمكنكم تحميل أحدث إصدار من برنامج A11yAdbUI لمختلف أنظمة التشغيل عبر صفحة الإصدارات في GitHub:

[![تحميل A11yAdbUI](https://img.shields.io/badge/Download-A11yAdbUI_v1.0.0-0969da?style=for-the-badge&logo=github)](https://github.com/MesterPerfect/A11yAdbUI/releases)

### خيارات التنزيل حسب نظام التشغيل:

#### 🪟 نظام Windows:
- **ملف التثبيت التلقائي (Installer Setup)**: تنزيل ملف `A11yAdbUI_Setup.exe` وتشغيله لتثبيت البرنامج مع إنشاء اختصارات سطح المكتب وقائمة ابدأ.
- **عبر مدير حزم ويندوز (WinGet)**:
  ```bash
  winget install --id=tecwindow.A11yAdbUI -e
  ```
- **النسخة المحمولة (Portable)**: تنزيل ملف `A11yAdbUI_Windows_Portable_v1.0.0.zip` وفك ضغطه والتشغيل المباشر لملف `A11yAdbUI.exe`.

#### 🐧 أنظمة Linux:
- **حزمة التثبيت لديبيان وأوبونتو (Debian / Ubuntu Package)**: تنزيل ملف `A11yAdbUI_Linux_Installer_v1.0.0.deb` وتثبيته عبر:
  ```bash
  sudo dpkg -i A11yAdbUI_Linux_Installer_v1.0.0.deb
  ```
- **النسخة المحمولة (Portable Archive)**: تنزيل ملف الأرشيف `A11yAdbUI_Linux_Portable_v1.0.0.tar.gz` وفك ضغطه وتشغيل الملف التنفيذي `A11yAdbUI`.

#### 🍏 نظام macOS:
- **صورة القرص (Apple Disk Image)**: تنزيل ملف `A11yAdbUI_macOS_Installer_v1.0.0.dmg` وفتح الملف وسحب البرنامج إلى مجلد التطبيقات (Applications).
- **النسخة المحمولة (Portable)**: تنزيل أرشيف `A11yAdbUI_macOS_Portable_v1.0.0.zip` وفك ضغطه وتشغيل البرنامج مباشرة.

---

## لقطات الشاشة

### النوافذ والتبويبات الرئيسية

| تبويب الأجهزة (Devices Tab) | تبويب التطبيقات (Apps Tab) |
| :---: | :---: |
| ![تبويب الأجهزة](docs/screenshots/01_devices_tab.png) | ![تبويب التطبيقات](docs/screenshots/02_apps_tab.png) |

| الطرفية وسطر الأوامر (Shell Tab) | سجلات النظام (Logcat Tab) |
| :---: | :---: |
| ![الطرفية وسطر الأوامر](docs/screenshots/03_shell_tab.png) | ![سجلات النظام](docs/screenshots/04_logcat_tab.png) |

| الشاشة والوسائط (Screen Tab) | حول البرنامج والتحديثات (About Tab) |
| :---: | :---: |
| ![الشاشة والوسائط](docs/screenshots/05_screen_tab.png) | ![حول البرنامج](docs/screenshots/07_about_tab.png) |

### الإعدادات والمظهر

![إعدادات البرنامج](docs/screenshots/06_settings_tab.png)

---

## بناء وتشغيل البرنامج من الكود المصدري

إذا كنت مطورًا أو ترغب في تجربة البرنامج من الكود المصدري، يمكنك اتباع الخطوات البسيطة التالية:

### المتطلبات الأساسية
- **نظام التشغيل**: Windows 10/11 (64-bit)، أو إحدى توزيعات Linux الحديثة (Ubuntu، Debian، Fedora، Arch Linux، إلخ)، أو macOS 12 أو أحدث.
- **Python**: بيئة [Python 3.11](https://www.python.org/downloads/) أو أحدث مثبتة على جهازك.
- **Git**: أداة Git لاستنساخ المستودع.
- **أداة ADB**: أداة Android Debug Bridge (مضمنة مع الحزم أو عبر مدير الحزم في نظامك مثل `sudo apt install adb` أو `brew install android-platform-tools`).

### خطوات التهيئة والتشغيل

1. استنسخ مستودع المشروع:
   ```bash
   git clone https://github.com/MesterPerfect/A11yAdbUI.git
   cd A11yAdbUI
   ```

2. قم بتهيئة البيئة الافتراضية وتثبيت كافة المتطلبات:
   - **على نظام Windows**:
     ```cmd
     scripts\setup_env.bat
     ```
   - **على أنظمة Linux و macOS**:
     ```bash
     chmod +x scripts/*.sh
     ./scripts/setup_env.sh
     ```

3. لتشغيل البرنامج مباشرة:
   - **على نظام Windows**:
     ```cmd
     scripts\run.bat
     ```
   - **على أنظمة Linux و macOS**:
     ```bash
     ./scripts/run.sh
     ```

4. لتشغيل الاختبارات وفحص الكود:
   - **على نظام Windows**:
     ```cmd
     scripts\test.bat
     scripts\check.bat
     ```
   - **على أنظمة Linux و macOS**:
     ```bash
     ./scripts/test.sh
     ./scripts/check.sh
     ```

5. لبناء الحزمة التنفيذية المستقلة (Standalone Distribution):
   - **على نظام Windows**:
     ```cmd
     scripts\build.bat
     ```
   - **على أنظمة Linux و macOS**:
     ```bash
     ./scripts/build.sh
     ```

---

## التوثيق ودليل الاستخدام

للاطلاع على الشرح الكامل لجميع خصائص البرنامج وطرق استخدامه مع لوحة المفاتيح وقارئات الشاشة:

- 📖 **[دليل الاستخدام الشامل باللغة العربية (User Guide AR)](docs/user_guide_ar.md)** | [تصفح كصفحة ويب HTML](docs/user_guide_ar.html)
- 📖 **[Comprehensive User Guide in English (User Guide EN)](docs/user_guide_en.md)** | [View as Web Page HTML](docs/user_guide_en.html)
- 📋 **[مستجدات الإصدار وما الجديد (What's New)](docs/whats_new_ar.md)** | [تصفح كصفحة ويب HTML](docs/whats_new_ar.html)

---

## الترخيص والمساهمة

برنامج **A11yAdbUI** هو مشروع حر ومفتوح المصدر خاضع لبنود رخصة **GNU General Public License v3.0 (GPLv3)**.

نرحب بجميع المساهمات والاقتراحات البرمجية والإبلاغ عن المشكلات عبر صفحة [المشكلات (Issues)](https://github.com/MesterPerfect/A11yAdbUI/issues) أو تقديم طلبات السحب (Pull Requests).
