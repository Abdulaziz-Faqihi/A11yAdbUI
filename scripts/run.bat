@echo off
setlocal EnableDelayedExpansion

set "REPO_ROOT=%~dp0.."
pushd "%REPO_ROOT%"

:: Locate virtual environment (prefer repository-local .venv)
set "VENV_DIR="
if exist "%REPO_ROOT%\.venv\Scripts\python.exe" (
    set "VENV_DIR=%REPO_ROOT%\.venv"
) else if exist "%USERPROFILE%\.venv\Scripts\python.exe" (
    :: Only fall back to user-profile venv if it actually contains a11yadbui
    "%USERPROFILE%\.venv\Scripts\python.exe" -c "import a11yadbui" >nul 2>&1
    if not errorlevel 1 (
        set "VENV_DIR=%USERPROFILE%\.venv"
    )
)

if "%VENV_DIR%"=="" (
    echo [ERROR] Repository virtual environment not found at "%REPO_ROOT%\.venv".
    echo Please run scripts\setup_env.bat first to set up the environment.
    popd
    exit /b 1
)

:: Ensure a11yadbui is importable / installed in the virtual environment
"%VENV_DIR%\Scripts\python.exe" -c "import a11yadbui" >nul 2>&1
if errorlevel 1 (
    echo [INFO] Package 'a11yadbui' is not installed in virtual environment "%VENV_DIR%".
    echo Installing 'a11yadbui' in editable mode ...
    "%VENV_DIR%\Scripts\python.exe" -m pip install -e "%REPO_ROOT%"
    if errorlevel 1 (
        echo [ERROR] Failed to install 'a11yadbui' in editable mode.
        echo Please run scripts\setup_env.bat to install all required dependencies.
        popd
        exit /b 1
    )
)

:: Ensure src directory is on PYTHONPATH for src-layout compatibility
if defined PYTHONPATH (
    set "PYTHONPATH=%REPO_ROOT%\src;%PYTHONPATH%"
) else (
    set "PYTHONPATH=%REPO_ROOT%\src"
)

echo Starting A11yAdbUI ...
"%VENV_DIR%\Scripts\python.exe" -m a11yadbui %*
set "EXIT_CODE=%errorlevel%"

popd
exit /b %EXIT_CODE%
