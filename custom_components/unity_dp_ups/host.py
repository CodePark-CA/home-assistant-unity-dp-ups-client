"""Host name handling for the Unity DP UPS integration."""

from urllib.parse import urlsplit


def normalize_host(host: str) -> str:
    """Return just the host name or IP address, from either a bare host or a URL."""
    host = host.strip()
    parts = urlsplit(host if "://" in host else f"//{host}")
    return parts.hostname or host
