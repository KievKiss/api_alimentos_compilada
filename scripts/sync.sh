#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"
source .venv/bin/activate
export PYTHONPATH="$ROOT_DIR"
python -m backend.app.cli.main sync --off-query "${1:-protein bar}" --usda-query "${2:-apple}" --off-page-size "${3:-20}" --usda-page-size "${4:-20}"
