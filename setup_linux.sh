#!/usr/bin/env bash
set -euo pipefail

echo "TYPEFLOW - Linux/macOS Setup"
if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3.12+ is required." >&2
  exit 1
fi

if [ ! -d ".venv" ]; then
  python3 -m venv .venv
fi
source .venv/bin/activate

python -m pip install --upgrade pip
pip install -r requirements.txt

if [ ! -f ".env" ]; then
  cp .env.example .env
  echo "Created .env from .env.example. Please change SECRET_KEY."
fi

flask --app run.py init-db
python seed_data.py

echo "Setup complete."
echo "Create an admin with: flask --app run.py create-admin"
echo "Run with: python run.py"
