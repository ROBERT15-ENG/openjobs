# OpenJobs SEO behaviour

## Public site URL

Set the canonical origin in both stacks:

| Variable | Where | Purpose |
|----------|--------|---------|
| `APP_URL` | Flask API + Next (server) | Canonical links, sitemap `loc`, robots sitemap line |
| `NEXT_PUBLIC_SITE_URL` | Next (client/build) | Same origin when server env is not inlined |

Defaults to `https://openjobs.com.au` in production examples. Staging must use the staging hostname so canonicals are not cross-environment.

## Crawling

| Environment | `robots.txt` | HTML `<meta name="robots">` |
|-------------|--------------|----------------------------|
| Staging / `ROBOTS_DISALLOW_ALL` | `Disallow: /` | `noindex, nofollow` |
| Production | Allow `/`, disallow `/login`, `/register`, `/admin` (+ optional AI bot blocks on Next) | indexable on public job/home pages |

Flask still serves legacy `robots.txt` for direct API hits; the public site uses Next `app/robots.ts`.

## Active jobs (single definition)

A job is **listable** (homepage, `/api/jobs`, stats, sitemap) when all of the following hold:

1. `is_active = 1`
2. `expires_at` is null or in the future
3. If `expires_at` is null, `COALESCE(posted_at, created_at)` is not older than **`MAX_JOB_AGE_DAYS`** (default **365**)

Expired or over-age jobs:

- Hidden from listings and sitemap
- `GET /api/jobs/:id` returns **410 Gone** when the row exists but is expired; **404** when inactive or missing
- Next.js middleware returns **410** for the HTML job URL in the same case

## Posted date

`datePosted` in JSON-LD and the “Posted …” UI use, in order:

1. `posted_at` column when set (new/manual posts should set this)
2. An ISO date or “Posted on …” phrase in `search_summary` / `description`
3. `created_at`

Import batches that only set `created_at` should backfill `posted_at` or embed the source date in the description for accurate display.

## Location strings

Scraped values like `AU: Melbourne: (260 Burwood Rd)` are parsed into `addressLocality`, `addressRegion`, and `streetAddress` for JSON-LD. Remote roles use `jobLocationType: TELECOMMUTE` with `applicantLocationRequirements` for Australia (or the job’s country).