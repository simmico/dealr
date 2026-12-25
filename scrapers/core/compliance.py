"""Robots.txt enforcement, HTTP/anti-bot compliance helpers, and polite per-domain rate limiting."""

from __future__ import annotations

import time
from typing import Any, Mapping, Optional
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import httpx

DEFAULT_USER_AGENT = "DealrPriceBot/0.1 (+https://dealr.co.za/about)"

CHALLENGE_MARKERS: tuple[str, ...] = (
    "verify you are human",
    "are you a human",
    "captcha",
    "cf-turnstile",
    "cf-challenge",
    "just a moment...",
    "checking your browser",
    "attention required! | cloudflare",
    "access denied",
    "access to this page has been denied",
    "robot or human",
    "pardon our interruption",
    "_incapsula_resource",
    "incapsula incident",
    "px-captcha",
    "datadome",
    "enable javascript and cookies to continue",
    "you have been blocked",
)


def should_skip_http_status(status_code: int) -> bool:
    """Return True for HTTP statuses that must be skipped (401, 403, 404, 429, 5xx)."""
    return status_code in (401, 403, 404, 429) or (500 <= status_code < 600)


def detect_anti_bot(
    html_or_text: str,
    headers: Optional[Mapping[str, str]] = None,
) -> Optional[str]:
    """Detect CAPTCHA or anti-bot challenge gates without ever bypassing them."""
    if headers:
        lowered_headers = {str(k).lower(): str(v).lower() for k, v in headers.items()}
        if lowered_headers.get("cf-mitigated") == "challenge":
            return "header:cf-mitigated=challenge"
        if "x-datadome" in lowered_headers or "datadome" in lowered_headers.get("server", ""):
            return "header:datadome"

    sample = (html_or_text or "")[:15000].lower()
    for marker in CHALLENGE_MARKERS:
        if marker in sample:
            return marker
    return None


class RobotsGuard:
    """Checks robots.txt before fetching (fail-closed except 200/404/410) and enforces rate limits."""

    def __init__(
        self,
        user_agent: str = DEFAULT_USER_AGENT,
        min_delay_seconds: float = 1.5,
        timeout_seconds: float = 10.0,
    ) -> None:
        self.user_agent = user_agent
        self.min_delay_seconds = min_delay_seconds
        self.timeout_seconds = timeout_seconds
        self._parsers: dict[str, RobotFileParser] = {}
        self._robots_status: dict[str, Optional[int]] = {}
        self._robots_reasons: dict[str, str] = {}
        self._robots_sitemaps: dict[str, list[str]] = {}
        self._last_request_at: dict[str, float] = {}

    def _origin(self, url: str) -> str:
        parsed = urlparse(url)
        if not parsed.scheme or not parsed.netloc:
            return ""
        return f"{parsed.scheme}://{parsed.netloc}"

    def _load_parser(self, origin: str) -> RobotFileParser:
        parser = RobotFileParser()
        robots_url = f"{origin}/robots.txt"
        parser.set_url(robots_url)
        sitemaps: list[str] = []

        try:
            response = httpx.get(
                robots_url,
                headers={"User-Agent": self.user_agent},
                timeout=self.timeout_seconds,
                follow_redirects=True,
            )
            self._robots_status[origin] = response.status_code

            if response.status_code == 200:
                lines = response.text.splitlines()
                parser.parse(lines)
                for line in lines:
                    stripped = line.strip()
                    if stripped.lower().startswith("sitemap:"):
                        sm = stripped.split(":", 1)[1].strip()
                        if sm and sm not in sitemaps:
                            sitemaps.append(sm)
                for sm in parser.site_maps() or []:
                    if sm not in sitemaps:
                        sitemaps.append(sm)
                self._robots_reasons[origin] = "HTTP 200 OK"
            elif response.status_code in (404, 410):
                # RFC 9309: absent robots.txt (404/410) permits crawling.
                parser.allow_all = True
                self._robots_reasons[origin] = f"HTTP {response.status_code} (absent robots.txt; allow_all)"
            else:
                # Strict fail-closed for 401, 403, 429, 5xx, and unexpected non-200 statuses.
                parser.disallow_all = True
                self._robots_reasons[origin] = f"HTTP {response.status_code} (disallow_all fail-closed)"
        except httpx.HTTPError as exc:
            parser.disallow_all = True
            self._robots_status[origin] = None
            self._robots_reasons[origin] = f"{type(exc).__name__}: {exc}"

        self._robots_sitemaps[origin] = sitemaps
        self._parsers[origin] = parser
        return parser

    def can_fetch(self, url: str) -> bool:
        origin = self._origin(url)
        if not origin:
            return False
        parser = self._parsers.get(origin) or self._load_parser(origin)
        return parser.can_fetch(self.user_agent, url)

    def can_fetch_final(self, final_url: str) -> bool:
        """Re-validate robots.txt permissions against the post-redirect final URL."""
        return self.can_fetch(final_url)

    def get_robots_info(self, url_or_origin: str) -> dict[str, Any]:
        """Return cached or freshly fetched robots.txt status, sitemaps, and allow/disallow mode."""
        origin = self._origin(url_or_origin) or url_or_origin.rstrip("/")
        parser = self._parsers.get(origin) or self._load_parser(origin)
        return {
            "origin": origin,
            "robots_url": f"{origin}/robots.txt",
            "http_status": self._robots_status.get(origin),
            "reason": self._robots_reasons.get(origin, ""),
            "sitemaps": list(self._robots_sitemaps.get(origin, [])),
            "allow_all": bool(parser.allow_all),
            "disallow_all": bool(parser.disallow_all),
        }

    def wait_for_slot(self, url: str) -> None:
        origin = self._origin(url)
        if not origin:
            return
        last = self._last_request_at.get(origin)
        now = time.monotonic()
        if last is not None:
            remaining = self.min_delay_seconds - (now - last)
            if remaining > 0:
                time.sleep(remaining)
        self._last_request_at[origin] = time.monotonic()
