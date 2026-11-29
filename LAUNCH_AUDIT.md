# OpenJobs (openjobs.com.au) — Pre-Launch Readiness Audit

**Audit date:** 2026-11-29  
**Repository:** `ROBERT15-ENG/openjobs` (default branch `main`)  
**Auditor scope:** `main` plus open draft PR branches (no “staging” branch exists; closest is `cursor/staging-fixes-6077` as PR #2).

---

## Executive summary

### Is it ready to go live?

**No.** The default branch is a **broken staging snapshot**, not a shippable product. A fresh deploy cannot list jobs, create accounts, or authenticate employers. Legal pages, cookie consent, production TLS, and email are not in place. Sixteen draft PRs contain most of the remediation work, but **none are merged to `main`**.

### Rough effort remaining (technical, not calendar)

| Workstream | Scope |
|------------|--------|
| **Merge & stabilize core** | Land PR #2, then rebase/sequence PRs #5, #8, #10, #11 (heavy `api/server.py` overlap) |
| **Hosting & domain** | DNS for `openjobs.com.au`, TLS cert, Railway/host env vars, Gunicorn not dev `server.py`, persistent DB (not ephemeral SQLite) |
| **Secrets & compliance** | Revoke leaked Telegram token, production `SECRET_KEY`/`JWT_SECRET`, SMTP, Stripe live + webhook, counsel-reviewed privacy/terms |
| **Smoke & CI** | Automated tests from PR #2; no CI on `main` today |
| **Polish** | Seed jobs, remove demo logins, monitoring, backups |

**Order of magnitude:** one focused integration pass (merge chain + env + deploy) plus external domain/legal setup — substantially more than “flip DNS and ship.”

### Domain / TLS (verified externally)

- `openjobs.com.au` has **no DNS A/AAAA records** (`dig` returned empty; TLS handshake fails with “No address associated with hostname”).
- This is expected pre-launch but is a **hard blocker** for public go-live.

### Smoke test on `main` (this audit)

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

**Merge strategy:** `#2` → `#10` (if AI on) → `#5` → `#8` + `#11` (squash legal) → `#16` → `#4` (optional).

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
| **Hosting** | `railway.toml` / `railway.json` present; build installs requirements; **start = `python3 server.py`** |
| **Domain/SSL** | No DNS for `openjobs.com.au`; configure registrar → Railway/custom host → ACME |
| **Migrations** | None on `main`; PR #5 adds SQL migrations + script |
| **Backups** | No documented SQLite/DB backup; ephemeral disk on PaaS |
| **Monitoring/logging** | Print statements; no structured logging or APM on `main` |
| **Health** | `/api/health` exists (shallow — does not check DB or SMTP) |
| **Error handling** | No custom 404 on `main` (PR #8) |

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

| Area | Finding |
|------|---------|
| **SEO** | Sitemaps/robots routes exist (`robots_txt.py`, `sitemap_generator.py`, `seo_middleware.py`); placeholder OG URL |
| **Performance** | Large monolithic `index.html`; no CDN config on `main`; Google Fonts render-blocking |
| **Accessibility** | Some `aria-*` on modals/nav (`templates/index.html`); not audited to WCAG 2.1 AA |
| **Mobile** | Viewport meta present; hamburger present; full mobile QA not evidenced |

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

Remote feature branches include `cursor/staging-fixes-6077`, `cursor/openjobs-chatbot-ed65`, `cursor/resume-prompt-injection-guards-8f9d`, `cursor/platform-p1-p3-ed65`, `cursor/site-production-basics-ed65`, `cursor/au-ke-legal-compliance-8f9d`, and others. No branch named `staging`.

---

*This document is an audit only; it does not change application code on `main` except by adding this file.*