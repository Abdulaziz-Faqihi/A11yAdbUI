# Android SDK Platform-Tools (ADB) Directory

Place your Android SDK platform-tools files here if you wish to bundle ADB with A11yAdbUI:
- adb.exe
- AdbWinApi.dll
- AdbWinUsbApi.dll
- (and any associated files / NOTICE)

When building the standalone application via `scripts\build.bat` or `setup.py`, this entire folder will automatically be packaged into:
  dist\A11yAdbUI\platform-tools\

And included in the Inno Setup installer:
  dist\installer\A11yAdbUI_Setup.exe

If this directory is left empty, A11yAdbUI will automatically fall back to using ADB from the user's system PATH or a custom path specified in Settings.
