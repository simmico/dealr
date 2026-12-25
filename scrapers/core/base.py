"""Base store adapter with robots.txt enforcement and JSON-LD product extraction."""

from __future__ import annotations

import hashlib
import json
import logging
from datetime import datetime, timezone, timedelta
from typing import Any, Optional
from urllib.parse import urljoin

import httpx
from bs4 import BeautifulSoup

from contracts.python.models import LoyaltyProgram, PriceSnapshot, StoreId
from scrapers.core.compliance import (
    DEFAULT_USER_AGENT,
    RobotsGuard,
    detect_anti_bot,
    should_skip_http_status,
)
from scrapers.core.parsing import clean_product_url, parse_zar_price

SAST = timezone(timedelta(hours=2))
logger = logging.getLogger(__name__)


def now_sast_iso() -> str:
    return datetime.now(SAST).isoformat(timespec="seconds")


class BaseStoreAdapter:
    """Deterministic, robots-respecting store collector."""

    store_id: StoreId
    store_name: str
    base_url: str
    default_loyalty_program: Optional[LoyaltyProgram] = None
    seed_urls: list[str] = []
    spotlight_seed_urls: list[str] = []
    requires_browser: bool = False
    wait_selector: Optional[str] = None
    card_selectors: list[str] = []
    title_selectors: list[str] = []
    price_selectors: list[str] = []
    promo_selectors: list[str] = []
    link_selectors: list[str] = []
    image_selectors: list[str] = []

    def __init__(self, guard: Optional[RobotsGuard] = None, timeout: float = 15.0) -> None:
        self.guard = guard or RobotsGuard()
        self.timeout = timeout
        self.last_status: Optional[int] = None
        self.last_final_url: Optional[str] = None
        self.last_skip_reason: Optional[str] = None

    def detect_loyalty_program(self, text: str) -> Optional[LoyaltyProgram]:
        lowered = text.lower()
        if "wrewards" in lowered or "woolies card" in lowered:
            return "WRewards"
        if "xtra savings" in lowered:
            return "Xtra Savings"
        if "smart shopper" in lowered:
            return "Smart Shopper"
        if "mcard" in lowered:
            return "mCard"
        if "clubcard" in lowered or "club card" in lowered:
            return "ClubCard"
        if "benefit" in lowered:
            return "Benefit"
        return None

    def fetch_html(self, url: str) -> Optional[str]:
        self.last_status = None
        self.last_final_url = None
        self.last_skip_reason = None

        if not self.guard.can_fetch(url):
            self.last_skip_reason = "robots_disallowed"
            logger.info("[%s] Skipped by robots.txt: %s", self.store_id, url)
            return None

        self.guard.wait_for_slot(url)
        try:
            response = httpx.get(
                url,
                headers={
                    "User-Agent": DEFAULT_USER_AGENT,
                    "Accept-Language": "en-ZA,en;q=0.9",
                },
                timeout=self.timeout,
                follow_redirects=True,
            )
            self.last_status = response.status_code
            self.last_final_url = str(response.url)

            if should_skip_http_status(response.status_code):
                self.last_skip_reason = f"http_{response.status_code}"
                logger.warning("[%s] Access limited (HTTP %s) on %s", self.store_id, response.status_code, url)
                return None

            if self.last_final_url and not self.guard.can_fetch_final(self.last_final_url):
                self.last_skip_reason = "robots_disallowed_after_redirect"
                logger.warning(
                    "[%s] Redirect target disallowed by robots.txt: %s -> %s",
                    self.store_id,
                    url,
                    self.last_final_url,
                )
                return None

            marker = detect_anti_bot(response.text, response.headers)
            if marker:
                self.last_skip_reason = f"anti_bot:{marker}"
                logger.warning(
                    "[%s] Anti-bot/challenge (%s) detected on %s, skipping.",
                    self.store_id,
                    marker,
                    self.last_final_url or url,
                )
                return None

            response.raise_for_status()
            return response.text
        except httpx.HTTPError as exc:
            self.last_skip_reason = f"error:{type(exc).__name__}"
            logger.warning("[%s] Fetch error on %s: %s", self.store_id, url, exc)
            return None

    def parse_json_ld_products(
        self,
        html: str,
        page_url: str,
        run_id: str,
        category_raw: str = "Groceries",
    ) -> list[PriceSnapshot]:
        """Extract Schema.org Product JSON-LD blocks from public HTML pages."""
        soup = BeautifulSoup(html, "html.parser")
        snapshots: list[PriceSnapshot] = []
        fetched_at = now_sast_iso()

        for script in soup.find_all("script", attrs={"type": "application/ld+json"}):
            raw_json = (script.string or "").strip()
            if not raw_json:
                continue
            try:
                payload = json.loads(raw_json)
            except json.JSONDecodeError:
                continue

            for item in self._iter_product_nodes(payload):
                snap = self._node_to_snapshot(item, page_url, run_id, category_raw, fetched_at)
                if snap is not None:
                    snapshots.append(snap)
        return snapshots

    def _iter_product_nodes(self, payload: Any) -> list[dict[str, Any]]:
        nodes: list[dict[str, Any]] = []
        if isinstance(payload, list):
            for entry in payload:
                nodes.extend(self._iter_product_nodes(entry))
        elif isinstance(payload, dict):
            node_type = payload.get("@type")
            if node_type == "Product" or (isinstance(node_type, list) and "Product" in node_type):
                nodes.append(payload)
            if "@graph" in payload:
                nodes.extend(self._iter_product_nodes(payload["@graph"]))
            if "itemListElement" in payload:
                for el in payload["itemListElement"]:
                    if isinstance(el, dict) and "item" in el:
                        nodes.extend(self._iter_product_nodes(el["item"]))
                    else:
                        nodes.extend(self._iter_product_nodes(el))
        return nodes

    def _node_to_snapshot(
        self,
        item: dict[str, Any],
        page_url: str,
        run_id: str,
        category_raw: str,
        fetched_at: str,
    ) -> Optional[PriceSnapshot]:
        title = str(item.get("name") or "").strip()
        if not title:
            return None

        offers = item.get("offers")
        offer = offers[0] if isinstance(offers, list) and offers else offers
        if not isinstance(offer, dict):
            return None

        price = parse_zar_price(offer.get("price") or offer.get("lowPrice"))
        if price is None:
            return None

        high_price = parse_zar_price(offer.get("highPrice"))
        regular_price = high_price if (high_price and high_price > price) else price
        promo_price = price if (high_price and high_price > price) else None

        brand_field = item.get("brand")
        brand = brand_field.get("name") if isinstance(brand_field, dict) else brand_field
        sku = item.get("gtin13") or item.get("gtin") or item.get("sku")
        url = clean_product_url(str(offer.get("url") or item.get("url") or page_url))

        image = item.get("image")
        image_url = image[0] if isinstance(image, list) and image else (image if isinstance(image, str) else None)
        availability = str(offer.get("availability") or "").lower()
        in_stock = "outofstock" not in availability

        description = str(item.get("description") or "")
        loyalty = self.detect_loyalty_program(f"{title} {description}")

        digest = hashlib.sha1(f"{run_id}:{self.store_id}:{url}:{title}".encode("utf-8")).hexdigest()[:12]
        return PriceSnapshot(
            snapshot_id=f"snap-{self.store_id}-{digest}",
            run_id=run_id,
            store_id=self.store_id,
            source_url=url,
            sku_or_gtin=str(sku) if sku else None,
            raw_title=title,
            brand=str(brand).strip() if brand else None,
            category_raw=category_raw,
            pack_size_raw=title,
            currency="ZAR",
            regular_price=regular_price,
            promo_price=promo_price,
            promo_label=f"{loyalty} special" if (promo_price and loyalty) else None,
            loyalty_program=loyalty if promo_price else None,
            in_stock=in_stock,
            image_url=image_url,
            fetched_at=fetched_at,
        )

    def parse_dom_products(
        self,
        html: str,
        page_url: str,
        run_id: str,
        category_raw: str = "Groceries",
    ) -> list[PriceSnapshot]:
        """Extract product cards from rendered HTML using store-configured CSS selectors."""
        if not self.card_selectors:
            return []

        soup = BeautifulSoup(html, "html.parser")
        cards = []
        for selector in self.card_selectors:
            cards = soup.select(selector)
            if cards:
                break

        if not cards:
            return []

        fetched_at = now_sast_iso()
        snapshots: list[PriceSnapshot] = []
        seen: set[tuple[str, str]] = set()

        for card in cards:
            attr_title = card.get("data-cnstrc-item-name")
            attr_sku = card.get("data-cnstrc-item-id")
            attr_price = card.get("data-cnstrc-item-price")

            if attr_title:
                title = str(attr_title).strip()
            else:
                title_el = next((card.select_one(s) for s in self.title_selectors if card.select_one(s)), None)
                title = title_el.get_text(" ", strip=True) if title_el else ""
            if not title:
                continue

            price_texts: list[str] = []
            if attr_price:
                price_texts.append(str(attr_price))
            for sel in self.price_selectors:
                for el in card.select(sel):
                    txt = el.get_text(" ", strip=True)
                    if txt:
                        price_texts.append(txt)

            parsed_prices = [p for p in (parse_zar_price(t) for t in price_texts) if p and p > 0]
            if not parsed_prices:
                continue

            regular_price = max(parsed_prices)
            min_price = min(parsed_prices)
            promo_price = min_price if min_price < regular_price else None

            promo_el = next((card.select_one(s) for s in self.promo_selectors if card.select_one(s)), None)
            promo_label = promo_el.get_text(" ", strip=True) if promo_el else None
            loyalty = self.detect_loyalty_program(f"{title} {promo_label or ''}")

            link_el = next((card.select_one(s) for s in self.link_selectors if card.select_one(s)), None)
            href = link_el.get("href") if link_el else None
            if href:
                url = clean_product_url(urljoin(self.base_url, str(href)))
            elif self.store_id == "woolworths" and attr_sku:
                url = f"https://www.woolworths.co.za/prod/_/A-{attr_sku}"
            else:
                url = clean_product_url(page_url)

            img_el = next((card.select_one(s) for s in self.image_selectors if card.select_one(s)), None)
            img_src = None
            if img_el:
                raw_src = img_el.get("src") or img_el.get("data-src")
                if raw_src:
                    img_src = urljoin(self.base_url, str(raw_src))

            dedupe_key = (url, title.lower())
            if dedupe_key in seen:
                continue
            seen.add(dedupe_key)

            digest = hashlib.sha1(f"{run_id}:{self.store_id}:{url}:{title}".encode("utf-8")).hexdigest()[:12]
            snapshots.append(
                PriceSnapshot(
                    snapshot_id=f"snap-{self.store_id}-{digest}",
                    run_id=run_id,
                    store_id=self.store_id,
                    source_url=url,
                    sku_or_gtin=str(attr_sku).strip() if attr_sku else None,
                    raw_title=title,
                    brand="Woolworths" if self.store_id == "woolworths" else None,
                    category_raw=category_raw,
                    pack_size_raw=title,
                    currency="ZAR",
                    regular_price=regular_price,
                    promo_price=promo_price,
                    promo_label=promo_label,
                    loyalty_program=loyalty,
                    in_stock=True,
                    image_url=img_src,
                    fetched_at=fetched_at,
                )
            )
        return snapshots

    def collect(
        self,
        run_id: str,
        browser_fetcher: Any = None,
        seed_urls: Optional[list[str]] = None,
        category_raw: str = "Groceries",
    ) -> list[PriceSnapshot]:
        """Collect snapshots from configured seed URLs (HTTP or Playwright when enabled)."""
        collected: list[PriceSnapshot] = []
        urls = seed_urls if seed_urls is not None else self.seed_urls
        for url in urls:
            if browser_fetcher is not None and self.requires_browser:
                html = browser_fetcher.fetch_rendered_html(url, wait_selector=self.wait_selector)
            else:
                html = self.fetch_html(url)
            if not html:
                continue

            found = self.parse_json_ld_products(html, url, run_id, category_raw=category_raw)
            if not found:
                found = self.parse_dom_products(html, url, run_id, category_raw=category_raw)
            collected.extend(found)
        return collected
