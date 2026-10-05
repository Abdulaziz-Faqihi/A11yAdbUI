#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$REPO_ROOT"

# Locate virtual environment (prefer repository-local .venv)
VENV_DIR=""
if [ -f "$REPO_ROOT/.venv/bin/ruff" ]; then
    VENV_DIR="$REPO_ROOT/.venv"
elif [ -f "$HOME/.venv/bin/ruff" ]; then
    VENV_DIR="$HOME/.venv"
fi

if [ -z "$VENV_DIR" ]; then
    echo "[ERROR] Ruff not found in virtual environment at \"$REPO_ROOT/.venv\"."
    echo "Please run scripts/setup_env.sh first to set up the linting environment."
    exit 1
fi

echo "Running Ruff check ..."
"$VENV_DIR/bin/ruff" check "$REPO_ROOT/src" "$REPO_ROOT/tests" "$@"

echo "Running Ruff format check ..."
"$VENV_DIR/bin/ruff" format --check "$REPO_ROOT/src" "$REPO_ROOT/tests" "$@"

echo "[OK] All quality and lint checks passed!"
