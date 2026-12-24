"""Robots.txt enforcement and polite per-domain rate limiting."""

from __future__ import annotations

import time
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import httpx

DEFAULT_USER_AGENT = "DealrPriceBot/0.1 (+https://dealr.co.za/about)"


class RobotsGuard:
    """Checks robots.txt before fetching and enforces per-domain politeness."""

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
        self._last_request_at: dict[str, float] = {}

    def _origin(self, url: str) -> str:
        parsed = urlparse(url)
        return f"{parsed.scheme}://{parsed.netloc}"

    def _load_parser(self, origin: str) -> RobotFileParser:
        parser = RobotFileParser()
        robots_url = f"{origin}/robots.txt"
        parser.set_url(robots_url)
        try:
            response = httpx.get(
                robots_url,
                headers={"User-Agent": self.user_agent},
                timeout=self.timeout_seconds,
                follow_redirects=True,
            )
            if response.status_code == 200:
                parser.parse(response.text.splitlines())
            elif response.status_code in (401, 403):
                parser.disallow_all = True
            else:
                parser.allow_all = True
        except httpx.HTTPError:
            parser.disallow_all = True
        self._parsers[origin] = parser
        return parser

    def can_fetch(self, url: str) -> bool:
        origin = self._origin(url)
        parser = self._parsers.get(origin) or self._load_parser(origin)
        return parser.can_fetch(self.user_agent, url)

    def wait_for_slot(self, url: str) -> None:
        origin = self._origin(url)
        last = self._last_request_at.get(origin)
        now = time.monotonic()
        if last is not None:
            remaining = self.min_delay_seconds - (now - last)
            if remaining > 0:
                time.sleep(remaining)
        self._last_request_at[origin] = time.monotonic()
