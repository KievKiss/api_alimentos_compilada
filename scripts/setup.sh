#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"
if [ ! -d .venv ]; then
  python3 -m venv .venv
fi
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
if [ ! -f .env ]; then
  cp .env.example .env
fi
bash scripts/bootstrap_db.sh
alembic upgrade head
PYTHONPATH="$ROOT_DIR" python -m backend.app.cli.main bootstrap-admin
PYTHONPATH="$ROOT_DIR" python -m backend.app.cli.main seed
