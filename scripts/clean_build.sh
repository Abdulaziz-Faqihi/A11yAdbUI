#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$REPO_ROOT"

echo "Cleaning build and distribution directories ..."

# Check if A11yAdbUI is currently running
if pgrep -f "A11yAdbUI" >/dev/null 2>&1; then
    echo "[WARNING] A11yAdbUI appears to be currently running."
    echo "Running instances lock build artifacts and prevent cleanup."
    echo "Please close A11yAdbUI before cleaning build directories."
fi

CLEAN_FAILED=0

# Remove build directory if present
if [ -d "$REPO_ROOT/build" ]; then
    echo "Removing build/ ..."
    rm -rf "$REPO_ROOT/build" || CLEAN_FAILED=1
    if [ -d "$REPO_ROOT/build" ]; then
        echo "[ERROR] Failed to remove directory: \"$REPO_ROOT/build\""
        CLEAN_FAILED=1
    fi
fi

# Remove dist directory if present
if [ -d "$REPO_ROOT/dist" ]; then
    echo "Removing dist/ ..."
    rm -rf "$REPO_ROOT/dist" || CLEAN_FAILED=1
    if [ -d "$REPO_ROOT/dist" ]; then
        echo "[ERROR] Failed to remove directory: \"$REPO_ROOT/dist\""
        CLEAN_FAILED=1
    fi
fi

if [ "$CLEAN_FAILED" -ne 0 ]; then
    echo "[ERROR] Clean build failed: build artifacts could not be completely removed."
    exit 1
fi

echo "[OK] Clean build completed successfully."
exit 0
