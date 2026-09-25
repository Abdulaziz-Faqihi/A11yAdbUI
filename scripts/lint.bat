@echo off
setlocal EnableDelayedExpansion

set "REPO_ROOT=%~dp0.."
pushd "%REPO_ROOT%"

:: Locate virtual environment
set "VENV_DIR="
if exist "%REPO_ROOT%\.venv\Scripts\ruff.exe" (
    set "VENV_DIR=%REPO_ROOT%\.venv"
) else if exist "%USERPROFILE%\.venv\Scripts\ruff.exe" (
    set "VENV_DIR=%USERPROFILE%\.venv"
)

if "%VENV_DIR%"=="" (
    echo [ERROR] Ruff not found in virtual environment.
    echo Please run scripts\setup_env.bat first.
    popd
    exit /b 1
)

echo Running Ruff check ...
"%VENV_DIR%\Scripts\ruff.exe" check src tests
if errorlevel 1 (
    echo [ERROR] Ruff lint check failed.
    popd
    exit /b 1
)

echo Running Ruff format check ...
"%VENV_DIR%\Scripts\ruff.exe" format --check src tests
if errorlevel 1 (
    echo [ERROR] Ruff format check failed.
    popd
    exit /b 1
)

echo [OK] All quality and lint checks passed!
popd
exit /b 0
