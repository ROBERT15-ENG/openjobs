#!/usr/bin/env bash
# Online SQLite backup suitable for nightly cron (uses the built-in backup API).
# Requires: sqlite3, optional s3cmd or doctl for Spaces upload.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
# shellcheck source=/dev/null
source <(grep -v '^#' "$REPO_ROOT/.env" 2>/dev/null | sed 's/^/export /' || true)

DB_PATH="${SQLITE_PATH:-${DATABASE_URL:-/var/lib/openjobs/jobs.db}}"
BACKUP_DIR="${SQLITE_BACKUP_DIR:-/var/backups/openjobs}"
RETENTION_DAYS="${SQLITE_BACKUP_RETENTION_DAYS:-14}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
DEST="$BACKUP_DIR/jobs-${STAMP}.db"

mkdir -p "$BACKUP_DIR"
sqlite3 "$DB_PATH" ".backup '$DEST'"

find "$BACKUP_DIR" -name 'jobs-*.db' -type f -mtime "+$RETENTION_DAYS" -delete

# Optional DigitalOcean Spaces upload (set SPACES_BUCKET and AWS credentials for s3cmd)
if [[ -n "${SPACES_BUCKET:-}" ]] && command -v s3cmd &>/dev/null; then
  s3cmd put "$DEST" "s3://${SPACES_BUCKET}/sqlite/$(basename "$DEST")"
fi

echo "Backup written: $DEST"