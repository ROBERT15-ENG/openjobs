# Bulk job import (`POST /api/admin/jobs/bulk`)

Admin auth required. Body:

```json
{
  "jobs": [
    {
      "title": "Analyst",
      "company": "BigCo",
      "location": "Sydney, NSW",
      "description": "Role summary.\n\nApply on the employer site: https://bigco.com/careers/123",
      "category": "General",
      "work_type": "full_time",
      "work_arrangement": "on_site",
      "visa_sponsorship": "unknown",
      "apply_url": "https://bigco.com/careers/123",
      "expires_at": "2026-12-31T00:00:00"
    }
  ]
}
```

## Fields

| Field | Required | Notes |
|-------|----------|-------|
| `title`, `company` | yes | Skipped if missing |
| `location`, `description`, `category` | no | |
| `work_type`, `work_arrangement` | no | Defaults `full_time`, `on_site` |
| `visa_sponsorship` | no | `yes` / `no` / `unknown` |
| `apply_url` | no | **http** or **https** only. Scraped/imported jobs should set this so seekers apply on the employer site |
| `expires_at` | no | Default +30 days |

If `apply_url` is omitted but the description ends with a line  
`Apply on the employer site: https://…`, that URL is stored automatically (line stays in the description).

## Backfill existing rows

```bash
python scripts/backfill_apply_url.py
```

Also runs idempotently during `init_db()` on API startup.