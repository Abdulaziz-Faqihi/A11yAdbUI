@echo off
setlocal EnableDelayedExpansion

set "REPO_ROOT=%~dp0.."
pushd "%REPO_ROOT%"

:: Locate virtual environment (prefer repository-local .venv)
set "VENV_DIR="
if exist "%REPO_ROOT%\.venv\Scripts\mypy.exe" (
    set "VENV_DIR=%REPO_ROOT%\.venv"
) else if exist "%USERPROFILE%\.venv\Scripts\mypy.exe" (
    set "VENV_DIR=%USERPROFILE%\.venv"
)

if "%VENV_DIR%"=="" (
    echo [ERROR] Mypy not found in virtual environment at "%REPO_ROOT%\.venv".
    echo Please run scripts\setup_env.bat first to set up the environment.
    popd
    exit /b 1
)

echo Running Mypy type check ...
"%VENV_DIR%\Scripts\mypy.exe" "%REPO_ROOT%\src" "%REPO_ROOT%\tests" %*
set "EXIT_CODE=%errorlevel%"

popd
exit /b %EXIT_CODE%
