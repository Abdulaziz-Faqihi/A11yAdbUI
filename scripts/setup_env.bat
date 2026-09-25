@echo off
setlocal EnableDelayedExpansion

set "REPO_ROOT=%~dp0.."
pushd "%REPO_ROOT%"

echo ========================================================
echo A11yAdbUI - Development Environment Setup
echo ========================================================

:: Check for Python
where python >nul 2>&1
if errorlevel 1 (
    where py >nul 2>&1
    if errorlevel 1 (
        echo [ERROR] Python is not found in PATH or via the 'py' launcher.
        echo Please install Python 3.11 or later and ensure it is added to PATH.
        popd
        exit /b 1
    ) else (
        set "PYTHON_CMD=py -3"
    )
) else (
    set "PYTHON_CMD=python"
)

echo Using Python: %PYTHON_CMD%
%PYTHON_CMD% --version
if errorlevel 1 (
    echo [ERROR] Failed to execute Python.
    popd
    exit /b 1
)

:: Create virtual environment if missing
set "VENV_DIR=%REPO_ROOT%\.venv"
if not exist "%VENV_DIR%\Scripts\python.exe" (
    echo Creating virtual environment in .venv ...
    %PYTHON_CMD% -m venv "%VENV_DIR%"
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment.
        popd
        exit /b 1
    )
    echo Virtual environment created.
) else (
    echo Virtual environment already exists at .venv.
)

:: Upgrade pip and build tools
echo Upgrading pip ...
"%VENV_DIR%\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 (
    echo [WARNING] Failed to upgrade pip, proceeding with package installation...
)

:: Install package with development dependencies
echo Installing A11yAdbUI with development dependencies ...
"%VENV_DIR%\Scripts\python.exe" -m pip install -e .[dev]
if errorlevel 1 (
    echo [ERROR] Dependency installation failed.
    popd
    exit /b 1
)

echo ========================================================
echo Environment setup completed successfully!
echo You can now run:
echo   scripts\run.bat       - Launch the application
echo   scripts\test.bat      - Run test suite
echo   scripts\lint.bat      - Run linter and formatting checks
echo   scripts\typecheck.bat - Run static type analysis
echo   scripts\build.bat     - Build standalone package with cx-Freeze
echo ========================================================

popd
exit /b 0
