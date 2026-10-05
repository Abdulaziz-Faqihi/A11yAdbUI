#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$REPO_ROOT"

# Locate virtual environment (prefer repository-local .venv)
VENV_DIR=""
if [ -f "$REPO_ROOT/.venv/bin/python" ]; then
    VENV_DIR="$REPO_ROOT/.venv"
elif [ -f "$HOME/.venv/bin/python" ]; then
    if "$HOME/.venv/bin/python" -c "import a11yadbui" >/dev/null 2>&1; then
        VENV_DIR="$HOME/.venv"
    fi
fi

if [ -z "$VENV_DIR" ]; then
    echo "[ERROR] Repository virtual environment not found at \"$REPO_ROOT/.venv\"."
    echo "Please run scripts/setup_env.sh first to set up the environment."
    exit 1
fi

# Ensure a11yadbui is importable / installed in the virtual environment
if ! "$VENV_DIR/bin/python" -c "import a11yadbui" >/dev/null 2>&1; then
    echo "[INFO] Package 'a11yadbui' is not installed in virtual environment \"$VENV_DIR\"."
    echo "Installing 'a11yadbui' in editable mode ..."
    "$VENV_DIR/bin/python" -m pip install -e "$REPO_ROOT"
fi

# Ensure src directory is on PYTHONPATH for src-layout compatibility
if [ -n "$PYTHONPATH" ]; then
    export PYTHONPATH="$REPO_ROOT/src:$PYTHONPATH"
else
    export PYTHONPATH="$REPO_ROOT/src"
fi

echo "Starting A11yAdbUI ..."
exec "$VENV_DIR/bin/python" -m a11yadbui "$@"
