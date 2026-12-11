# OpenJobs Web (Next.js)

React frontend for OpenJobs, replacing the vanilla-JS Flask templates page by
page. The Flask app in `../api` stays as the JSON API; this app talks to it
exclusively server-side.

## Architecture

- **Next.js 15, App Router, TypeScript, React Server Components.** Public pages
  (browse, job detail) are server-rendered against the Flask API — good SEO,
  no client data-fetching library needed. Filters and pagination are plain URL
  params.
- **Auth:** the Flask JWT is stored in an `oj_session` httpOnly cookie, set by
  the route handlers under `src/app/api/session/*` which proxy
  `/api/auth/login|register|logout`. The browser never sees the token
  (the legacy templates keep it in localStorage — this is the upgrade).
- **All Flask calls go through the Next server** (`src/lib/api.ts`). The
  browser only ever talks to Next. Authed client actions (e.g. saving a job)
  hit small proxy route handlers that attach the Bearer token from the cookie.
- **Design tokens** from the legacy templates are ported into
  `src/app/globals.css` (same palette, Major Third type scale — defined
  correctly here; the template version had them outside a selector).

## Run (dev)

```bash
# 1. Flask API on :5700
cd ../api && ../.venv/bin/python server.py

# 2. Next dev server on :3000
npm install
npm run dev
```

## Pages migrated so far (milestone 1)

| Route | Replaces | Notes |
|---|---|---|
| `/` | `index.html` | browse + search + filters + pagination, SSR |
| `/jobs/[id]` | `job.html` (partly) | SSR + per-job metadata; Apply still links to legacy |
| `/login`, `/register` | `login.html`, `register.html` | seeker accounts, cookie session |
| `/register/employer` | employer.html auth tab | registers + auto-login (real JWT via re-login) |
| `/saved` | part of `user.html` | saved-jobs list, save/unsave |
| `/employer/*` | `employer.html` (milestone 2) | overview, post/edit job, listings, applications, pipeline kanban, settings |

Client-side mutations go through `/api/proxy/[...path]` — an allowlisted
pass-through that attaches the Bearer token from the httpOnly cookie.

Deferred: apply flow (resume upload), user dashboard/kanban, admin surface
(`/admin` redirects to the legacy Flask page), pipeline drag & drop.

## AdSense and cookies

Google AdSense units load **only in production** when both:

- `NEXT_PUBLIC_SITE_ENV=production` (or `NEXT_PUBLIC_SITE_URL` host is
  `openjobs.com.au` / `www.openjobs.com.au`), **and**
- `NEXT_PUBLIC_ADSENSE_CLIENT` and the per-placement slot ids are set.

On staging, development, and localhost, slots show the internal **Openjobs Pro**
house ad only.

Visitors must accept the cookie banner before the AdSense script runs
(Google Consent Mode v2 defaults deny ad storage until Accept). A draft privacy
page lives at `/privacy`.

| Variable | Purpose |
|----------|---------|
| `NEXT_PUBLIC_SITE_ENV` | `production` vs `development` / `staging` |
| `NEXT_PUBLIC_SITE_URL` | Public site URL (host used when env unset) |
| `NEXT_PUBLIC_ADSENSE_CLIENT` | `ca-pub-…` |
| `NEXT_PUBLIC_ADSENSE_SLOT_SEARCH` | In-feed slot id |
| `NEXT_PUBLIC_ADSENSE_SLOT_JOB_DETAIL` | Job detail slot id |
| `NEXT_PUBLIC_ADSENSE_LAYOUT_KEY` | Optional fluid in-feed layout key |
| `NEXT_PUBLIC_PRO_WAITLIST_EMAIL` | Waitlist mailto address |
