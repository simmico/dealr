"""Polite Playwright Chromium fetcher for JS-rendered, robots.txt-allowed retailer pages."""

from __future__ import annotations

import logging
from typing import Optional

from scrapers.core.compliance import RobotsGuard

logger = logging.getLogger("dealr.browser")

CHALLENGE_MARKERS = (
    "verify you are human",
    "are you a human",
    "captcha",
    "cf-turnstile",
    "access denied",
    "robot or human",
)


class BrowserFetcher:
    """Reusable headless Chromium session with robots.txt guard and en-ZA locale."""

    def __init__(
        self,
        guard: Optional[RobotsGuard] = None,
        timeout_ms: int = 25000,
        settle_ms: int = 3000,
    ) -> None:
        self.guard = guard or RobotsGuard()
        self.timeout_ms = timeout_ms
        self.settle_ms = settle_ms
        self._pw = None
        self._browser = None
        self._context = None

    def __enter__(self) -> "BrowserFetcher":
        from playwright.sync_api import sync_playwright

        self._pw = sync_playwright().start()
        self._browser = self._pw.chromium.launch(headless=True)
        self._context = self._browser.new_context(
            locale="en-ZA",
            timezone_id="Africa/Johannesburg",
            viewport={"width": 1366, "height": 900},
        )
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if self._context is not None:
            self._context.close()
        if self._browser is not None:
            self._browser.close()
        if self._pw is not None:
            self._pw.stop()

    def fetch_rendered_html(
        self,
        url: str,
        wait_selector: Optional[str] = None,
    ) -> Optional[str]:
        """Fetch hydrated HTML for a robots.txt-allowed URL, skipping if gated."""
        if not self.guard.can_fetch(url):
            logger.info("[browser] Skipped by robots.txt: %s", url)
            return None

        self.guard.wait_for_slot(url)
        assert self._context is not None, "BrowserFetcher must be used as a context manager."
        page = self._context.new_page()
        try:
            response = page.goto(url, wait_until="domcontentloaded", timeout=self.timeout_ms)
            if response and response.status in (403, 404, 429, 503):
                logger.warning("[browser] HTTP %s on %s, skipping.", response.status, url)
                return None

            if wait_selector:
                try:
                    page.wait_for_selector(wait_selector, timeout=8000)
                except Exception:
                    pass

            page.wait_for_timeout(self.settle_ms)
            html = page.content()
            lowered = html[:8000].lower()
            if any(marker in lowered for marker in CHALLENGE_MARKERS):
                logger.warning("[browser] Anti-bot/challenge page detected on %s, skipping respectfully.", url)
                return None
            return html
        except Exception as exc:
            logger.warning("[browser] Error loading %s: %s", url, exc)
            return None
        finally:
            page.close()
