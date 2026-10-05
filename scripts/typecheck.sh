#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$REPO_ROOT"

# Locate virtual environment (prefer repository-local .venv)
VENV_DIR=""
if [ -f "$REPO_ROOT/.venv/bin/mypy" ]; then
    VENV_DIR="$REPO_ROOT/.venv"
elif [ -f "$HOME/.venv/bin/mypy" ]; then
    VENV_DIR="$HOME/.venv"
fi

if [ -z "$VENV_DIR" ]; then
    echo "[ERROR] Mypy not found in virtual environment at \"$REPO_ROOT/.venv\"."
    echo "Please run scripts/setup_env.sh first to set up the environment."
    exit 1
fi

echo "Running Mypy type check ..."
exec "$VENV_DIR/bin/mypy" "$REPO_ROOT/src" "$REPO_ROOT/tests" "$@"
