#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"
source .venv/bin/activate
export PYTHONPATH="$ROOT_DIR"
if [ "${1:-}" = "--file" ]; then
  python -m backend.app.cli.main import-usda-file --file "$2" --page-size "${3:-20}"
else
  python -m backend.app.cli.main import-usda-search --query "${1:-apple}" --page-size "${2:-20}"
fi
