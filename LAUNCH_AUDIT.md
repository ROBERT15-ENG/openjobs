# OpenJobs (openjobs.com.au) — Pre-Launch Readiness Audit

**Audit date:** 2026-11-29  
**Repository:** `ROBERT15-ENG/openjobs` (default branch `main`)  
**Auditor scope:** `main`, live **https://staging.openjobs.com.au/** (2026-11-29), branch **`ekip`** (Next.js + partial API fixes), and open draft PRs.

**Important:** Staging and `main` are **not the same codebase state**. Staging runs **Next.js 15** (Caddy → Next, `x-powered-by: Next.js`) talking to a **Flask JSON API**. Default `main` still has critical API bugs that **`ekip`** and PR #2 fix.

---

## Executive summary

### Is it ready to go live?

**No — for the full owner mission.** Staging is a **credible job-listing MVP** (186 jobs, TLS, legal stub pages), but it does **not** deliver visa paywalls, reliable sourcing/scraping, production AI on DigitalOcean, or merge-quality `main`.

**Against the owner’s AI-first / visa-subscription vision:** roughly **20–30% built**, mostly as prototypes and draft PRs.

**Against a lean AU job-board launch** (browse, accounts, apply, employer post, basic legal): staging is **~60–70%** if database stability, auth hardening, and `main`/`ekip`/PR integration are fixed first.

### Rough effort remaining (technical, not calendar)

| Workstream | Scope |
|------------|--------|
| **Merge & stabilize core** | Land PR #2, then rebase/sequence PRs #5, #8, #10, #11 (heavy `api/server.py` overlap) |
| **Hosting & domain** | DigitalOcean App Platform (owner); merge `ekip` + PR #2; persistent SQLite volume **or** real Postgres driver; DNS for `openjobs.com.au` (apex still missing) |
| **Database layer** | Verify `DATABASE_URL` semantics, single DB path, schema init, backups — see [Database & DigitalOcean](#database--digitalocean-hypotheses-to-verify) |
| **Mission gap** | Visa paywall, scrapers, production Ollama, AI ops — see [Gap vs mission](#gap-vs-mission) |
| **Secrets & compliance** | Revoke leaked Telegram token, production `SECRET_KEY`/`JWT_SECRET`, SMTP, Stripe live + webhook, counsel-reviewed privacy/terms |
| **Smoke & CI** | Automated tests from PR #2; no CI on `main` today |
| **Polish** | Seed jobs, remove demo logins, monitoring, backups |

**Order of magnitude:** one focused integration pass (merge chain + env + deploy) plus external domain/legal setup — substantially more than “flip DNS and ship.”

### Domain / TLS (verified externally)

| Host | DNS | TLS |
|------|-----|-----|
| `staging.openjobs.com.au` | Resolves | **Valid** Let's Encrypt (expires 2027-01-09), HTTP/2 via Caddy |
| `openjobs.com.au` (apex) | **No A/AAAA** | Cannot connect — hard blocker for production apex |

### Live staging smoke (2026-11-29)

| Check | Result |
|-------|--------|
| Homepage | **200** — 186 jobs, 14 companies, SSR Next.js |
| Job detail `/jobs/2/devops-engineer` | **200** — per-job title/description/canonical |
| `/login`, `/register` | **200** |
| `/employer` | **307 → `/login`** (auth-gated — expected) |
| `/privacy`, `/terms`, `/cookies` | **200** — short starter legal copy |
| `/companies` | **200** |
| `/saved`, `/user` | **404** on staging (seeker dashboard routes not deployed or renamed) |
| `/visa`, `/pricing` | **404** — no visa paywall surface |
| `/robots.txt` | **200** but `Disallow: /` — blocks all crawlers |
| `/sitemap.xml` | **200** — job URLs present |
| `/api/jobs` (public) | **404** — API is internal (`API_BASE`), not exposed at edge (good) |
| Apply flow | Job pages → **“Log in to apply”** (apply not in Next yet per `web/README.md`) |
| SEO | Sitewide **`noindex, nofollow`** on homepage and job pages — correct for staging, wrong for prod |
| Performance (homepage) | TTFB ~**0.75s**, ~**256 KB** HTML (~88 KB gzipped); **16 requests** / ~112 KB transferred on hard reload; `cache-control: no-store` |
| Console (homepage) | **No JS errors**; DevTools Issues: form fields missing `id`/`name` (informational) |
| Internal links | **None broken** on homepage; all **189 sitemap URLs → 200** |
| Security headers | **Missing** HSTS, CSP, `X-Frame-Options`, `X-Content-Type-Options`, `Referrer-Policy` on `/` |

### Live staging browser QA (2026-11-29)

Follow-up pass: [Audit staging.openjobs.com.au](bc-cdbce3d8-f58e-5fc6-970a-ab3ce2157e15) (desktop + 390px mobile). Screenshots: `/opt/cursor/artifacts/desktop-home-devtools.webp`, `mobile-390-home-filters.webp`, etc.

| Area | Finding |
|------|---------|
| **Mobile nav** | **No hamburger** — “Find Jobs” / “For Employers” hidden at 390px; only Log in / Sign up in header (footer links remain) |
| **Mobile filters** | Full filter stack (~8 cards) **above** job list — long scroll before first card |
| **Mobile layout** | No horizontal overflow; Apply button wraps awkwardly on job cards |
| **Homepage SEO** | **No `rel=canonical`**; missing `og:url` and `og:image` (job pages have canonical + `og:url`) |
| **Job detail SEO** | No **JobPosting** JSON-LD |
| **Login/register meta** | Reuse generic homepage description |
| **Data freshness** | Example: job id **2** shows close date **10 Nov 2026** but still listed **29 Nov 2026** — expired jobs not filtered; stats show **“0 New This Week”** |
| **Legacy paths** | `/job.html`, `/jobs`, `.html` routes → **404** (use `/jobs/{id}/{slug}`) |

**Staging stack (inferred):** Next (`web/` on branch `ekip`) + Flask API; **not** the vanilla `templates/*.html` on `main` alone. Owner hosting: **DigitalOcean** (no App Platform spec committed in this repo).

### Smoke test on `main` (local clone, this audit)

| Check | Result |
|-------|--------|
| `GET /` | 200 |
| `GET /api/health` | 200 |
| `GET /api/jobs` | **405** (route mis-registered) |
| `POST /api/auth/login` | **500** (`no such table: users` on empty DB) |
| `jobs.db` in repo workspace | **0 bytes** (no schema seed) |

---

## Open draft PRs (requested review)

Branches: there is **no `staging` branch** on the remote. Staging-oriented work lives on feature branches, especially PR #2.

| PR | Branch | What it does | Recommendation | Conflicts / notes |
|----|--------|--------------|----------------|-------------------|
| **#1** | `cursor/cleanscape-website-8d97` | Full static SEO site for **Cleanscape Solutions** (Perth cleaning) under `cleanscape/` | **Close** (or move to another repo) | Unrelated to OpenJobs; merges cleanly but pollutes the job-board repo |
| **#2** | `cursor/staging-fixes-6077` | Fixes **blocking bugs**: correct `GET /api/jobs`, schema init (`api/db_schema.py`), auth/IDOR, employer JWT, JS fixes, removes committed bot token, closes `/api/cad/read` | **Merge first — required before launch** | Clean merge to `main`; foundation for all other PRs |
| **#4** | `cursor/openjobs-chatbot-ed65` | Chatbot API + web widget + Telegram hardening; guest ads | **Finish after #2**; optional for v1 | Overlaps `server.py`, `index.html`, `bot/*` with #2, #5, #8 — rebase on #2 |
| **#10** | `cursor/resume-prompt-injection-guards-8f9d` | `resume_safety.py`, hardened Ollama prompts, tests | **Merge before enabling AI in prod** | Touches `server.py`, `ai_matcher.py`, `semantic_matcher.py`; merge after #2 |
| **#5** | `cursor/platform-p1-p3-ed65` | CI, Dockerfile, Gunicorn, migrations, data protection APIs | **Should merge for production ops** | Large overlap with #4/#8 on `server.py` — integrate after #2 |
| **#8** | `cursor/site-production-basics-ed65` | 404, privacy/terms templates, cookie banner, GA4 hook, static assets | **Merge for public site** | Overlaps #11 legal pages; coordinate with #11 |
| **#11** | `cursor/au-ke-legal-compliance-8f9d` | AU/KE legal pages, consent at registration, export/delete account | **Merge for AU launch** (counsel review still needed) | Overlaps #8 cookie/legal; prefer one combined legal pass |
| **#16** | `cursor/security-21-checklist-ed65` | 21-point security checklist, smoke test, admin rate limits | **Merge with platform pass** | Depends on stable `server.py` from #2 |
| Others (#3, #7, #12–#15, etc.) | Various | Kenya localization, scrapers, seeker UX polish, admin, docs PDFs | **Post-launch or phased** | Not launch blockers for AU v1 |

**Merge strategy:** Merge **`ekip`** (Next frontend) + **#2** (API hardening) into `main` first, then `#10` → `#5` → `#8` + `#11` → `#16` → `#4` (optional).

Also consider opening **PR from `ekip` → `main`** — staging already depends on it.

---

## Database & DigitalOcean (hypotheses to verify)

The owner reports **database issues** on **DigitalOcean**. The repo contains **no** `.do/app.yaml`, Droplet bootstrap, or Managed Database wiring — ops config must be verified in the DO control panel. Everything below is a **hypothesis** until confirmed against live env vars and logs.

### What the code actually does (no ORM)

| Topic | Finding |
|-------|---------|
| **Engine** | **SQLite only** — `sqlite3.connect()` in `api/server.py`; **no** SQLAlchemy, Prisma, Drizzle, or `psycopg2` in `requirements.txt` |
| **“PostgreSQL migration”** | `tasks.json` marks it **complete** — **inaccurate**; PR #5 `platform_db.py` still uses **SQLite** migrations |
| **Connection config** | `DB_PATH = os.environ.get('DATABASE_URL', '../jobs.db')` — name suggests Postgres URL but code expects a **filesystem path** |
| **Split-brain paths** | `get_db()` uses `DATABASE_URL`; `upload_resume`, `_extract_skills_fast` hard-code `../jobs.db` | 
| **Schema init** | No startup migration on `main`; PR #2 adds `api/db_schema.py`; empty `jobs.db` → login 500 |
| **Pooling / SSL** | N/A for SQLite; if DO Managed Postgres was provisioned, **current code cannot use it** without a rewrite |

### DigitalOcean deploy (repo vs reality)

| In repo | On staging (observed) |
|---------|----------------------|
| `railway.toml` — Flask dev server | **Next.js** production build + Caddy |
| Single-process SQLite | API likely second component or same VM — **`API_BASE` must reach Flask** |
| No volume spec | Staging has **186 jobs** → DB exists somewhere (persistent volume or baked image) |

**Verify on DO:** App Platform components (Web = Next? API = Flask?), build commands, **mounted volume path** for `jobs.db`, env `API_BASE` / `DATABASE_URL`, internal networking, health checks.

### Likely causes of DB pain (treat as hypotheses)

| # | Hypothesis | Symptoms | Fix direction |
|---|------------|----------|---------------|
| DB-1 | `DATABASE_URL` set to `postgres://...` from DO Managed DB but app uses `sqlite3.connect(DATABASE_URL)` | Connection errors, empty app, or nonsense file named like a URL | Use **file path** on volume **or** implement Postgres (driver + schema + migrations) |
| DB-2 | `DATABASE_URL` points to volume path on API component but **Next and API use different disks** | Jobs visible until redeploy, then “lost DB”; intermittent 500s | **One shared database** + same env on API workers |
| DB-3 | Hardcoded `../jobs.db` in resume/skills code **≠** `DATABASE_URL` | Upload/match writes to a different DB than listings | Single `DB_PATH` helper used everywhere (PR #2 + refactor) |
| DB-4 | Ephemeral container filesystem without volume | Fresh deploy → empty DB / no users | DO **volume mount** + backup schedule |
| DB-5 | Schema never initialized on new volume | `no such table: users` / `jobs` | Ship `db_schema.py`; run on boot (PR #2) |
| DB-6 | Managed Postgres **trusted sources** omit App Platform egress | “Connection refused” / timeout from app only | Add app to DB firewall; use `sslmode=require` **when** using Postgres |
| DB-7 | Multiple Gunicorn/uwsgi workers + SQLite on network FS | `database is locked`, flaky writes | Redis queue writes, or move to Postgres, or single worker + WAL |
| DB-8 | `main` deployed to API while staging frontend expects **fixed** `GET /api/jobs` from `ekip` | Works on staging, breaks after “sync to main” | Merge **#2** + **`ekip`** before switching production branch |
| DB-9 | Backup/restore never tested | Owner “DB issues” after restore or migration | DO snapshots + documented restore; export cron |

### Must-fix (database) — add to launch checklist

See checklist items **42–49** below.

---

## Gap vs mission

Owner mission (paraphrased) vs **code + staging + draft PRs**.

### 1. AI-first job posting platform

| | |
|--|--|
| **Exists** | Employer post/edit/kanban in Flask + Next `/employer/*`; keyword + Ollama semantic match (`api/semantic_matcher.py`, `ai_matcher.py`); skills taxonomy; job alerts concept |
| **Partial** | AI is **optional** (Ollama localhost); employer UX on staging is Next; **apply/resume AI not wired** in Next (`web/README.md` defers apply flow) |
| **Missing** | Hosted open-weight model on DO; AI-assisted job **authoring**; ranking as default browse experience |
| **Effort** | **Medium** for MVP (keyword match only); **Large** for true AI-first (GPU/ollama cloud, PR #10, inference budget) |
| **Legal** | APPs if CVs used for automated decisions — need transparency, accuracy, human review option |

### 2. Find internal/hidden jobs (sourcing & aggregation) and publish

| | |
|--|--|
| **Exists** | `api/scraper_routes.py`, `ai_filter.py` (visa/remote heuristics); ARCHITECTURE lists LinkedIn/Indeed/Remotive; staging shows **aggregated** listings (e.g. Kogan, Deputy) |
| **Partial** | **`scrapers/` package missing** — scheduler routes dead; content likely from **manual import or offline scripts** not in repo |
| **Missing** | Reliable scheduled ingest, dedup, attribution, employer opt-out, “source” display, compliance review |
| **Effort** | **Large** (SEEK/Indeed **ToS** risk; PR #7/#12 are drafts) |
| **Legal** | **High** — scraping/third-party listings may breach site ToS, copyright in descriptions, ACL / misleading conduct if presented as employer-authorized |

### 3. Australian visa-sponsorship jobs behind paywall

| | |
|--|--|
| **Exists** | `is_visa` / `visa_required` fields; `ai_filter.py` keyword detection; Telegram `/visa`; PR #12 occupation scraper (draft) |
| **Partial** | No **`/visa` page** on staging (404); filters may exist in API but **not productized** |
| **Missing** | **Subscription/paywall**, Stripe recurring, access control on visa-tagged jobs, human verification of sponsorship claims |
| **Effort** | **Large** (payments + gating + content QA) |
| **Legal** | **ACL** — charging for “visa sponsorship” listings that are wrong is misleading conduct; need disclaimers, refund policy, accurate metadata |

### 4. Open-source/open-weight AI for CV review & skill matching

| | |
|--|--|
| **Exists** | Ollama + `gemma3:4b`; `parse_resume`, `semantic_matcher`, upload pipeline |
| **Partial** | Staging does not expose CV AI in Next apply; `ai_matcher.py` uses **hard-coded Mac path** for DB |
| **Missing** | Production Ollama (or DO GPU droplet); PR #10 injection guards; bias/fairness review |
| **Effort** | **Medium–Large** |
| **Legal** | **Privacy Act** — sensitive CV data to LLM; need consent, retention, subprocessors, PR #11 export/delete |

### 5. Run the company on AI (sourcing, moderation, support)

| | |
|--|--|
| **Exists** | PR #4 chatbot + Telegram; `ai_filter` scam/heuristic flags; email templates |
| **Partial** | Chatbot not on staging; moderation is heuristic not workflow |
| **Missing** | Human-in-the-loop moderation, audit logs, SLA, cost controls |
| **Effort** | **Large** post-MVP |
| **Legal** | Automated decisions on listings/applications may need disclosure |

### Lean MVP scope (recommended for launch)

Ship **before** visa paywall and heavy scraping:

1. **Stable DO deploy:** `ekip` Next + Flask API, **one persistent DB**, PR #2 schema + auth fixes merged to `main`.
2. **Core flows:** register/login (cookie session), search/browse, job detail, **apply with resume upload**, employer post + kanban, SMTP emails.
3. **Legal:** PR #11 pages + consent; counsel review; turn off `noindex` only on production host.
4. **Payments:** employer **job post** checkout only (not visa subscription yet).
5. **AI (phase 1):** keyword skill match + optional Ollama on a **dedicated** small GPU/VM; PR #10 before public CV upload at scale.
6. **Content:** employer-posted jobs + **licensed** feeds (partnerships), not blind scraping.

**Defer:** visa subscription paywall, SEEK scrapers, full AI ops, Telegram/chatbot, Kenya fork.

---

## Checklist

### Must fix before launch

| # | Item | Why | References |
|---|------|-----|------------|
| 1 | **`GET /api/jobs` returns 405** — `get_jobs` is bound to `@app.route('/api/auth/google', methods=['POST'])` | Homepage, search, Telegram bot, and scrapers cannot load jobs | `api/server.py` ~L896–993 (fixed in PR #2) |
| 2 | **No database schema on fresh deploy** | Login/register 500; empty `jobs.db` | No `db_schema.py` on `main`; PR #2 adds `api/db_schema.py` |
| 3 | **`_fmt_salary` used but not defined** on `main` | Job detail API crashes when salary fields present | `api/server.py` ~L982, L1003 |
| 4 | **Employer registration issues non-JWT token** (base64 JSON) | Employer dashboard auth fails after signup | `api/server.py` ~L2094–2099 (`register_employer`) |
| 5 | **Duplicate auth block in `server.py`** (~2.3k lines, duplicated helpers/routes) | Second `/api/auth/google` registration overwrites behavior; high regression risk | `api/server.py` ~L141–183 vs ~L850–896 |
| 6 | **Unauthenticated data exposure** | GDPR/APP breach risk; anyone can harvest PII | `GET /api/applications` L1222–1226; `GET /api/admin/stats` L1595+; `GET /api/crm/*` L1576+; `GET /api/dashboard/seeker?user_id=` L1919+; `GET/POST/DELETE /api/saved_jobs` L1989+; `GET /api/recommendations?user_id=` L1857+ |
| 7 | **`POST /api/cad/read` — arbitrary server file read** | Critical path traversal / LFI | `api/server.py` L1794–1822 |
| 8 | **Telegram bot token committed in repo** | Active secret in git; must revoke in BotFather | `bot/bot_config.py` L3 (PR #2 removes it) |
| 9 | **Default JWT/Flask secrets** when env unset | Forgeable sessions in any misconfigured deploy | `api/server.py` L31–35, L66 |
| 10 | **Google Sign-In placeholder client ID**; `audience` check not enforced | OAuth broken or insecure | `templates/login.html`, `templates/register.html`; `api/server.py` L308–309 |
| 11 | **No privacy/terms/cookie pages on `main`** (JSON stub only) | Australian Privacy Act / APPs; ACL advertising law | `api/server.py` L1773–1779; missing `templates/privacy.html` (PRs #8, #11) |
| 12 | **SMTP not configured by default** — registration confirm emails fail; `email_confirmed` gate blocks login | Users cannot complete signup in “real” mode | `email_notifier.py` L28–31; `api/server.py` login flow |
| 13 | **Stripe checkout without webhook** — paid jobs never activate | Revenue and featured posts broken | `api/server.py` L1474–1518; `payment.py` (stub webhook) |
| 14 | **Production start command runs Flask dev server** | Not production-safe (single worker, no graceful reload) | `railway.toml` L3, `run.sh` |
| 15 | **SQLite on container disk** — no migrations/backups on `main` | Data loss on redeploy | `api/server.py` L71; PR #5 adds migrations |
| 16 | **Domain `openjobs.com.au` — no DNS / no TLS** | Site unreachable | External check this audit |
| 17 | **Readme documents test passwords and demo accounts in UI** | Trivial account takeover if seeded in prod | `README.md` L95–109; `templates/login.html` L200–281; `templates/employer.html` L156 |
| 18 | **Resume text sent to Ollama without hardening on `main`** | Prompt injection can poison skills DB and rankings | `ai_matcher.py` L77+; PR #10 |
| 42 | **`DATABASE_URL` misused as Postgres URL** (hypothesis DB-1) | sqlite3 cannot speak Postgres; silent failures | `api/server.py` L71; DO env |
| 43 | **Hardcoded `jobs.db` paths ignore `DATABASE_URL`** (DB-3) | Resume/skills write different file than API reads | `api/server.py` L120, L669, L829 |
| 44 | **No schema init on fresh volume** (DB-5) | `no such table` after deploy | PR #2 `api/db_schema.py` |
| 45 | **SQLite on ephemeral DO disk** (DB-4) | Data loss on redeploy — matches owner “DB issues” | DO volume + backup |
| 46 | **`main` ≠ staging (`ekip`)** (DB-8) | Regressions when aligning branches | Merge `ekip` + #2 |
| 47 | **No DO App spec in repo** | Undocumented deploy, mystery env | Add `.do/app.yaml` or `DEPLOY.md` |
| 48 | **Staging `noindex` + robots Disallow: /** | Invisible to Google if copied to prod | Staging `robots.txt`; Next metadata |
| 49 | **Apply flow not in Next staging** | Cannot complete seeker loop on live site | `web/README.md`; job → login only |
| 56 | **Expired jobs still listed** | Misleading listings; poor trust | Staging job id 2 close date passed |
| 57 | **No security headers on staging** | Clickjacking, MIME sniffing risk | HSTS/CSP/X-Frame-Options before prod |

### Should fix soon (first weeks live)

| # | Item | Why | References |
|---|------|-----|------------|
| 19 | **No CI/CD on `main`** | Regressions like #1 will recur | Missing `.github/workflows/` (PR #5) |
| 20 | **`ai_matcher.py` hard-coded developer DB path** | AI features fail outside one machine | `ai_matcher.py` L20 |
| 21 | **Payment currency mismatch** — README AUD 99/199; `payment.py` USD stubs | Confusing pricing | `payment.py` L14–16 vs README; server uses AUD cents L1484 |
| 22 | **`APP_URL` / email branding still “JobSeek”** | Wrong links in transactional email | `email_notifier.py` L13–14, L75 |
| 23 | **OG/Twitter URLs use `openjobs.example.com`** | Broken social previews | `templates/index.html` L108 |
| 24 | **Ollama assumed on localhost** — not viable on typical PaaS | AI features silently fail or hang | `api/server.py` L69; Railway has no Ollama sidecar |
| 25 | **Rate limiting uses in-memory store** without `REDIS_URL` | Limits ineffective across multiple workers | `api/server.py` L40–47 |
| 26 | **KYC document upload** — verify virus scan, storage encryption, retention policy | Sensitive ID docs | `api/server.py` KYC routes ~L2272+ |
| 27 | **Admin HTML served without server-side gate** | UI exposes admin surface | `templates/admin.html`; `/admin` route L1769 |
| 28 | **Chatbot + anonymous `/api/ai/ollama/chat`** | Abuse/cost if exposed | PR #4; `api/server.py` L1543+ |
| 29 | **`tasks.json` marks many features “complete” inaccurately** | Misleading project status | `tasks.json` |
| 30 | **Scraper package missing** | Dead code paths | `api/scraper_routes.py` (per PR #2 notes) |
| 31 | **APP 11 access/correction** — export/delete account APIs only in draft PRs | OAIC expectations for candidate data | PR #11 `GET /api/account/export`, `DELETE /api/account` |
| 32 | **Notifiable Data Breach (NDB) process** | Legal requirement when storing PII | Document in PR #11; ops runbook still needed |
| 50 | **Staging privacy/terms are starter copy** | Not APP-complete (no AI, retention, OAIC rights detail) | `/privacy` on staging — expand via PR #11 |
| 51 | **Homepage lists full scraped descriptions** | Page weight ~256KB; poor LCP | Staging job cards; trim in API/Next |
| 52 | **`/saved` and seeker dashboard 404 on staging** | Logged-in UX incomplete | `ekip` routes `/saved` vs deploy gap |
| 53 | **SQLite “locked” under concurrency** (DB-7) | Flaky apply/save under load | Postgres or single worker |
| 54 | **Mission: visa paywall** | No product surface | Defer or build subscription slice |
| 55 | **Mission: scrapers** | Legal + engineering risk | Partner feeds first |
| 58 | **Homepage missing canonical / og:image** | Weaker sharing and SEO on prod cutover | Staging `/` meta |
| 59 | **JobPosting structured data** | Google Jobs eligibility | `/jobs/[id]` pages |
| 60 | **Mobile header nav hidden** | Employers/seekers can’t reach key routes | `web` Header CSS; add drawer |
| 61 | **SSR embeds all jobs in HTML** | 256KB+ pages as catalog grows | Pagination-only SSR or truncate summaries |
| 62 | **Filter form a11y** | Missing id/name on fields | DevTools Issues panel |

### Nice to have

| # | Item | Why | References |
|---|------|-----|------------|
| 33 | SEEK-level search, Kenya localization (PR #3) | AU launch does not require Kenya fork | PR #3 |
| 34 | Visa occupation scrapers, teaching scrapers (PR #7, #12) | Content acquisition, not MVP | PR #7, #12 |
| 35 | Chatbot widget & guest ads (PR #4) | Conversion helper | PR #4 |
| 36 | Site polish 20-item UX (PR #13) | UX quality | PR #13 |
| 37 | Admin panel ops (PR #15) | Internal tooling | PR #15 |
| 38 | Telegram bot in production | Optional channel | `bot/telegram_bot.py` |
| 39 | PostgreSQL migration (claimed complete in `tasks.json`) | Scale / concurrency | PR #5 `platform_db.py` |
| 40 | CAD (`ezdxf`) feature surface | Unrelated to job board; expands attack surface | `api/server.py` CAD routes, `templates/cad.html` |
| 41 | Project PDFs / six-document packs (PR #6, #9) | Documentation only | PR #6, #9 |

---

## 1. Blockers — core flows

| Flow | Status on `main` | Notes |
|------|------------------|-------|
| **Job search/listing** | **Broken** | `GET /api/jobs` → 405 |
| **Job detail** | **Broken with salary** | `_fmt_salary` NameError |
| **Seeker register/login** | **Broken on fresh DB** | No tables; email confirm blocks login if SMTP on |
| **Employer register/login** | **Broken** | Non-JWT token from `register_employer` |
| **Apply to job** | **Partial** | `POST` routes exist and use JWT, but no jobs/users without DB seed |
| **Employer post job / kanban** | **Partial** | APIs exist; payments incomplete |
| **Payments** | **Not end-to-end** | Checkout may call Stripe if keyed; no webhook; demo 503 otherwise |
| **Email notifications** | **Disabled** | `is_configured()` false without SMTP env |
| **AI matching / resume** | **Risky** | Works only with local Ollama + existing DB; injection not mitigated |

---

## 2. Security

| Area | Finding |
|------|---------|
| **Auth** | JWT implemented but employer signup broken; IDOR on user-scoped routes; admin stats public |
| **Secrets in repo** | Live-format Telegram token in `bot/bot_config.py` |
| **Input validation** | Resume upload has extension, size, magic-byte checks (`api/server.py` upload handler) — good baseline |
| **CV upload storage** | File deleted after text extract; only text stored — OK; KYC uploads need review |
| **Prompt injection** | Resume text embedded in Ollama prompts on `main`; PR #10 mitigates |
| **Rate limiting** | Flask-Limiter present; Redis optional |
| **OWASP** | Unauthenticated admin/CRM/application enumeration; arbitrary file read via CAD endpoint; CORS locked to `ALLOWED_ORIGINS` when set |

---

## 3. Deployment and infrastructure

| Area | Finding |
|------|---------|
| **Hosting (owner)** | **DigitalOcean** — staging live with Caddy + Next.js; repo still documents **Railway** (`railway.toml`) only |
| **Staging** | `staging.openjobs.com.au` — valid TLS; Next 15; Flask API via `API_BASE` (server-side) |
| **Production apex** | `openjobs.com.au` — **no DNS** yet |
| **Migrations** | None on `main`; PR #5 adds SQLite migrations (not Postgres) |
| **Backups** | No documented DB backup in repo — **verify DO snapshots** |
| **Monitoring/logging** | Print statements; no APM |
| **Health** | Flask `/api/health` not exposed on staging edge; add DB-aware health on API component |
| **Error handling** | Next `not-found.tsx` on `ekip`; Flask 404 stub on `main` |

**Required env vars (minimum production):**

`SECRET_KEY`, `JWT_SECRET`, `APP_URL`, `ALLOWED_ORIGINS`, `DATABASE_URL` (or persistent volume path), `SMTP_*`, `FROM_EMAIL`, Stripe keys + `STRIPE_WEBHOOK_SECRET`, `GOOGLE_CLIENT_ID` (if OAuth), `REDIS_URL` (recommended), remove all demo seeds.

---

## 4. Legal / compliance (Australia)

| Requirement | Status on `main` |
|-------------|------------------|
| Privacy Policy (APPs) | **Missing** — route returns `{"privacy": true}` |
| Terms of Service | **Missing** |
| Cookie consent / analytics opt-in | **Missing** |
| Collection notice at registration | **Partial** — no terms checkbox on `main` |
| Access/correction (APP 12/13) | **Missing** on `main` — in PR #11 |
| Cross-border disclosure (APP 8) if using US hosts/Stripe/SendGrid | **Not documented** |
| NDB scheme readiness | **Not documented** |
| Store candidate resumes/PII | **Yes** — needs retention schedule & security measures |

**Action:** Merge PR #11 (or #8), then **Australian legal review** before collecting real applicant data.

---

## 5. SEO, performance, accessibility, mobile

| Area | `main` (Flask templates) | **Staging (Next `ekip`)** |
|------|--------------------------|---------------------------|
| **SEO** | Sitemap helpers in Flask; placeholder OG URL | Per-job title/description/canonical **good**; sitewide **`noindex`** + `robots Disallow: /` |
| **Performance** | Monolithic `index.html` | TTFB ~0.75s; **~256KB** homepage HTML |
| **Accessibility** | Partial ARIA on legacy templates | Skip link, semantic header/nav, `aria-label` on filters |
| **Mobile** | Hamburger in `index.html` | **No mobile nav** on staging — main links hidden at 390px (browser QA) |

---

## 6. Recommended launch sequence

1. **Revoke** Telegram token in BotFather; rotate if ever deployed.
2. **Merge PR #2** to `main`; run PR #2’s E2E test suite.
3. **Rebase and merge** #10 (AI), #5 (CI/Gunicorn/migrations), #8 + #11 (legal/cookies).
4. **Provision** persistent database, Redis, SMTP, Stripe (test → live), secrets in host env only.
5. **Register DNS** for `openjobs.com.au` → hosting; verify TLS.
6. **Deploy** with Gunicorn (from PR #5), not `python server.py`.
7. **Seed** production data; **remove** demo logins from templates/README.
8. **Manual QA:** register seeker → upload CV → search → apply → employer pipeline → payment (test mode).
9. **Counsel sign-off** on privacy/terms; publish cookie policy.
10. Optional: #4 chatbot, scrapers, Telegram.

---

## Appendix: Branch inventory

| Branch | Role |
|--------|------|
| **`main`** | Default; **broken API** for fresh deploy |
| **`ekip`** | **Staging frontend** (`web/` Next.js) + partial `server.py` fixes (`GET /api/jobs`, `_fmt_salary`, Redis defaults) |
| **`cursor/staging-fixes-6077`** | PR #2 — fuller API/schema/auth fixes (not merged) |
| Other `cursor/*` | Draft PRs — see table above |

Live staging likely tracks **`ekip`** (or similar), not raw `main`.

---

*This document is an audit only; it does not change application code on `main` except by adding this file.*