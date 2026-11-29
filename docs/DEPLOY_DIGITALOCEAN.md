# Deploying OpenJobs on DigitalOcean (single Droplet)

Production and staging today run on one **Droplet** (e.g. `openjobs-staging` in **syd1**), not App Platform. **Caddy** terminates TLS and routes:

| Host | Backend |
|------|---------|
| `staging.openjobs.com.au`, `openjobs.com.au`, `www.openjobs.com.au` | Next.js (`web/`) on `127.0.0.1:3000` |
| `api.staging.openjobs.com.au`, `api.openjobs.com.au` | Gunicorn + Flask (`api/server.py`) on `127.0.0.1:5700` |

There is **no separate DO Volume** — the droplet disk is persistent. Store SQLite at a fixed path on the host:

```text
/var/lib/openjobs/jobs.db
```

Set `SQLITE_PATH=/var/lib/openjobs/jobs.db` for the API service. Do **not** set `DATABASE_URL` to `postgres://` — the app refuses Postgres URLs.

## One-time host setup

```bash
sudo mkdir -p /var/lib/openjobs /var/backups/openjobs /etc/openjobs
sudo chown deploy:deploy /var/lib/openjobs /var/backups/openjobs   # replace deploy with your UNIX user
```

Clone the repo (e.g. `/opt/openjobs`), install Python deps and build Next:

```bash
cd /opt/openjobs
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cd web && npm ci && npm run build
```

Environment for production lives in `/etc/openjobs/api.env` (mode `600`). Example:

```bash
SQLITE_PATH=/var/lib/openjobs/jobs.db
FLASK_ENV=production
SECRET_KEY=…
JWT_SECRET=…
APP_URL=https://openjobs.com.au
ALLOWED_ORIGINS=https://openjobs.com.au,https://www.openjobs.com.au
# Staging API component example:
# APP_URL=https://staging.openjobs.com.au
# FLASK_ENV=staging
# ROBOTS_DISALLOW_ALL=true
```

Web server env `/etc/openjobs/web.env`:

```bash
API_BASE=http://127.0.0.1:5700
APP_URL=https://openjobs.com.au
NEXT_PUBLIC_SITE_URL=https://openjobs.com.au
PORT=3000
```

Staging web must set the staging hostname on both `APP_URL` and `NEXT_PUBLIC_SITE_URL` (e.g. `https://staging.openjobs.com.au`) plus `ROBOTS_DISALLOW_ALL=true` or `FLASK_ENV=staging`. See `docs/SEO.md`.

## systemd — Flask API (Gunicorn)

**1 GB RAM + SQLite:** use **1 worker** (2 only if you monitor memory and accept occasional `database is locked`).

See `docs/deploy/openjobs-api.service`. Install:

```bash
sudo cp docs/deploy/openjobs-api.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now openjobs-api
```

Start command equivalent:

```bash
gunicorn -w 1 -b 127.0.0.1:5700 --chdir /opt/openjobs/api --timeout 120 server:app
```

Schema runs on boot via `api/db_schema.py` (called from `server.py`).

## systemd — Next.js

See `docs/deploy/openjobs-web.service`.

```bash
sudo cp docs/deploy/openjobs-web.service /etc/systemd/system/
sudo systemctl enable --now openjobs-web
```

## Caddy

See `docs/deploy/Caddyfile.example`. Copy into your server Caddy config (often `/etc/caddy/Caddyfile`), adjust email and paths, then:

```bash
sudo caddy validate --config /etc/caddy/Caddyfile
sudo systemctl reload caddy
```

Next must not expose Flask on the public internet; the browser talks to Next, and Next server routes proxy to `API_BASE`.

## Nightly SQLite backup

On the droplet, cron as root or `deploy`:

```cron
15 3 * * * SQLITE_PATH=/var/lib/openjobs/jobs.db SQLITE_BACKUP_DIR=/var/backups/openjobs /opt/openjobs/scripts/backup_sqlite.sh >> /var/log/openjobs-backup.log 2>&1
```

The script uses `sqlite3 .backup` (online backup), prunes files older than `SQLITE_BACKUP_RETENTION_DAYS` (default 14), and optionally uploads to DO Spaces when `SPACES_BUCKET` and `s3cmd` are configured.

## Health check

```bash
curl -sS https://api.staging.openjobs.com.au/api/health
```

## Admin bootstrap

```bash
sudo -u deploy bash -c 'cd /opt/openjobs && source .venv/bin/activate && SQLITE_PATH=/var/lib/openjobs/jobs.db python api/db_schema.py --admin you@example.com'
```

## Local development

Use `SQLITE_PATH=jobs.db` in the repo root (see `.env.example`). Run `./run.sh` or set `USE_GUNICORN=1` to match production.