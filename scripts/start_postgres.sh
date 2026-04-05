#!/usr/bin/env bash
set -euo pipefail
if pg_isready -q; then
  echo '[postgres] already running'
  exit 0
fi
pg_ctlcluster 16 main start
sleep 2
pg_isready
