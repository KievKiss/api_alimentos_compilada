#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
set -a
source "$ROOT_DIR/.env"
set +a
bash "$ROOT_DIR/scripts/start_postgres.sh"
su - postgres -c "psql -tc \"SELECT 1 FROM pg_roles WHERE rolname = 'nutrition'\" | grep -q 1 || psql -c \"CREATE ROLE nutrition LOGIN PASSWORD 'nutrition';\""
su - postgres -c "psql -tc \"SELECT 1 FROM pg_database WHERE datname = 'nutrition_db'\" | grep -q 1 || psql -c \"CREATE DATABASE nutrition_db OWNER nutrition;\""
su - postgres -c "psql -tc \"SELECT 1 FROM pg_database WHERE datname = 'nutrition_test'\" | grep -q 1 || psql -c \"CREATE DATABASE nutrition_test OWNER nutrition;\""
echo '[db] role and databases are ready'
