#!/usr/bin/env python3
"""
robots_txt.py — Generate robots.txt dynamically.
SITE_URL is read at request time (not module load) so it respects env changes.
"""
import os

SITE_URL    = os.environ.get('APP_URL', 'https://openjobs.com.au').rstrip('/')
SITEMAP_URL = f"{SITE_URL}/sitemap-index.xml"

_ROBOTS_TXT = """\
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# robots.txt — OpenJobs.com.au
# Generated dynamically — do not edit manually.
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

User-agent: *
Allow: /

# Block AI training bots
User-agent: GPTBot
User-agent: ChatGPT-User
User-agent: Claude-Web
User-agent: Bytespider
User-agent: Amazonbot
Disallow: /

User-agent: Googlebot
Allow: /

Sitemap: {sitemap}

# ── Staging / dev ─────────────────────────────────────────────────────────────
Disallow: /localhost/
Disallow: /127.0.0.1/
Disallow: /staging/
Disallow: /preview/

# ── Internal flows — never crawl ───────────────────────────────────────────────
Disallow: /api/
Disallow: /login
Disallow: /register
Disallow: /forgot-password
Disallow: /reset-password.html
Disallow: /user
Disallow: /employer
Disallow: /admin

# ── UTM / ad tracking params — stripped server-side, but block at CDN level ───
Disallow: /*utm_*
Disallow: /*fbclid=*
Disallow: /*gclid=*
Disallow: /*sessionid=*
Disallow: /*ref=*

# ── Search/filter query params (canonical is the clean URL) ───────────────────
Disallow: /jobs/*?*sort=*
Disallow: /jobs/*?*filter=*
Disallow: /jobs/*?*page=*

# ── Hash navigation (client-side only) ─────────────────────────────────────────
Disallow: /*#
""".format(sitemap=SITEMAP_URL)


def _disallow_all_crawlers() -> bool:
    flag = os.environ.get('ROBOTS_DISALLOW_ALL', '').strip().lower()
    if flag in ('1', 'true', 'yes'):
        return True
    if os.environ.get('FLASK_ENV', '').lower() == 'staging':
        return True
    app_url = os.environ.get('APP_URL', '').lower()
    if 'staging.' in app_url or app_url.startswith('http://localhost'):
        return True
    return False


def get_robots_txt():
    """Return Flask response. Must be called within Flask app context."""
    from flask import make_response
    if _disallow_all_crawlers():
        body = "User-agent: *\nDisallow: /\n"
    else:
        body = _ROBOTS_TXT
    r = make_response(body)
    r.content_type = 'text/plain; charset=utf-8'
    return r
