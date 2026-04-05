#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"
source .venv/bin/activate
export PYTHONPATH="$ROOT_DIR"
python -m backend.app.cli.main sync \
  --brazilian-query "${1:-arroz branco cozido}" \
  --off-query "${2:-protein bar}" \
  --usda-query "${3:-apple}" \
  --tbca-page-size "${4:-10}" \
  --taco-page-size "${5:-10}" \
  --off-page-size "${6:-20}" \
  --usda-page-size "${7:-20}"
