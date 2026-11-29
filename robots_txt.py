#!/usr/bin/env python3
"""
robots_txt.py — Generate robots.txt dynamically.
"""
import os

from seo_utils import get_site_url


def _disallow_all_crawlers() -> bool:
    flag = os.environ.get("ROBOTS_DISALLOW_ALL", "").strip().lower()
    if flag in ("1", "true", "yes"):
        return True
    if os.environ.get("FLASK_ENV", "").lower() == "staging":
        return True
    app_url = os.environ.get("APP_URL", "").lower()
    if "staging." in app_url or app_url.startswith("http://localhost"):
        return True
    return False


def _production_body() -> str:
    site = get_site_url()
    return f"""User-agent: *
Allow: /

User-agent: GPTBot
User-agent: ChatGPT-User
User-agent: Claude-Web
User-agent: Bytespider
User-agent: Amazonbot
Disallow: /

Disallow: /login
Disallow: /register
Disallow: /admin
Disallow: /api/

Sitemap: {site}/sitemap.xml
"""


def get_robots_txt():
    """Return Flask response. Must be called within Flask app context."""
    from flask import make_response

    if _disallow_all_crawlers():
        body = "User-agent: *\nDisallow: /\n"
    else:
        body = _production_body()
    r = make_response(body)
    r.content_type = "text/plain; charset=utf-8"
    return r