"""Base store adapter with robots.txt enforcement and JSON-LD product extraction."""

from __future__ import annotations

import hashlib
import json
import logging
from datetime import datetime, timezone, timedelta
from typing import Any, Optional

import httpx
from bs4 import BeautifulSoup

from contracts.python.models import LoyaltyProgram, PriceSnapshot, StoreId
from scrapers.core.compliance import DEFAULT_USER_AGENT, RobotsGuard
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

    def __init__(self, guard: Optional[RobotsGuard] = None, timeout: float = 15.0) -> None:
        self.guard = guard or RobotsGuard()
        self.timeout = timeout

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
        return None

    def fetch_html(self, url: str) -> Optional[str]:
        if not self.guard.can_fetch(url):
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
            if response.status_code in (403, 429, 503):
                logger.warning("[%s] Access limited (HTTP %s) on %s", self.store_id, response.status_code, url)
                return None
            response.raise_for_status()
            return response.text
        except httpx.HTTPError as exc:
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

    def collect(self, run_id: str) -> list[PriceSnapshot]:
        """Collect snapshots from configured seed URLs."""
        collected: list[PriceSnapshot] = []
        for url in self.seed_urls:
            html = self.fetch_html(url)
            if not html:
                continue
            collected.extend(self.parse_json_ld_products(html, url, run_id))
        return collected
