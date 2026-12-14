# Visa sponsorship careers scraper

Employer **careers pages only** — no job boards, aggregators, recruiters, or government listings. Default mode is a **dry run**: writes review files only, no database inserts.

Rebased onto **`main`** (standalone PR; does not depend on PR #28). Import adds `apply_url` to SQLite when missing.

## Compliance (published fields)

OpenJobs does **not** republish full employer ad text. Each listing stores:

| Field | Notes |
|-------|--------|
| Title | As stated on the careers site |
| Location | City / state / country only (no street, PO box, postcode) |
| Close date | From the employer listing when available |
| Summary | **2–4 sentences written by OpenJobs** (factual, not copied ad prose) |
| Key facts | Work type and arrangement **as stated**, salary if stated, ~1 sentence sponsorship quote |
| Sponsorship label | Plain-words line from the Robert-approved rubric (e.g. `Sponsorship: Sponsorship offered to eligible candidates`) — no percentages or `/100` scores |
| Disclaimers | Affiliation + sponsorship label disclaimers |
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
| `DATABASE_URL` | SQLite path for dedupe / reconcile / import |

## Run (dry run — default)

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

## Daily staging cron (`--auto-import`)

For an automated staging run (scrape + import in one step):

```bash
python3 scraper/scripts/run_scraper.py --auto-import
```

Suggested crontab on the staging droplet (**08:00 Australia/Perth** daily):

```cron
CRON_TZ=Australia/Perth
0 8 * * * cd /home/deploy/openjobs && /home/deploy/openjobs/.venv/bin/python3 scraper/scripts/run_scraper.py --auto-import >> /var/log/openjobs/scraper.log 2>&1
```

Without `--auto-import` or `--import`, runs remain dry-run only (safe default).

Jobs are owned by **OpenJobs Imports** (`imports@openjobs.com.au`). `expires_at` uses the listing **close date** when known (not a blind 30-day default). `work_type` / `work_arrangement` are left empty when not stated in the ad.

## Configuration

### `scraper/config/employers.yaml`

- `tos_allows_automation`: `true` (default), `blocked`, or `high_risk` — scrape skipped unless `permission: written`
- **Blocked by policy:** `unimelb`, `ramsay` (`tos_allows_automation: blocked`)
- **High risk / blocked:** `estia` (`high_risk` until written permission)
- Adapters: `workday`, `json_ld_html`, `generic_html`, `smartrecruiters`
- Workday: `workday_tenant`, `workday_site` (USyd: `USYD_EXTERNAL_CAREER_SITE`)

### SmartRecruiters (HTML only)

- **Never** call `api.smartrecruiters.com` (its `robots.txt` disallows crawlers except LinkedInBot).
- Read public employer pages at `https://jobs.smartrecruiters.com/<company>` and individual job URLs under that host.
- Each run checks `https://jobs.smartrecruiters.com/robots.txt` **fail-closed** (unreadable → skip the whole host).
- Minimum **2 seconds** between requests per host; **OpenJobs User-Agent** only.
- Published output: summary + key facts + disclaimers + apply URL only (no full ad body, no recruiter contacts).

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
3. Push/config deploy on the droplet — next dry run or reconcile unpublishes.
4. Reconcile sets `is_active = 0` for denied URLs, listings past close date, or confirmed 404/410 on the employer apply URL.

## Behaviour

- **robots.txt** — if it cannot be read, the host is treated as **CLOSED** (entire host skipped; fail closed)
- **User-Agent:** `OpenJobsVisaScraper/1.0 (+https://openjobs.com.au; contact=scraper@openjobs.com.au)`
- ~**2s** minimum interval between requests per host
- Visa rubric: 90 / 75 / 60 / 40 / 20; explicit no-sponsorship excluded
- Dedupe by `apply_url` (when column exists) or `title+company`
- Caps: **100** jobs/run, **20** per industry — never pads

## Tests (offline)

```bash
python3 -m unittest tests/test_scraper.py
```

## Adding an employer

1. Confirm official careers site (not a job board).
2. Record `tos_allows_automation` after ToS review (`permission: written` if required).
3. Choose adapter; for SmartRecruiters set `smartrecruiters_company_id` and `careers_url` on `jobs.smartrecruiters.com`.
4. Dry-run with `--employers your_id` and review CSV/JSON (summary must not copy ad body).
5. Manual `--import` after approval, or `--auto-import` on staging cron after Robert enables it.