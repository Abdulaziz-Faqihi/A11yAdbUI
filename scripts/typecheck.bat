@echo off
setlocal EnableDelayedExpansion

set "REPO_ROOT=%~dp0.."
pushd "%REPO_ROOT%"

:: Locate virtual environment
set "VENV_DIR="
if exist "%REPO_ROOT%\.venv\Scripts\mypy.exe" (
    set "VENV_DIR=%REPO_ROOT%\.venv"
) else if exist "%USERPROFILE%\.venv\Scripts\mypy.exe" (
    set "VENV_DIR=%USERPROFILE%\.venv"
)

if "%VENV_DIR%"=="" (
    echo [ERROR] Mypy not found in virtual environment.
    echo Please run scripts\setup_env.bat first.
    popd
    exit /b 1
)

echo Running Mypy type check ...
"%VENV_DIR%\Scripts\mypy.exe" src tests %*
set "EXIT_CODE=%errorlevel%"

popd
exit /b %EXIT_CODE%
