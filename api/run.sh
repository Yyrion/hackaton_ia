#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

VENV_DIR=".venv"

if [ ! -d "$VENV_DIR" ]; then
  echo "→ Creating virtualenv"
  python3 -m venv "$VENV_DIR"
fi

# shellcheck disable=SC1091
source "$VENV_DIR/bin/activate"

echo "→ Installing dependencies"
pip install --quiet --upgrade pip
pip install --quiet -r requirements.txt

if [ -f .env ]; then
  set -a; source .env; set +a
fi

echo "→ Starting API on http://${HOST:-0.0.0.0}:${PORT:-8000}"
exec python main.py
