#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"
source .venv/bin/activate
export PYTHONPATH="$ROOT_DIR"
if [ "${1:-}" = "--barcode" ]; then
  python -m backend.app.cli.main import-off-barcode --barcode "$2"
elif [ "${1:-}" = "--file" ]; then
  python -m backend.app.cli.main import-off-file --file "$2" --mode "${3:-query}" --page-size "${4:-20}"
else
  python -m backend.app.cli.main import-off-search --query "${1:-protein bar}" --page-size "${2:-20}"
fi
