#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$REPO_ROOT"

echo "========================================================"
echo "A11yAdbUI - Development Environment Setup (macOS / Linux)"
echo "========================================================"

# Check for Python 3.11+
PYTHON_CMD=""
for cmd in python3 python; do
    if command -v "$cmd" >/dev/null 2>&1; then
        if "$cmd" -c "import sys; exit(0 if sys.version_info >= (3, 11) else 1)" 2>/dev/null; then
            PYTHON_CMD="$cmd"
            break
        fi
    fi
done

if [ -z "$PYTHON_CMD" ]; then
    echo "[ERROR] Python 3.11 or later was not found in PATH."
    echo "Please install Python 3.11+ using your package manager (e.g. brew, apt, dnf, pacman)."
    exit 1
fi

echo "Using Python: $PYTHON_CMD ($("$PYTHON_CMD" --version))"

# Create repository-local virtual environment if missing
VENV_DIR="$REPO_ROOT/.venv"
if [ ! -f "$VENV_DIR/bin/python" ]; then
    echo "Creating virtual environment in .venv ..."
    "$PYTHON_CMD" -m venv "$VENV_DIR"
    echo "Virtual environment created."
else
    echo "Virtual environment already exists at \"$VENV_DIR\"."
fi

# Upgrade pip and build tools
echo "Upgrading pip ..."
"$VENV_DIR/bin/python" -m pip install --upgrade pip || {
    echo "[WARNING] Failed to upgrade pip, proceeding with package installation..."
}

# Install package in editable mode with development dependencies
echo "Installing A11yAdbUI with development dependencies ..."
"$VENV_DIR/bin/python" -m pip install -e "$REPO_ROOT[dev]"

# Verify package import in virtual environment
echo "Verifying package installation ..."
"$VENV_DIR/bin/python" -c "import a11yadbui; print('Successfully imported a11yadbui from:', a11yadbui.__file__)"

echo "========================================================"
echo "Environment setup completed successfully!"
echo "You can now run:"
echo "  scripts/run.sh       - Launch the application"
echo "  scripts/test.sh      - Run test suite"
echo "  scripts/lint.sh      - Run linter and formatting checks"
echo "  scripts/typecheck.sh - Run static type analysis"
echo "  scripts/build.sh     - Build standalone package with cx-Freeze"
echo "========================================================"
