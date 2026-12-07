#!/usr/bin/env python3
"""
anti_scrape.py — Bot blocking, search-engine verification, honeypot IP bans, logging.
Used from Flask before_request; logic mirrored in web/src/lib/bot-filter.ts for Next.js.
"""
from __future__ import annotations

import ipaddress
import logging
import os
import re
import sqlite3
import threading
import time
from typing import Callable, Optional, Tuple

logger = logging.getLogger("openjobs.anti_scrape")

# ── Environment ─────────────────────────────────────────────────────────────

HONEYPOT_PATH = os.environ.get("SCRAPE_HONEYPOT_PATH", "/.well-known/openjobs-employer-data-feed")
HONEYPOT_BAN_SECONDS = int(os.environ.get("SCRAPE_HONEYPOT_BAN_SECONDS", str(24 * 3600)))
BLOCKLIST_DB_PATH = os.environ.get(
    "SCRAPE_BLOCKLIST_DB",
    os.environ.get("DATABASE_URL", os.path.join(os.path.dirname(__file__), "jobs.db")),
)
DNS_CACHE_TTL = int(os.environ.get("SCRAPE_DNS_CACHE_TTL", "3600"))
INTERNAL_UA_MARKER = os.environ.get("SCRAPE_INTERNAL_UA", "OpenJobs-Internal")


def _csv_env(name: str) -> set[str]:
    raw = os.environ.get(name, "")
    return {x.strip() for x in raw.split(",") if x.strip()}


ALLOWLIST_IPS = _csv_env("SCRAPE_ALLOWLIST_IPS")
ALLOWLIST_UA_SUBSTRINGS = _csv_env("SCRAPE_ALLOWLIST_UA") or {
    "OpenJobs Imports",
    "OpenJobs-Internal",
    INTERNAL_UA_MARKER,
}
UPTIME_UA_MARKERS = ("uptimerobot", "pingdom", "statuscake", "healthcheck")

# ── User-agents ─────────────────────────────────────────────────────────────

DISALLOWED_BOT_UA = tuple(
    s.lower()
    for s in (
        "GPTBot",
        "ChatGPT-User",
        "OAI-SearchBot",
        "CCBot",
        "ClaudeBot",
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
        "Claude-Web",
        "Scrapy",
    )
)

SCRAPER_CLIENT_UA = tuple(
    s.lower()
    for s in (
        "python-requests",
        "python-urllib",
        "curl/",
        "wget/",
        "scrapy",
        "httpx/",
        "go-http-client",
        "node-fetch",
        "axios/",
        "headlesschrome",
        "puppeteer",
        "playwright",
    )
)

SEARCH_ENGINE_CLAIMS: dict[str, tuple[str, ...]] = {
    "googlebot": (".googlebot.com", ".google.com"),
    "bingbot": (".search.msn.com",),
    "duckduckbot": (".duckduckgo.com",),
    "applebot": (".applebot.apple.com",),
}

_dns_memory_cache: dict[str, Tuple[bool, float]] = {}
_dns_lock = threading.Lock()


def get_client_ip(forwarded_for: Optional[str], remote_addr: str) -> str:
    if forwarded_for:
        first = forwarded_for.split(",")[0].strip()
        if first:
            return first
    return remote_addr or "0.0.0.0"


def _is_private_or_local(ip: str) -> bool:
    try:
        addr = ipaddress.ip_address(ip)
        return addr.is_private or addr.is_loopback or addr.is_link_local
    except ValueError:
        return False


def is_allowlisted(ip: str, user_agent: str) -> bool:
    if ip in ALLOWLIST_IPS:
        return True
    ua = (user_agent or "").lower()
    for marker in ALLOWLIST_UA_SUBSTRINGS:
        if marker.lower() in ua:
            return True
    for marker in UPTIME_UA_MARKERS:
        if marker in ua:
            return True
    return False


def is_internal_request(ip: str, user_agent: str) -> bool:
    if _is_private_or_local(ip):
        return True
    if INTERNAL_UA_MARKER.lower() in (user_agent or "").lower():
        return True
    return False


def _ua_mentions_search_engine(user_agent: str) -> Optional[str]:
    ua = (user_agent or "").lower()
    for name in SEARCH_ENGINE_CLAIMS:
        if name in ua:
            return name
    return None


def verify_search_engine_bot(
    ip: str,
    user_agent: str,
    *,
    ptr_lookup: Optional[Callable[[str], Optional[str]]] = None,
    resolve_host: Optional[Callable[[str], Tuple[Optional[str], ...]]] = None,
) -> Tuple[Optional[bool], str]:
    """
    Returns (verified, reason).
    verified True  → treat as legitimate crawler (exempt UA block).
    verified False → claimed bot but host does not match (still fail-open to rate limits).
    verified None  → DNS error; fail open.
    """
    claimed = _ua_mentions_search_engine(user_agent)
    if not claimed:
        return None, "not_search_engine_ua"

    suffixes = SEARCH_ENGINE_CLAIMS[claimed]
    ptr_lookup = ptr_lookup or (lambda addr: __import__("socket").gethostbyaddr(addr)[0])
    resolve_host = resolve_host or __import__("socket").gethostbyname_ex

    cache_key = f"{claimed}:{ip}"
    now = time.time()
    with _dns_lock:
        cached = _dns_memory_cache.get(cache_key)
        if cached and cached[1] > now:
            ok = cached[0]
            return (True if ok else False), "dns_cache"

    try:
        hostname = ptr_lookup(ip)
        if not hostname:
            return False, "dns_no_ptr"
        host_lower = hostname.lower().rstrip(".")
        if not any(host_lower.endswith(suf.lstrip(".")) for suf in suffixes):
            return False, "dns_ptr_mismatch"

        _names, _aliases, addrs = resolve_host(hostname)
        if ip not in addrs:
            return False, "dns_forward_mismatch"

        with _dns_lock:
            _dns_memory_cache[cache_key] = (True, now + DNS_CACHE_TTL)
        return True, "dns_verified"
    except Exception as exc:
        logger.info("search_engine_dns_fail_open ip=%s ua=%s err=%s", ip, user_agent[:80], exc)
        return None, "dns_error"


def classify_user_agent(
    user_agent: str,
    ip: str,
    *,
    ptr_lookup=None,
    resolve_host=None,
) -> Tuple[str, str]:
    """
    Returns (decision, reason).
    decision: allow | block | allow_rate_limit (unverified search engine claim — fail open)
    """
    ua = user_agent or ""
    if is_allowlisted(ip, ua):
        return "allow", "allowlist"

    claimed = _ua_mentions_search_engine(ua)
    if claimed:
        verified, reason = verify_search_engine_bot(
            ip, ua, ptr_lookup=ptr_lookup, resolve_host=resolve_host
        )
        if verified is True:
            return "allow", reason
        if verified is None:
            return "allow_rate_limit", reason
        # False claim: still fail open per spec (rate limits only)
        return "allow_rate_limit", reason

    ua_lower = ua.lower()
    for token in DISALLOWED_BOT_UA:
        if token in ua_lower:
            return "block", f"disallowed_bot:{token}"
    for token in SCRAPER_CLIENT_UA:
        if token in ua_lower:
            return "block", f"scraper_client:{token}"
    if not ua.strip():
        return "block", "empty_ua"

    return "allow", "browser"


def log_blocked(ip: str, user_agent: str, reason: str) -> None:
    logger.info("blocked_request ip=%s reason=%s ua=%s", ip, reason, (user_agent or "")[:200])


# ── SQLite IP bans (honeypot + manual) ──────────────────────────────────────

_ban_schema_lock = threading.Lock()
_ban_schema_ready = False


def _ban_conn():
    return sqlite3.connect(BLOCKLIST_DB_PATH, timeout=5)


def ensure_blocklist_schema() -> None:
    global _ban_schema_ready
    if _ban_schema_ready:
        return
    with _ban_schema_lock:
        if _ban_schema_ready:
            return
        conn = _ban_conn()
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS scrape_ip_bans (
                ip TEXT PRIMARY KEY,
                reason TEXT NOT NULL,
                expires_at REAL NOT NULL,
                created_at REAL NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS scrape_dns_cache (
                cache_key TEXT PRIMARY KEY,
                verified INTEGER NOT NULL,
                expires_at REAL NOT NULL
            )
            """
        )
        conn.commit()
        conn.close()
        _ban_schema_ready = True


def persist_dns_cache(cache_key: str, verified: bool, ttl: int = DNS_CACHE_TTL) -> None:
    ensure_blocklist_schema()
    exp = time.time() + ttl
    conn = _ban_conn()
    conn.execute(
        "INSERT OR REPLACE INTO scrape_dns_cache (cache_key, verified, expires_at) VALUES (?, ?, ?)",
        (cache_key, 1 if verified else 0, exp),
    )
    conn.commit()
    conn.close()


def load_dns_cache(cache_key: str) -> Optional[bool]:
    ensure_blocklist_schema()
    conn = _ban_conn()
    row = conn.execute(
        "SELECT verified, expires_at FROM scrape_dns_cache WHERE cache_key = ?",
        (cache_key,),
    ).fetchone()
    conn.close()
    if not row:
        return None
    verified, expires_at = row
    if expires_at < time.time():
        return None
    return bool(verified)


def ban_ip(ip: str, reason: str, duration_seconds: int = HONEYPOT_BAN_SECONDS) -> None:
    ensure_blocklist_schema()
    now = time.time()
    conn = _ban_conn()
    conn.execute(
        """
        INSERT INTO scrape_ip_bans (ip, reason, expires_at, created_at)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(ip) DO UPDATE SET reason=excluded.reason, expires_at=excluded.expires_at
        """,
        (ip, reason, now + duration_seconds, now),
    )
    conn.commit()
    conn.close()
    logger.info("ip_ban ip=%s reason=%s duration=%s", ip, reason, duration_seconds)


def is_ip_banned(ip: str) -> Tuple[bool, str]:
    ensure_blocklist_schema()
    conn = _ban_conn()
    row = conn.execute(
        "SELECT reason, expires_at FROM scrape_ip_bans WHERE ip = ?",
        (ip,),
    ).fetchone()
    conn.close()
    if not row:
        return False, ""
    reason, expires_at = row
    if expires_at < time.time():
        conn = _ban_conn()
        conn.execute("DELETE FROM scrape_ip_bans WHERE ip = ?", (ip,))
        conn.commit()
        conn.close()
        return False, ""
    return True, reason


def active_ban_count() -> int:
    ensure_blocklist_schema()
    now = time.time()
    conn = _ban_conn()
    n = conn.execute(
        "SELECT COUNT(*) FROM scrape_ip_bans WHERE expires_at > ?",
        (now,),
    ).fetchone()[0]
    conn.commit()
    conn.close()
    return int(n)


def honeypot_path() -> str:
    return HONEYPOT_PATH


TDM_RESERVATION_VALUE = "1"
AI_TXT_BODY = """# ai.txt — OpenJobs.com.au
# Text and Data Mining reservation for EU TDM Directive compliance.

contact: jobs@openjobs.com.au
policy: /terms

# No use of OpenJobs job listings or site content for AI training, datasets,
# or bulk extraction without written permission. Search-engine indexing is permitted.

tdm-reservation: 1
"""