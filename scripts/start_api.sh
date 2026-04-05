#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"
source .venv/bin/activate
set -a
source .env
set +a
export PYTHONPATH="$ROOT_DIR"
uvicorn backend.app.main:app --host "$APP_HOST" --port "$APP_PORT" --reload
