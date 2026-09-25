@echo off
setlocal EnableDelayedExpansion

set "REPO_ROOT=%~dp0.."
pushd "%REPO_ROOT%"

:: Locate virtual environment (prefer repository-local .venv)
set "VENV_DIR="
if exist "%REPO_ROOT%\.venv\Scripts\python.exe" (
    set "VENV_DIR=%REPO_ROOT%\.venv"
) else if exist "%USERPROFILE%\.venv\Scripts\python.exe" (
    "%USERPROFILE%\.venv\Scripts\python.exe" -c "import a11yadbui" >nul 2>&1
    if not errorlevel 1 (
        set "VENV_DIR=%USERPROFILE%\.venv"
    )
)

if "%VENV_DIR%"=="" (
    echo [ERROR] Virtual environment not found at "%REPO_ROOT%\.venv".
    echo Please run scripts\setup_env.bat first to set up the build environment.
    popd
    exit /b 1
)

:: Verify cx_Freeze is installed
"%VENV_DIR%\Scripts\python.exe" -c "import cx_Freeze" >nul 2>&1
if errorlevel 1 (
    echo [ERROR] cx_Freeze is not installed in virtual environment "%VENV_DIR%".
    echo Please run scripts\setup_env.bat to install development dependencies.
    popd
    exit /b 1
)

:: Ensure a11yadbui is importable / installed in the virtual environment
"%VENV_DIR%\Scripts\python.exe" -c "import a11yadbui" >nul 2>&1
if errorlevel 1 (
    echo [INFO] Installing 'a11yadbui' in editable mode into "%VENV_DIR%" ...
    "%VENV_DIR%\Scripts\python.exe" -m pip install -e "%REPO_ROOT%"
    if errorlevel 1 (
        echo [ERROR] Failed to install 'a11yadbui' in virtual environment.
        popd
        exit /b 1
    )
)

:: Check if A11yAdbUI.exe is currently running and locking previous build output
tasklist /FI "IMAGENAME eq A11yAdbUI.exe" 2>nul | find /I "A11yAdbUI.exe" >nul 2>&1
if not errorlevel 1 (
    echo [ERROR] A11yAdbUI.exe is currently running.
    echo Running instances lock build artifacts and cause cx-Freeze to fail with:
    echo   "error: the build_exe directory cannot be cleaned"
    echo Please close A11yAdbUI.exe before building.
    popd
    exit /b 1
)

:: Clean previous build directories before running cx-Freeze
echo Cleaning previous build artifacts ...
call "%~dp0clean_build.bat"
if errorlevel 1 (
    echo [ERROR] Pre-build cleanup failed. Cannot proceed with build while output is locked.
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

:: Verify executable was produced
if not exist "%REPO_ROOT%\dist\A11yAdbUI\A11yAdbUI.exe" (
    echo [ERROR] Build completed but executable was not found at: dist\A11yAdbUI\A11yAdbUI.exe
    popd
    exit /b 1
)

echo ========================================================
echo Build succeeded!
echo Executable located at: dist\A11yAdbUI\A11yAdbUI.exe
echo ========================================================

popd
exit /b 0
