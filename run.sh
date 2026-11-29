#!/bin/bash
# OpenJobs API — development or Gunicorn production server
set -euo pipefail
cd "$(dirname "$0")"

if ! python3 -c "import flask" 2>/dev/null; then
  pip install -r requirements.txt
fi

export SQLITE_PATH="${SQLITE_PATH:-jobs.db}"

if [[ "${USE_GUNICORN:-}" == "1" || "${FLASK_ENV:-}" == "production" ]]; then
  WORKERS="${GUNICORN_WORKERS:-1}"
  PORT="${PORT:-5700}"
  echo "Starting Gunicorn (${WORKERS} worker(s)) on :${PORT}, SQLite at ${SQLITE_PATH}"
  exec gunicorn -w "$WORKERS" -b "0.0.0.0:${PORT}" --chdir api --timeout 120 server:app
fi

echo "Starting Flask dev server on :${PORT:-5700}"
cd api
exec python3 server.py