"""Polite Playwright Chromium fetcher for JS-rendered, robots.txt-allowed retailer pages."""

from __future__ import annotations

import logging
from typing import Optional

from scrapers.core.compliance import (
    CHALLENGE_MARKERS,
    RobotsGuard,
    detect_anti_bot,
    should_skip_http_status,
)

logger = logging.getLogger("dealr.browser")

__all__ = ["BrowserFetcher", "CHALLENGE_MARKERS"]


class BrowserFetcher:
    """Reusable headless Chromium session with robots.txt guard, redirect checks, and en-ZA locale."""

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
        self.last_status: Optional[int] = None
        self.last_final_url: Optional[str] = None
        self.last_skip_reason: Optional[str] = None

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
        """Fetch hydrated HTML for a robots.txt-allowed URL, skipping errors, redirects to disallowed URLs, and gates."""
        self.last_status = None
        self.last_final_url = None
        self.last_skip_reason = None

        if not self.guard.can_fetch(url):
            self.last_skip_reason = "robots_disallowed"
            logger.info("[browser] Skipped by robots.txt: %s", url)
            return None

        self.guard.wait_for_slot(url)
        assert self._context is not None, "BrowserFetcher must be used as a context manager."
        page = self._context.new_page()
        try:
            response = page.goto(url, wait_until="domcontentloaded", timeout=self.timeout_ms)
            self.last_status = response.status if response else None
            self.last_final_url = page.url

            if response and should_skip_http_status(response.status):
                self.last_skip_reason = f"http_{response.status}"
                logger.warning("[browser] HTTP %s on %s, skipping.", response.status, url)
                return None

            if page.url and not self.guard.can_fetch_final(page.url):
                self.last_skip_reason = "robots_disallowed_after_redirect"
                logger.warning("[browser] Redirect target disallowed by robots.txt: %s -> %s", url, page.url)
                return None

            if wait_selector:
                try:
                    page.wait_for_selector(wait_selector, timeout=8000)
                except Exception:
                    pass

            page.wait_for_timeout(self.settle_ms)
            self.last_final_url = page.url
            if page.url and not self.guard.can_fetch_final(page.url):
                self.last_skip_reason = "robots_disallowed_after_redirect"
                logger.warning("[browser] Post-settle URL disallowed by robots.txt: %s -> %s", url, page.url)
                return None

            html = page.content()
            marker = detect_anti_bot(html, response.headers if response else None)
            if marker:
                self.last_skip_reason = f"anti_bot:{marker}"
                logger.warning(
                    "[browser] Anti-bot/challenge (%s) detected on %s, skipping respectfully.",
                    marker,
                    page.url or url,
                )
                return None
            return html
        except Exception as exc:
            self.last_skip_reason = f"error:{type(exc).__name__}"
            logger.warning("[browser] Error loading %s: %s", url, exc)
            return None
        finally:
            page.close()
