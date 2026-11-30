# Direct sponsor slots

Openjobs stays free for job seekers. Airlines, visa sponsors, and similar partners are invoiced manually (no in-app payments).

## Slot types

| `slot_type`         | Where it appears                                              |
|---------------------|---------------------------------------------------------------|
| `featured_employer` | Homepage featured card (hidden when no active sponsor)        |
| `search_infeed`     | Every sixth job in search results (falls back to AdSense)      |
| `visa_job_banner`   | Below the description on jobs that mention visa sponsorship   |

Every direct sponsor unit is labelled **Sponsored**, links use `rel="sponsored noopener"`, and impressions/clicks are counted on first-party `/api/sponsors/events` (aggregated only, no personal data).

Priority per placement: **direct sponsor → Google AdSense → Openjobs Pro house ad**.

## Add a sponsor (admin)

1. Promote your account: `python api/db_schema.py --admin you@company.com`
2. Log in to the legacy admin at `/admin` and open **Sponsors**, or call the API with a Bearer token.

```bash
curl -X POST "$API_URL/api/admin/sponsors" \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "SkyPath Airlines",
    "logo_url": "https://example.com/logo.png",
    "link_url": "https://example.com/hiring",
    "tagline": "Australian routes · visa-friendly hiring",
    "slot_type": "featured_employer",
    "start_date": "2026-01-01",
    "end_date": "2026-12-31",
    "target_country": "Australia"
  }'
```

### Pin a job listing (sponsored Featured badge)

```bash
curl -X POST "$API_URL/api/admin/jobs/JOB_ID/sponsor-featured" \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"featured": true}'
```

### Reports for sponsors

```bash
curl "$API_URL/api/admin/sponsors/report" -H "Authorization: Bearer $ADMIN_TOKEN"
```

### Deactivate

```bash
curl -X POST "$API_URL/api/admin/sponsors/SPONSOR_ID/deactivate" \
  -H "Authorization: Bearer $ADMIN_TOKEN"
```

## Demo seed data

```bash
SQLITE_PATH=jobs.db python scripts/seed_demo_sponsors.py
```

Use this in local/staging only to preview all three slots before screenshots.