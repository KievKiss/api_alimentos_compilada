#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"
source .venv/bin/activate
bash scripts/bootstrap_db.sh
export PYTHONPATH="$ROOT_DIR"
export DATABASE_URL="${TEST_DATABASE_URL:-postgresql+psycopg://nutrition:nutrition@localhost:5432/nutrition_test}"
alembic upgrade head
pytest -q
