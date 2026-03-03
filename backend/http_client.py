"""
PROFINT — Shared HTTP Client
Provides proxy rotation, User-Agent rotation, rate limiting, and robots.txt checking.
"""

import asyncio
import os
import random
import time
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import httpx
from fake_useragent import UserAgent

# ─── Configuration ────────────────────────────────────────

_ua = UserAgent(fallback="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")

# Per-platform rate limits (seconds between requests)
RATE_LIMITS = {
    "google": float(os.getenv("RATE_LIMIT_GOOGLE", "5.0")),
    "github": float(os.getenv("RATE_LIMIT_GITHUB", "1.0")),
    "linkedin": float(os.getenv("RATE_LIMIT_LINKEDIN", "10.0")),
    "facebook": float(os.getenv("RATE_LIMIT_FACEBOOK", "10.0")),
    "username": float(os.getenv("RATE_LIMIT_USERNAME", "0.2")),
    "default": 2.0,
}

# Track last request time per platform
_last_request: dict[str, float] = {}

# Proxy list
_proxy_list: list[str] = []
_proxy_index = 0
_proxy_rotation = os.getenv("PROXY_ROTATION", "round_robin")

# robots.txt cache
_robots_cache: dict[str, RobotFileParser | None] = {}


def _load_proxies():
    """Load proxy list from environment."""
    global _proxy_list
    raw = os.getenv("PROXY_LIST", "")
    if raw.strip():
        _proxy_list = [p.strip() for p in raw.split(",") if p.strip()]


def _get_next_proxy() -> str | None:
    """Get next proxy using configured rotation strategy."""
    global _proxy_index
    if not _proxy_list:
        _load_proxies()
    if not _proxy_list:
        return None

    if _proxy_rotation == "random":
        return random.choice(_proxy_list)
    else:  # round_robin
        proxy = _proxy_list[_proxy_index % len(_proxy_list)]
        _proxy_index += 1
        return proxy


async def _enforce_rate_limit(platform: str):
    """Wait if needed to respect per-platform rate limits."""
    limit = RATE_LIMITS.get(platform, RATE_LIMITS["default"])
    last = _last_request.get(platform, 0)
    elapsed = time.time() - last
    if elapsed < limit:
        wait = limit - elapsed + random.uniform(0.1, 0.5)  # Add jitter
        await asyncio.sleep(wait)
    _last_request[platform] = time.time()


async def check_robots_txt(url: str) -> bool:
    """Check if scraping is allowed by robots.txt. Returns True if allowed."""
    try:
        parsed = urlparse(url)
        base = f"{parsed.scheme}://{parsed.netloc}"

        if base not in _robots_cache:
            robots_url = f"{base}/robots.txt"
            try:
                async with httpx.AsyncClient(timeout=5.0) as client:
                    resp = await client.get(robots_url, follow_redirects=True)
                    if resp.status_code == 200:
                        rp = RobotFileParser()
                        rp.parse(resp.text.splitlines())
                        _robots_cache[base] = rp
                    else:
                        _robots_cache[base] = None  # No robots.txt = allowed
            except Exception:
                _robots_cache[base] = None

        rp = _robots_cache.get(base)
        if rp is None:
            return True
        return rp.can_fetch("*", url)
    except Exception:
        return True  # Default to allowed on error


async def fetch(
    url: str,
    platform: str = "default",
    method: str = "GET",
    headers: dict | None = None,
    params: dict | None = None,
    json_data: dict | None = None,
    timeout: float = 30.0,
    follow_redirects: bool = True,
    check_robots: bool = True,
    max_retries: int = 2,
) -> httpx.Response:
    """
    Make an HTTP request with proxy rotation, UA rotation, and rate limiting.

    Args:
        url: Target URL
        platform: Platform name for rate limiting (google, github, etc.)
        method: HTTP method
        headers: Additional headers
        params: Query parameters
        json_data: JSON body for POST requests
        timeout: Request timeout in seconds
        follow_redirects: Whether to follow redirects
        check_robots: Whether to check robots.txt first
        max_retries: Number of retries on failure

    Returns:
        httpx.Response
    """
    # Check robots.txt
    if check_robots and method == "GET":
        allowed = await check_robots_txt(url)
        if not allowed:
            raise PermissionError(f"robots.txt disallows scraping: {url}")

    # Rate limit
    await _enforce_rate_limit(platform)

    # Build headers
    req_headers = {
        "User-Agent": _ua.random,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip, deflate",
        "DNT": "1",
    }
    if headers:
        req_headers.update(headers)

    # Try with proxy rotation and retries
    last_error = None
    for attempt in range(max_retries + 1):
        proxy = _get_next_proxy()
        try:
            async with httpx.AsyncClient(
                proxy=proxy,
                timeout=timeout,
                follow_redirects=follow_redirects,
            ) as client:
                resp = await client.request(
                    method=method,
                    url=url,
                    headers=req_headers,
                    params=params,
                    json=json_data,
                )

                # If rate limited or blocked, retry with next proxy
                if resp.status_code in (429, 403) and attempt < max_retries:
                    wait = 2 ** attempt + random.uniform(0.5, 1.5)
                    await asyncio.sleep(wait)
                    continue

                return resp

        except (httpx.ConnectError, httpx.TimeoutException) as e:
            last_error = e
            if attempt < max_retries:
                await asyncio.sleep(1.0)
                continue

    raise last_error or Exception(f"Failed to fetch {url} after {max_retries + 1} attempts")


async def fetch_json(url: str, platform: str = "default", **kwargs) -> dict:
    """Fetch a URL and parse JSON response."""
    kwargs.setdefault("check_robots", False)  # API endpoints don't need robots check
    resp = await fetch(url, platform=platform, **kwargs)
    resp.raise_for_status()
    return resp.json()
