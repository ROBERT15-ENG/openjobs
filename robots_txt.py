#!/usr/bin/env python3
"""
robots_txt.py — Generate robots.txt dynamically.
Staging / non-production blocks all indexing via SCRAPE_ENV or APP_ENV.
"""
import os

SITE_URL = os.environ.get("APP_URL", "https://openjobs.com.au").rstrip("/")
SITEMAP_URL = f"{SITE_URL}/sitemap-index.xml"


def _is_staging() -> bool:
    for key in ("SCRAPE_ENV", "APP_ENV", "FLASK_ENV"):
        val = (os.environ.get(key) or "").lower()
        if val in ("staging", "preview", "development", "dev"):
            return True
    url = SITE_URL.lower()
    if "staging." in url or "localhost" in url or "127.0.0.1" in url:
        return True
    return os.environ.get("SCRAPE_BLOCK_ALL_INDEXING", "").lower() in ("1", "true", "yes")


_BLOCKED_BOTS = [
    "GPTBot",
    "ChatGPT-User",
    "OAI-SearchBot",
    "CCBot",
    "ClaudeBot",
    "Claude-Web",
    "anthropic-ai",
    "Google-Extended",
    "PerplexityBot",
    "Bytespider",
    "Amazonbot",
    "Applebot-Extended",
    "meta-externalagent",
    "Diffbot",
    "ImagesiftBot",
    "Omgilibot",
    "DataForSeoBot",
    "AhrefsBot",
    "SemrushBot",
    "MJ12bot",
]

_ALLOWED_SEARCH_BOTS = [
    "Googlebot",
    "Bingbot",
    "DuckDuckBot",
    "Applebot",
    "Slurp",
]

_COMMON_DISALLOW = """
# ── Internal flows — never crawl ───────────────────────────────────────────────
Disallow: /api/
Disallow: /login
Disallow: /register
Disallow: /forgot-password
Disallow: /reset-password.html
Disallow: /user
Disallow: /employer
Disallow: /admin
Disallow: {honeypot}

# ── UTM / ad tracking params ───────────────────────────────────────────────────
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
"""


def _staging_robots() -> str:
    return """\
# robots.txt — OpenJobs (staging / non-production: block all crawlers)
User-agent: *
Disallow: /
"""


def _honeypot_disallow() -> str:
    path = os.environ.get("SCRAPE_HONEYPOT_PATH", "/.well-known/openjobs-employer-data-feed")
    return path if path.startswith("/") else f"/{path}"


def _production_robots() -> str:
    honeypot = _honeypot_disallow()
    lines = [
        "# robots.txt — OpenJobs.com.au",
        "# Generated dynamically — do not edit manually.",
        "",
    ]
    for bot in _ALLOWED_SEARCH_BOTS:
        lines.append(f"User-agent: {bot}")
        lines.append("Allow: /")
        lines.append("")
    for bot in _BLOCKED_BOTS:
        lines.append(f"User-agent: {bot}")
        lines.append("Disallow: /")
        lines.append("")
    lines.append("User-agent: *")
    lines.append("Allow: /")
    lines.append("Disallow: /api/")
    lines.append(_COMMON_DISALLOW.format(honeypot=honeypot).strip())
    lines.append("")
    lines.append(f"Sitemap: {SITEMAP_URL}")
    return "\n".join(lines) + "\n"


def get_robots_txt():
    """Return Flask response. Must be called within Flask app context."""
    from flask import make_response

    body = _staging_robots() if _is_staging() else _production_robots()
    r = make_response(body)
    r.content_type = "text/plain; charset=utf-8"
    return r