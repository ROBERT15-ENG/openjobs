# Visa sponsorship careers scraper

Employer **careers pages only** — no job boards, aggregators, recruiters, or government listings. Default mode is a **dry run**: writes review files only, no database inserts.

Built on top of PR **#28** (`apply_url`, shared job categories, public location display).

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
| `SCRAPER_PER_EMPLOYER_LIMIT` | Max raw jobs per employer per run (default: 30) |
| `DATABASE_URL` | SQLite path for dedupe / `--import` |

## Run (dry run)

```bash
python scraper/scripts/run_scraper.py
```

Outputs:

- `scraper_output/batch-YYYYMMDD-import.json` — full payload for human review
- `scraper_output/batch-YYYYMMDD-review.csv` — spreadsheet-friendly summary

Subset of employers:

```bash
python scraper/scripts/run_scraper.py --employers estia,unimelb,uq
```

## Approve and import

After Robert reviews a batch, import **only** the approved JSON (never auto-posts):

```bash
python scraper/scripts/run_scraper.py --import scraper_output/batch-YYYYMMDD-import.json
```

Jobs are owned by the **OpenJobs Imports** employer account (`imports@openjobs.com.au`).

## Configuration

Edit `scraper/config/employers.yaml`.

Each employer needs:

- `careers_url` — official careers site
- `adapter` — `workday`, `json_ld_html`, or `generic_html`
- `industry` — used for the per-industry cap (max 20 per run)
- Workday entries: `workday_tenant`, `workday_site`

Sections at the bottom (`future_employers`) reserve slots for mining, trades, IT, hospitality, and Kenyan employers — set `enabled: true` once URLs are verified.

## Behaviour

- Checks **robots.txt** before fetch; skips disallowed URLs
- **User-Agent:** `OpenJobsVisaScraper/1.0 (+https://openjobs.com.au; contact=scraper@openjobs.com.au)`
- ~**2s** minimum interval between requests per host
- Keeps jobs that mention visa sponsorship / overseas applicants; drops explicit no-sponsorship ads
- **Sponsorship likelihood** rubric: 90 / 75 / 60 / 40 / 20 (see `scraper/visa_rubric.py`)
- Strips street addresses, PO boxes, and postcodes from locations
- Categories from the same preset list as the Next.js app
- Dedupes by `apply_url` or `title+company` against SQLite
- Caps: **100** jobs per run, **20** per industry — never pads

## Proposed cron (do not enable until Robert approves)

Robert should add this on the droplet after reviewing a dry-run batch:

```cron
# Daily visa scrape — dry run, logs to /var/log/openjobs/scraper.log
15 4 * * * cd /home/deploy/openjobs && /home/deploy/openjobs/.venv/bin/python scraper/scripts/run_scraper.py >> /var/log/openjobs/scraper.log 2>&1
```

Import remains a **manual** step:

```bash
python scraper/scripts/run_scraper.py --import scraper_output/batch-YYYYMMDD-import.json
```

## Tests (offline)

```bash
python -m unittest tests/test_scraper.py
```

## Adding an employer

1. Confirm the URL is the organisation’s own careers site (not Seek/Indeed/LinkedIn).
2. Identify ATS: Workday (`*.myworkdayjobs.com`) vs HTML/JSON-LD.
3. Add a block under `employers:` in `employers.yaml` with `enabled: true`.
4. Dry-run with `--employers your_id` and inspect CSV/JSON.
5. After approval, use normal daily dry run + manual `--import`.