"""Ensure Ollama calls stay on local/private endpoints unless explicitly allowed."""
import os
from urllib.parse import urlparse

_LOCAL_HOSTS = frozenset({"localhost", "127.0.0.1", "::1"})


def normalize_ollama_base(url: str) -> str:
    """Strip path suffix so probes use /api/tags on the Ollama host root."""
    base = (url or "").rstrip("/")
    for suffix in ("/api/generate", "/api/chat"):
        if base.endswith(suffix):
            base = base[: -len(suffix)]
    return base


def ollama_remote_allowed() -> bool:
    return os.environ.get("OLLAMA_ALLOW_REMOTE", "false").lower() in ("1", "true", "yes", "on")


def ollama_url_permitted(url: str) -> bool:
    if ollama_remote_allowed():
        return True
    host = (urlparse(normalize_ollama_base(url)).hostname or "").lower()
    return host in _LOCAL_HOSTS


def assert_ollama_local(url: str) -> None:
    if not ollama_url_permitted(url):
        raise RuntimeError(
            "OLLAMA_URL must point at a local Ollama instance (localhost/127.0.0.1). "
            "Set OLLAMA_ALLOW_REMOTE=true only for non-production debugging."
        )