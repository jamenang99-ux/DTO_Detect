#!/usr/bin/env bash
# Nightly Postgres dump. Run from the project directory (cron or systemd timer).
set -euo pipefail

cd "$(dirname "$0")"

set -a
# shellcheck disable=SC1091
source .env
set +a

mkdir -p backups
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
docker compose exec -T postgres \
  pg_dump -U "${POSTGRES_USER}" -d "${POSTGRES_DB}" \
  | gzip > "backups/komnot-${STAMP}.sql.gz"

# Keep 14 days of backups.
find backups -name 'komnot-*.sql.gz' -mtime +14 -delete

echo "backup: backups/komnot-${STAMP}.sql.gz"