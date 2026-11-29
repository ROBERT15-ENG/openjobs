#!/usr/bin/env bash
# Online SQLite backup — safe for cron while the API is running (sqlite3 .backup).
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
# shellcheck source=/dev/null
source <(grep -v '^#' "$REPO_ROOT/.env" 2>/dev/null | sed 's/^/export /' || true)

DB_PATH="${SQLITE_PATH:-${DATABASE_URL:-/var/lib/openjobs/jobs.db}}"
BACKUP_DIR="${SQLITE_BACKUP_DIR:-/var/backups/openjobs}"
RETENTION_DAYS="${SQLITE_BACKUP_RETENTION_DAYS:-7}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
DEST="$BACKUP_DIR/jobs-${STAMP}.db"

mkdir -p "$BACKUP_DIR"
sqlite3 "$DB_PATH" ".backup '$DEST'"
gzip -f "$DEST"
DEST_GZ="${DEST}.gz"

find "$BACKUP_DIR" -name 'jobs-*.db.gz' -type f -mtime "+${RETENTION_DAYS}" -delete

echo "Backup written: $DEST_GZ"