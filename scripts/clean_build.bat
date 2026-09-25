@echo off
setlocal EnableDelayedExpansion

set "REPO_ROOT=%~dp0.."
pushd "%REPO_ROOT%"

echo Cleaning build and distribution directories ...

if exist "build" (
    echo Removing build\ ...
    rmdir /s /q "build"
)

if exist "dist" (
    echo Removing dist\ ...
    rmdir /s /q "dist"
)

echo [OK] Clean build completed.
popd
exit /b 0
