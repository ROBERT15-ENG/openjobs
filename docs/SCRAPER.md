# Visa sponsorship careers scraper

Employer **careers pages only** — no job boards, aggregators, recruiters, or government listings. Default mode is a **dry run**: writes review files only, no database inserts.

Built on top of PR **#28** (`apply_url`, shared job categories, public location display).

## Compliance (published fields)

OpenJobs does **not** republish full employer ad text. Each listing stores:

| Field | Notes |
|-------|--------|
| Title | As stated on the careers site |
| Location | City / state / country only (no street, PO box, postcode) |
| Close date | From the employer listing when available |
| Summary | **2–4 sentences written by OpenJobs** (factual, not copied ad prose) |
| Key facts | Work type and arrangement **as stated**, salary if stated, ~1 sentence sponsorship quote |
| Likelihood | `Sponsorship likelihood: N/100` (Robert-approved rubric) |
| Disclaimers | Affiliation + sponsorship likelihood disclaimers |
| Apply line | `Apply on the employer site: <URL>` |

Emails, phone numbers, and recruiter/contact names are stripped from all published text. **No employer logos.**

## Setup

```bash
cd /path/to/openjobs
pip install -r requirements.txt
```

Optional environment variables:

| Variable | Purpose |
|----------|---------|
| `SCRAPER_OUTPUT_DIR` | Output folder (default: `./scraper_output`) |
| `SCRAPER_EMPLOYERS_CONFIG` | Path to employers YAML |
| `SCRAPER_DENYLIST` | Takedown denylist YAML |
| `SCRAPER_PER_EMPLOYER_LIMIT` | Max raw jobs per employer per run (default: 30) |
| `DATABASE_URL` | SQLite path for dedupe / reconcile / `--import` |

## Run (dry run)

```bash
python3 scraper/scripts/run_scraper.py
```

Outputs:

- `scraper_output/batch-YYYYMMDD-import.json`
- `scraper_output/batch-YYYYMMDD-review.csv`

When `jobs.db` exists, each run also **reconciles** prior scraper imports (denylist, close date, unreachable URLs).

## Approve and import

After human review, import **only** the approved JSON:

```bash
python3 scraper/scripts/run_scraper.py --import scraper_output/batch-YYYYMMDD-import.json
```

Jobs are owned by **OpenJobs Imports** (`imports@openjobs.com.au`). `expires_at` uses the listing **close date** when known (not a blind 30-day default). `work_type` / `work_arrangement` are left empty when not stated in the ad.

## Configuration

### `scraper/config/employers.yaml`

- `tos_allows_automation`: `true` (default), `blocked`, or `high_risk` — scrape skipped unless `permission: written`
- **Blocked by policy:** `unimelb`, `ramsay` (`tos_allows_automation: blocked`)
- **High risk / blocked:** `estia` (`high_risk` until written permission)
- Adapters: `workday`, `json_ld_html`, `generic_html`, `smartrecruiters` (public API `https://api.smartrecruiters.com/v1/companies/<id>/postings`)
- Workday: `workday_tenant`, `workday_site` (USyd: `USYD_EXTERNAL_CAREER_SITE`)

### `scraper/config/denylist.yaml`

Honoured on **every** scrape and reconcile:

```yaml
employers:
  - unimelb
  - ramsay
urls:
  - https://employer.example/careers/job/123
```

## Takedown (2 business days)

1. Employer or counsel emails a takedown to the OpenJobs operator with URL and/or employer `id`.
2. Add the `id` or `apply_url` to `denylist.yaml` within **2 business days**.
3. Push/config deploy on the droplet (no cron required for denylist — next dry run or reconcile unpublishes).
4. Reconcile sets `is_active = 0` for denied URLs, listings past close date, or confirmed 404/410 on the employer apply URL.

## Behaviour

- **robots.txt** — if it cannot be read, the host is treated as **CLOSED** (entire host skipped; fail closed)
- **User-Agent:** `OpenJobsVisaScraper/1.0 (+https://openjobs.com.au; contact=scraper@openjobs.com.au)`
- ~**2s** minimum interval between requests per host
- Visa rubric: 90 / 75 / 60 / 40 / 20; explicit no-sponsorship excluded
- Dedupe by `apply_url` or `title+company`
- Caps: **100** jobs/run, **20** per industry — never pads

## Proposed cron (not enabled — Robert approves separately)

```cron
15 4 * * * cd /home/deploy/openjobs && /home/deploy/openjobs/.venv/bin/python3 scraper/scripts/run_scraper.py >> /var/log/openjobs/scraper.log 2>&1
```

Import remains manual.

## Tests (offline)

```bash
python3 -m unittest tests/test_scraper.py
```

## Adding an employer

1. Confirm official careers site (not a job board).
2. Record `tos_allows_automation` after ToS review (`permission: written` if required).
3. Choose adapter; for SmartRecruiters set `smartrecruiters_company_id`.
4. Dry-run with `--employers your_id` and review CSV/JSON (summary must not copy ad body).
5. Manual `--import` after approval.