#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"
source .venv/bin/activate
export PYTHONPATH="$ROOT_DIR"
python -m backend.app.cli.main import-tbca-search --query "$1" --page-size "${2:-10}"
