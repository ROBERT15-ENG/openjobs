# Anti-scrape protection (OpenJobs)

Layered, **free** defenses for the Flask API (port 5700) and Next.js frontend (`web/`, port 3000) behind nginx. Public HTML cannot be made 100% unscrapable; these measures raise cost and block obvious bots.

## What each layer stops

| Layer | Stops | Does not stop |
|-------|--------|----------------|
| `robots.txt` | Polite AI/SEO bots that obey rules; hides `/api/` | Malicious scrapers ignoring robots |
| Flask `before_request` UA filter | Known AI crawlers, curl/wget/requests/scrapy, headless markers | Real browsers, verified Googlebot/Bingbot |
| Reverse DNS verification | Fake `Googlebot`/`Bingbot` **UA strings** (fail-open to rate limits only) | DNS errors (treated as fail-open) |
| Flask-Limiter | High-volume IPs on pages/API | Slow human browsing |
| nginx `limit_req` | Edge floods before app | (optional; must be enabled on server) |
| API caps | Bulk JSON export via deep pagination / huge `limit` | One-page browsing |
| `/api/proxy` same-origin | Anonymous JSON proxy abuse | Browser session + login import account |
| Honeypot link | Bots following hidden links | Users not clicking hidden URLs |
| Terms + `ai.txt` + TDM header | Legal deterrence / TDM reservation signal | Technical bypass |

## Environment variables

| Variable | Default | Purpose |
|----------|---------|---------|
| `SCRAPE_ENV` / `APP_ENV` | — | `staging` → block all indexing in `robots.txt` |
| `SCRAPE_BLOCK_ALL_INDEXING` | — | `true` forces staging-style robots |
| `SCRAPE_ALLOWLIST_IPS` | — | Comma-separated IPs never blocked |
| `SCRAPE_ALLOWLIST_UA` | `OpenJobs Imports`, … | UA substrings allowlisted |
| `SCRAPE_HONEYPOT_PATH` | `/.well-known/openjobs-employer-data-feed` | Honeypot URL |
| `SCRAPE_HONEYPOT_BAN_SECONDS` | `86400` | Temp IP ban duration |
| `SCRAPE_DNS_CACHE_TTL` | `3600` | In-memory DNS verify cache (seconds) |
| `SCRAPE_BLOCKLIST_DB` | `DATABASE_URL` / `jobs.db` | SQLite for IP bans |
| `SCRAPE_RATE_LIMIT_DB` | — | SQLite storage for Flask-Limiter |
| `RATE_LIMIT_PAGES` | `60 per minute` | HTML listing/detail |
| `RATE_LIMIT_API_JOBS` | `30 per minute` | `/api/jobs` |
| `RATE_LIMIT_API_SEARCH` | `15 per minute` | `/api/search` |
| `RATE_LIMIT_DEFAULT` | `500/day;100/hour;20/min` | Global default |
| `API_JOBS_MAX_LIMIT` | `25` | Max `limit` query param |
| `API_JOBS_MAX_PAGE` | `20` | Max `page` for list/search |
| `REDIS_URL` | — | Optional Limiter storage |

## Deploy steps (production droplet)

1. Merge this PR and pull on the droplet.
2. Set env in `.env` (production `APP_URL`, allowlist for uptime checker + import worker if needed).
3. `pip install -r requirements.txt` and restart Flask (e.g. gunicorn on `5700`).
4. If using Next.js (`web/`): `cd web && npm ci && npm run build && restart next`.
5. **Optional nginx:** include `deploy/nginx/ratelimit.conf` in `http {}`, add `limit_req` zones to `server {}` as commented in that file, then `nginx -t && systemctl reload nginx`.
6. Verify: `curl -I https://openjobs.com.au/robots.txt`, `curl -I https://openjobs.com.au/ai.txt`, and `curl -A 'python-requests/2.0' https://openjobs.com.au/api/jobs` → expect `403`.

## Next.js middleware

When `web/` is present (see PR #28), `web/src/middleware.ts` applies the same UA denylist at the edge. Search-engine DNS verification remains on Flask for API routes.

## Tests

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
cd web && npm run test   # after PR #28 web tree is on the branch
```