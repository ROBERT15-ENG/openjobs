# OpenJobs — Australia & Kenya privacy/compliance gap analysis

**Status:** Engineering draft for pre-launch · **Not legal advice** · **Branch:** `cursor/au-ke-compliance-8b52` (from `cursor/launch-integration-9a31` / PR #18)  
**Audit context:** [LAUNCH_AUDIT.md](https://github.com/ROBERT15-ENG/openjobs/blob/cursor/launch-audit-7fe5/LAUNCH_AUDIT.md)  
**Last reviewed in code:** 2026-11-29  

### Official sources

| Jurisdiction | Instrument | URL |
|--------------|------------|-----|
| Australia | *Privacy Act 1988* (Cth) | https://www.legislation.gov.au/Series/C2004A03712 |
| Australia | Australian Privacy Principles (Schedule 1) | https://www.legislation.gov.au/C2004Q0003/latest/text/sch1 |
| Australia | OAIC APP guidelines | https://www.oaic.gov.au/privacy/australian-privacy-principles |
| Australia | Notifiable Data Breaches scheme | https://www.oaic.gov.au/privacy/notifiable-data-breaches |
| Australia | APP 1.7–1.9 automated decision transparency (from 10 Dec 2026) | https://www.oaic.gov.au/privacy/australian-privacy-principles/australian-privacy-principles-guidelines/chapter-1-app-1-open-and-transparent-management-of-personal-information |
| Kenya | *Data Protection Act, 2019* (No. 24 of 2019) | https://kenyalaw.org/kl/fileadmin/pdfdownloads/Acts/2019/TheDataProtectionAct__No24of2019.pdf |
| Kenya | Registration Regulations, 2021 | https://www.odpc.go.ke/wp-content/uploads/2024/03/THE-DATA-PROTECTION-REGISTRATION-OF-DATA-CONTROLLERS-AND-DATA-PROCESSORS-REGULATIONS-2021.pdf |
| Kenya | ODPC FAQs (registration fees) | https://www.odpc.go.ke/faqs/ |

### Personal data inventory (from code review)

| Data category | Where collected | Storage | Third parties / AI |
|---------------|-----------------|--------|-------------------|
| Name, email, password hash, role, company | `POST /api/auth/register`, `register-employer`, Google OAuth | SQLite `users` — `api/db_schema.py`, `api/server.py` | Google (OAuth token verify) |
| Consent timestamps | Registration body `terms_accepted`, `marketing_consent` | `users.terms_*`, `marketing_consent*` | — |
| Resume/CV text, skills, KYC hints (DOB, nationality, address regex) | `POST /api/resume/upload` | `users.resume_text`, `users.skills`, KYC columns; file deleted after extract — `api/server.py` ~604–728 | **Ollama** localhost (`OLLAMA_URL`) — `ai_matcher.py`, `semantic_matcher.py` |
| Applications, cover letter, ATS score | `POST /api/applications` | `applications` table | Employers (dashboard) |
| KYC ID documents | `POST /api/kyc/document` | `kyc_uploads/`, `kyc_documents` | — |
| Session JWT | Login / Next session | httpOnly `oj_session` cookie — `web/src/lib/session.ts` | — |
| Email content | Confirm/reset/alerts | SMTP (SendGrid example in `.env.example`) | SendGrid or other SMTP |
| Payments | Stripe checkout | Stripe session metadata only | **Stripe** (US/other regions) |
| Technical | Rate limiter, prints | Memory/Redis, stdout | DigitalOcean Sydney droplet |
| AI usage counters | Optional | `ai_usage` table | — |

**Hosting:** Single DO droplet, Sydney — Kenyan data is stored **outside Kenya** (cross-border transfer).

---

## A. Kenya — Data Protection Act 2019 & 2021 Regulations

| # | Requirement | Current state (file refs) | Gap | Fix | Priority | Owner |
|---|-------------|-------------------------|-----|-----|----------|-------|
| K1 | Register as data controller (and processor if applicable) with ODPC | No registration in repo; operator must self-assess tier | **Not registered** — mandatory if turnover ≥ KSh 5M **or** ≥10 employees ([ODPC FAQ](https://www.odpc.go.ke/faqs/)) | File Form DPR1 via https://odpc.go.ke/ ; pay fee (micro/small **KSh 4,000** / 2yr, renew **KSh 2,000** — same FAQ) | **Must-before-launch** (if not exempt) | Business / admin |
| K2 | Lawful basis & explicit consent for non-essential processing | Terms/privacy checkbox at register — `web/src/components/RegisterForm.tsx`, `templates/register.html`; marketing opt-in optional | Google **new** users now require `terms_accepted` — `api/server.py`; legacy users without consent records | Lawyer to map contract vs consent per purpose; backfill consent prompt on next login for legacy users | Should | Code + legal |
| K3 | Data subject rights (access, rectification, erasure, objection) | `GET /api/account/export`, `DELETE /api/account` — `api/server.py`; UI `web/src/app/settings/privacy/page.tsx` | No dedicated “rectification” API beyond profile PATCH; employer-held copies not auto-deleted | Document employer responsibilities in terms; add profile correction UX | Should | Code + legal |
| K4 | Cross-border transfer (Kenya → Australia storage) | Disclosed in draft privacy — `templates/privacy.html`, `web/src/app/privacy/page.tsx` | No ODPC transfer approval / adequacy documentation in repo | DPIA + transfer mechanism (standard clauses / consent) with counsel | **Must-before-launch** for KE users | Business + legal |
| K5 | Breach notification (72h to ODPC where applicable) | Policy clause only — `templates/privacy.html` §10 | **No runbook**, no incident contacts, no logging/audit trail | Write `docs/INCIDENT_RESPONSE.md`; assign DPO/contact; test backup restore | **Must-before-launch** | Business / admin |
| K6 | DPIA for automated decision-making / profiling | AI matching described — privacy §4; resume → Ollama — `ai_matcher.py` | **No formal DPIA**; extracts sensitive hints (DOB/nationality) from CV without separate consent | Complete DPIA template; separate consent for sensitive categories; limit auto-KYC extraction | **Must-before-launch** (KE profiling) | Business + legal |
| K7 | Sensitive personal data (health, biometrics, ID docs) | KYC upload + regex extraction from CV — `api/server.py` | ID files on disk under `kyc_uploads/` without documented encryption at rest | Encrypt volume or object storage; retention + access log; AV scan | Should | Code + ops |
| K8 | Privacy policy & notice at collection | Draft pages — `templates/*.html`, Next `/privacy` | Marked draft; Kenya-specific entity address placeholder `legal_config.py` | Counsel sign-off; publish real entity/KE representative | **Must-before-launch** | Legal |
| K9 | Registration exemption (under KSh 5M & &lt;10 staff) | Unknown turnover | If exempt, still must comply with Act Parts IV & VI — Regulations reg 13(3) | Owner documents employee count & turnover; register if above threshold | Must (assessment) | Business |
| K10 | Processor agreements (SMTP, Stripe, Google, DO) | Mentioned generically in privacy | **No DPA register** in repo | Maintain subprocessor list; sign DPAs | Should | Business |

---

## B. Australia — Privacy Act 1988 & APPs

| # | Requirement | Current state | Gap | Fix | Priority | Owner |
|---|-------------|---------------|-----|-----|----------|-------|
| A1 | APP 1 — privacy policy (open & transparent) | Draft `templates/privacy.html` + Next mirror | Incomplete entity details; draft banner | Lawyer review; set `LEGAL_*` env — `.env.example` | **Must-before-launch** | Legal |
| A2 | APP 5 — collection notice | Register links to terms/privacy; resume upload now requires `ai_matching_consent` form field — `api/server.py` | Next **apply/resume UI** not wired on staging (per LAUNCH_AUDIT) | Wire upload UI with AI notice when apply ships | **Must-before-launch** | Code |
| A3 | APP 8 — cross-border disclosure | Policy mentions overseas subprocessors (Stripe, SMTP, DO) | No “reasonable steps” appendix; US Stripe | Document subprocessors + APP 8 statement; consider AU-region email where cheap | Should | Legal + ops |
| A4 | APP 11 — security | Passwords hashed (`werkzeug`) — `api/server.py`; upload magic-byte checks; JWT; rate limits | SQLite on single droplet; no field-level encryption; KYC on local disk | TLS (Caddy), firewall, backups (`scripts/backup_sqlite.sh`); secrets in env only | Should | Ops |
| A5 | APP 12/13 — access & correction | Export/delete APIs + settings page (this PR) | Export includes `password_hash` (necessary for integrity check — consider redacting) | Redact hash on export; add correction workflow | Should | Code |
| A6 | Notifiable Data Breaches (Part IIIC) | Policy §10 | No assessment template / 30-day OAIC process | Align incident runbook with [OAIC NDB](https://www.oaic.gov.au/privacy/notifiable-data-breaches) | **Must-before-launch** | Business |
| A7 | Small business exemption (turnover ≤ A$3m) | Unknown | If exempt, NDB may not apply but **best practice** to opt into compliance for trust | Owner confirms turnover; consider voluntary compliance statement | Must (assessment) | Business |
| A8 | APP 1.7–1.9 ADM transparency (from **10 Dec 2026**) | Privacy §4 covers AI matching | Must list PI kinds, decision types, human oversight — [OAIC guidance](https://www.oaic.gov.au/privacy/australian-privacy-principles/australian-privacy-principles-guidelines/chapter-1-app-1-open-and-transparent-management-of-personal-information) | Expand privacy §4 before deadline; log when Ollama used | Should (deadline Dec 2026) | Legal + code |
| A9 | Spam Act / marketing | Optional marketing checkbox; no bulk sender ID | Commercial emails need unsubscribe + sender ID | Use `List-Unsubscribe`; honour `PATCH /api/account/privacy` | Should | Code |
| A10 | Cookies / analytics | Banner — `web/src/components/CookieConsent.tsx`, `public/cookie-consent.js` | GA4 not gated in code if added later | Load analytics only after `analytics: true` in consent object | Should | Code |

---

## C. AI CV screening & transparency

| Item | State | Gap | Fix | Priority |
|------|-------|-----|-----|----------|
| User notice before AI on CV | API requires `ai_matching_consent` on upload | UI must send flag | Add checkbox on resume upload forms | Must |
| Prompt injection | Resume in prompts — `ai_matcher.py` L77+ | PR #10 guards not merged | Merge `cursor/resume-prompt-injection-guards-8f9d` before scale | Must |
| Human review | Stated in policy | Employers can rely on ATS score — `applications.ats_score` | UI label “advisory only” in employer kanban | Should |
| Local vs cloud AI | Ollama on same droplet (no egress) | If cloud LLM added, new transfer & DPIA | Keep Ollama local for MVP | Ops |
| Retention of CV text | Policy: 24mo applications; CV cleanup script | `scripts/cleanup_inactive_cv.py` not cron’d | Cron weekly on droplet | Should |

---

## D. Code changes in this PR (low-risk)

| Change | Files |
|--------|-------|
| Consent at registration (API enforced) | `api/server.py`, `api/db_schema.py`, Next register forms |
| AI matching consent on CV upload | `api/server.py` (`ai_matching_consent`) |
| Data export / delete / marketing prefs | `api/server.py`, `legal_compliance.py`, Next `settings/privacy`, `/api/account/*` |
| Draft legal pages (Flask + Next) | `templates/privacy.html`, `terms.html`, `cookies.html`, `web/src/app/*/page.tsx` |
| Cookie banner | `CookieConsent.tsx`, `public/cookie-consent.js` |
| CV retention helper | `scripts/cleanup_inactive_cv.py` |
| Tests | `tests/test_legal_compliance.py`, `tests/test_api_smoke.py` |

---

## E. Admin checklist for owner (with fees)

1. **Confirm AU small-business status** (turnover vs A$3m) and **KE registration obligation** (turnover vs KSh 5M **and** employee count vs 10) — [ODPC FAQs](https://www.odpc.go.ke/faqs/).
2. **ODPC registration** (if required): online portal, fee likely **KSh 4,000** (micro/small) for 24 months; renewal **KSh 2,000** (same source).
3. **Engage AU + KE counsel** to approve draft policies (`templates/`, Next legal pages) and DPIA for AI + Kenya→Australia transfer.
4. **Appoint privacy contact** — set `LEGAL_PRIVACY_EMAIL`, `LEGAL_ENTITY_*` on droplet.
5. **NDB / breach runbook** — 72h ODPC, “serious harm” OAIC; template email + OAIC form links.
6. **Subprocessors** — Stripe DPA, SendGrid, Google OAuth, DigitalOcean — store URLs in internal register.
7. **Schedule** `scripts/backup_sqlite.sh` and `scripts/cleanup_inactive_cv.py` after legal confirms retention periods.
8. **Production secrets** — rotate JWT/SECRET; no demo accounts (LAUNCH_AUDIT #17).

---

## F. Kenya fork note

LAUNCH_AUDIT mentions a Kenya fork/localization PR #3 — **not required for AU v1**, but if Kenya is in scope at launch, cross-border (K4) and ODPC registration (K1) are **blocking** alongside AU APP obligations for any AU users.

---

*This document is an engineering assessment only. It does not constitute legal advice.*