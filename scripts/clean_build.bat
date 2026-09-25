@echo off
setlocal EnableDelayedExpansion

set "REPO_ROOT=%~dp0.."
pushd "%REPO_ROOT%"

echo Cleaning build and distribution directories ...

:: Check if A11yAdbUI.exe is currently running
tasklist /FI "IMAGENAME eq A11yAdbUI.exe" 2>nul | find /I "A11yAdbUI.exe" >nul 2>&1
if not errorlevel 1 (
    echo [WARNING] A11yAdbUI.exe is currently running.
    echo Running instances lock build artifacts and prevent cleanup.
    echo Please close A11yAdbUI before cleaning build directories.
)

set "CLEAN_FAILED=0"

:: Remove build directory if present
if exist "%REPO_ROOT%\build" (
    echo Removing build\ ...
    rmdir /s /q "%REPO_ROOT%\build" >nul 2>&1
    if exist "%REPO_ROOT%\build" (
        echo [ERROR] Failed to remove directory: "%REPO_ROOT%\build"
        echo Files or folders inside build\ are locked by another process.
        set "CLEAN_FAILED=1"
    )
)

:: Remove dist directory if present
if exist "%REPO_ROOT%\dist" (
    echo Removing dist\ ...
    rmdir /s /q "%REPO_ROOT%\dist" >nul 2>&1
    if exist "%REPO_ROOT%\dist" (
        echo [ERROR] Failed to remove directory: "%REPO_ROOT%\dist"
        echo Files inside dist\ like dist\A11yAdbUI\A11yAdbUI.exe or DLLs are locked.
        echo A previous build of A11yAdbUI may still be running in the background.
        echo Please terminate A11yAdbUI.exe or close any process using files in dist\ and try again.
        set "CLEAN_FAILED=1"
    )
)

if "!CLEAN_FAILED!"=="1" (
    echo [ERROR] Clean build failed: build artifacts could not be completely removed.
    popd
    exit /b 1
)

echo [OK] Clean build completed successfully.
popd
exit /b 0
