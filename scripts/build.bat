@echo off
setlocal EnableDelayedExpansion

set "REPO_ROOT=%~dp0.."
pushd "%REPO_ROOT%"

:: Locate virtual environment
set "VENV_DIR="
if exist "%REPO_ROOT%\.venv\Scripts\python.exe" (
    set "VENV_DIR=%REPO_ROOT%\.venv"
) else if exist "%USERPROFILE%\.venv\Scripts\python.exe" (
    set "VENV_DIR=%USERPROFILE%\.venv"
)

if "%VENV_DIR%"=="" (
    echo [ERROR] Virtual environment not found.
    echo Please run scripts\setup_env.bat first.
    popd
    exit /b 1
)

echo ========================================================
echo Building A11yAdbUI standalone distribution with cx-Freeze
echo ========================================================

"%VENV_DIR%\Scripts\python.exe" setup.py build_exe
if errorlevel 1 (
    echo [ERROR] cx-Freeze build failed.
    popd
    exit /b 1
)

echo ========================================================
echo Build succeeded!
echo Executable located at: dist\A11yAdbUI\A11yAdbUI.exe
echo ========================================================

popd
exit /b 0
